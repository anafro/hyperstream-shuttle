import json
import logging
from asyncio import Queue
from typing import Any, override

from aiohttp.web import Application, AppRunner, TCPSite
from socketio import ASGIApp, AsyncServer

from hyperstreamshuttle.exchange import MessageExchange
from hyperstreamshuttle.message import Message

logger: logging.Logger = logging.getLogger(__name__)


class WebsocketExchange(MessageExchange):
    received_events: Queue[Message]
    host: str
    port: int
    sio: AsyncServer
    aio: Application
    asgi: ASGIApp
    runner: AppRunner
    site: TCPSite

    def __init__(self, host: str, port: int) -> None:
        super().__init__(name="client")
        self.received_events = Queue()
        self.host = host
        self.port = port
        self.sio = AsyncServer(async_mode="aiohttp", cors_allowed_origins="*")
        self.aio = Application(logger=logger)
        self.runner = AppRunner(app=self.aio)

    @override
    async def connect(self) -> None:
        async def all_catch_consume(
            event_name: str, _: str, *args: dict[str, Any]
        ) -> None:
            nonlocal self
            message_bytes: bytes = json.dumps(args[0]).encode("utf-8")
            logger.info(f"{type(event_name)=} {type(args)=} {event_name=} {args=}")
            message: Message = Message(event_name, message_bytes)
            await self.received_events.put(message)

        _ = self.sio.attach(self.aio, socketio_path="/events/")
        _ = self.sio.on("*", all_catch_consume)
        await self.runner.setup()
        site: TCPSite = TCPSite(self.runner, self.host, self.port)
        logger.info(f"{self.name} starts up on http://{self.host}:{self.port}...")
        await site.start()

    @override
    async def send(self, message: Message) -> None:
        await self.sio.emit(event=message.tag, data=message.content)

    @override
    async def receive(self) -> Message:
        return await self.received_events.get()
