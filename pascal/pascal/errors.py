"""Ошибки интерпретатора: категория + сообщение + позиция токена."""


class PascalError(Exception):
    """Базовая ошибка интерпретатора."""

    category = "error"

    def __init__(self, message: str, line: int, column: int):
        super().__init__(message)
        self.message = message
        self.line = line
        self.column = column

    def format(self, filename: str) -> str:
        """Строка вида <файл>:<строка>:<столбец>: <категория>: <сообщение>."""
        return f"{filename}:{self.line}:{self.column}: {self.category}: {self.message}"


class PascalLexicalError(PascalError):
    category = "lexical"


class PascalSyntaxError(PascalError):
    category = "syntax"


class PascalRuntimeError(PascalError):
    category = "runtime"