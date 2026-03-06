from abc import ABC, abstractmethod
from dataclasses import dataclass

from hyperstreamshuttle.message import Message


@dataclass(frozen=True)
class MessageExchange(ABC):
    name: str

    @abstractmethod
    async def connect(self) -> None: ...

    @abstractmethod
    async def receive(self) -> Message: ...

    @abstractmethod
    async def send(self, message: Message) -> None: ...
