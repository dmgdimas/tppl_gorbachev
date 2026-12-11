from .errors import PascalLexicalError
from .token import Token, TokenType

DIGITS = "0123456789"
OPERATORS = "+-*/"
KEYWORDS = {"begin": TokenType.BEGIN, "end": TokenType.END, "mod": TokenType.MOD, "print": TokenType.PRINT}
PUNCTUATION = {
    ";": TokenType.SEMI,
    "(": TokenType.LPAREN,
    ")": TokenType.RPAREN,
    ".": TokenType.DOT,
}


class Lexer:
    """Лексический анализ: текст -> поток токенов с позициями (строка, столбец)."""

    def __init__(self, text: str = ""):
        self.init(text)

    def init(self, text: str) -> None:
        self._text = text
        self._pos = 0
        self._line = 1
        self._column = 1
        self._current_char = text[0] if text else None

    def forward(self) -> None:
        if self._current_char == "\n":
            self._line += 1
            self._column = 1
        else:
            self._column += 1
        self._pos += 1
        self._current_char = self._text[self._pos] if self._pos < len(self._text) else None

    def skip(self) -> None:
        while self._current_char is not None and self._current_char.isspace():
            self.forward()

    def _is_id_start(self, char) -> bool:
        return char is not None and (char == "_" or (char.isascii() and char.isalpha()))

    def _is_id_part(self, char) -> bool:
        return self._is_id_start(char) or (char is not None and char in DIGITS)

    def number(self) -> str:
        """NUMBER ::= digit { digit } [ '.' digit { digit } ]."""
        start = self._pos
        while self._current_char is not None and self._current_char in DIGITS:
            self.forward()
        
        if (self._current_char == "." and self._pos + 1 < len(self._text)
                and self._text[self._pos + 1] in DIGITS):
            self.forward()
            while self._current_char is not None and self._current_char in DIGITS:
                self.forward()
        return self._text[start:self._pos]

    def identifier(self) -> str:
        start = self._pos
        while self._is_id_part(self._current_char):
            self.forward()
        return self._text[start:self._pos]

    def next(self) -> Token:
        self.skip()
        line, column = self._line, self._column
        char = self._current_char
        if char is None:
            return Token(TokenType.EOF, "", line, column)
        if char in DIGITS:
            return Token(TokenType.NUMBER, self.number(), line, column)
        if self._is_id_start(char):
            word = self.identifier()
            return Token(KEYWORDS.get(word.lower(), TokenType.ID), word, line, column)
        if char in OPERATORS:
            self.forward()
            return Token(TokenType.OPERATOR, char, line, column)
        if char == ":":
            self.forward()
            if self._current_char != "=":
                raise PascalLexicalError("unexpected character ':'", line, column)
            self.forward()
            return Token(TokenType.ASSIGN, ":=", line, column)
        if char in PUNCTUATION:
            self.forward()
            return Token(PUNCTUATION[char], char, line, column)
        raise PascalLexicalError(f"unexpected character {char!r}", line, column)