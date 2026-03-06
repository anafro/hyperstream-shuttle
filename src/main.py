import asyncio
import logging
from shhh import get_secret

from hyperstreamshuttle import EventProxy, parse_event_list_from_secret
from hyperstreamshuttle.exchanges.rmq import RabbitExchange
from hyperstreamshuttle.exchanges.ws import WebsocketExchange


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger: logging.Logger = logging.getLogger(__name__)


async def main() -> None:
    rabbitmq_hostname: str = get_secret("RABBITMQ_HOST")
    rabbitmq_username: str = get_secret("RABBITMQ_USER")
    rabbitmq_password: str = get_secret("RABBITMQ_PASS")
    rabbitmq_exchange: str = get_secret("RABBITMQ_EXCHANGE")

    websocket_host: str = get_secret("WEBSOCKET_HOST")
    websocket_port: int = int(get_secret("WEBSOCKET_PORT"))

    websocket_events: list[str] = parse_event_list_from_secret("CLIENT_EVENTS")
    rabbitmq_events: list[str] = parse_event_list_from_secret("SERVER_EVENTS")

    rabbit: RabbitExchange = await RabbitExchange.create(
        rabbitmq_hostname=rabbitmq_hostname,
        rabbitmq_username=rabbitmq_username,
        rabbitmq_password=rabbitmq_password,
        rabbitmq_exchange=rabbitmq_exchange,
        rabbitmq_queue="shuttle.v1",
    )

    websocket: WebsocketExchange = WebsocketExchange(
        host=websocket_host,
        port=websocket_port,
    )

    event_proxy: EventProxy = EventProxy(
        client_events=websocket_events,
        server_events=rabbitmq_events,
        client_exchange=websocket,
        server_exchange=rabbit,
    )

    await event_proxy.start_proxying()


if __name__ == "__main__":
    asyncio.run(main=main())
