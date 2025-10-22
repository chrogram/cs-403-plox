from dataclasses import dataclass
from typing import Any
from .token_type import TokenType

@dataclass(frozen=True)
class Token:
    token_type: TokenType
    lexeme: str
    literal: Any
    line: int

    def __str__(self) -> str:
        return f"<{self.token_type.name}, {self.lexeme}, {self.literal}>"