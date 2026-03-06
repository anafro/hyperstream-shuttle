from asyncio import Queue, get_running_loop
import logging
from typing import override

from bourgade import EventBus
from hyperstreamshuttle.exchange import MessageExchange
from hyperstreamshuttle.message import Message


logger: logging.Logger = logging.getLogger(__name__)


class RabbitExchange(MessageExchange):
    event_bus: EventBus
    received_messages: Queue[Message]

    def __init__(self, event_bus: EventBus) -> None:
        super().__init__("server")
        self.event_bus = event_bus
        self.event_bus.set_all_catch_handler(
            all_catch_event_handler=self.__receive_event
        )
        self.received_messages = Queue()

    @staticmethod
    async def create(
        rabbitmq_hostname: str,
        rabbitmq_username: str,
        rabbitmq_password: str,
        rabbitmq_exchange: str,
        rabbitmq_queue: str,
    ) -> "RabbitExchange":
        return RabbitExchange(
            event_bus=await EventBus.create(
                host=rabbitmq_hostname,
                username=rabbitmq_username,
                password=rabbitmq_password,
                exchange_name=rabbitmq_exchange,
                queue_name=rabbitmq_queue,
            )
        )

    @override
    async def connect(self) -> None:
        await self.event_bus.start_listening()

    @override
    async def send(self, message: Message) -> None:
        await self.event_bus.dispatch_raw(
            tag=message.tag,
            message_bytes=message.content,
        )

    @override
    async def receive(self) -> Message:
        return await self.received_messages.get()

    def __receive_event(self, event_name: str, message_bytes: bytes) -> None:
        message: Message = Message(event_name, message_bytes)
        _ = get_running_loop().call_soon_threadsafe(
            self.received_messages.put_nowait, message
        )
