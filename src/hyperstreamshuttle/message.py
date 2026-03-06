from dataclasses import dataclass


@dataclass(frozen=True)
class Message:
    tag: str
    content: bytes
