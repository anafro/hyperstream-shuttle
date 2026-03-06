import asyncio
from dataclasses import dataclass
import logging

from shhh import get_secret

from hyperstreamshuttle.exchange import MessageExchange
from hyperstreamshuttle.exchanges.rmq import RabbitExchange
from hyperstreamshuttle.exchanges.ws import WebsocketExchange
from hyperstreamshuttle.message import Message


logger: logging.Logger = logging.getLogger(__name__)


@dataclass
class EventProxy:
    client_events: list[str]
    server_events: list[str]

    server_exchange: RabbitExchange
    client_exchange: WebsocketExchange

    async def start_proxying(self) -> None:
        _ = await asyncio.gather(
            proxy_events(
                self.client_exchange,
                self.server_exchange,
                self.client_events,
            ),
            proxy_events(
                self.server_exchange,
                self.client_exchange,
                self.server_events,
            ),
            self.server_exchange.connect(),
            self.client_exchange.connect(),
        )


async def proxy_events(
    sender_exchange: MessageExchange,
    receiver_exchange: MessageExchange,
    events: list[str],
) -> None:
    for event in events:
        logger.info(
            f"Defined event proxy [{sender_exchange.name}]---{event}--->[{receiver_exchange.name}]"
        )

    while True:
        logger.info(f"Waiting for the next message from {sender_exchange.name}")
        proxying_message: Message = await sender_exchange.receive()
        logger.info(f"Received a message from {sender_exchange.name}")
        if proxying_message.tag in events:
            logger.info(f"Proxying to {receiver_exchange.name}")
            await receiver_exchange.send(message=proxying_message)
            logger.info(
                f"Proxied [{sender_exchange.name}]---{proxying_message.tag}--->[{receiver_exchange.name}]"
            )
        else:
            logger.info(
                f"Not recognized [{sender_exchange.name}]---{proxying_message.tag}--X [{receiver_exchange.name}]"
            )


def parse_event_list_from_secret(secret_name: str) -> list[str]:
    event_list: str = get_secret(secret_name)
    return event_list.split("|")
