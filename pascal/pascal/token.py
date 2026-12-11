from enum import Enum, auto


class TokenType(Enum):
    BEGIN = auto()
    END = auto()
    ID = auto()
    NUMBER = auto()
    OPERATOR = auto()
    MOD = auto()
    PRINT = auto()
    ASSIGN = auto()
    SEMI = auto()
    LPAREN = auto()
    RPAREN = auto()
    DOT = auto()
    EOF = auto()


class Token:
    def __init__(self, type_: TokenType, value: str, line: int = 1, column: int = 1):
        self.type_ = type_
        self.value = value
        self.line = line
        self.column = column

    def __str__(self) -> str:
        return f"Token({self.type_.name}, {self.value!r}, {self.line}:{self.column})"

    def __repr__(self) -> str:
        return self.__str__()