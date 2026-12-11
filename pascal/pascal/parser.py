from .lexer import Lexer
from .nodes import Assign, BinOp, Block, Empty, Node, Number, Program, UnaryOp, Var, Print
from .token import Token, TokenType
from .errors import PascalSyntaxError


class Parser:
    """Синтаксический анализ методом рекурсивного спуска (без генераторов)."""

    def __init__(self):
        self._lexer = Lexer()
        self._tokens: list[Token] = []
        self._pos = 0
        self._current_token = Token(TokenType.EOF, "")

    def _tokenize(self, code: str) -> list[Token]:
        self._lexer.init(code)
        tokens = []
        while True:
            token = self._lexer.next()
            tokens.append(token)
            if token.type_ == TokenType.EOF:
                return tokens

    def _advance(self) -> None:
        self._pos += 1
        self._current_token = self._tokens[self._pos]

    def _error(self, message: str) -> None:
        token = self._current_token
        raise PascalSyntaxError(message, token.line, token.column)

    def check_token(self, type_: TokenType, expected: str) -> None:
        if self._current_token.type_ != type_:
            self._error(f"expected {expected}")
        self._advance()

    def program(self) -> Program:
        """program ::= complex_statement DOT."""
        block = self.complex_statement()
        self.check_token(TokenType.DOT, "'.'")
        if self._current_token.type_ != TokenType.EOF:
            self._error(f"unexpected token {self._current_token.value!r}")
        return Program(block)

    def complex_statement(self) -> Block:
        """complex_statement ::= BEGIN statement_list END."""
        self.check_token(TokenType.BEGIN, "'BEGIN'")
        statements = self.statement_list()
        self.check_token(TokenType.END, "'END'")
        return Block(statements)

    def statement_list(self) -> list[Node]:
        """statement_list ::= statement { SEMI statement }."""
        statements = [self.statement()]
        while True:
            type_ = self._current_token.type_
            if type_ == TokenType.SEMI:
                self._advance()
                statements.append(self.statement())
            elif type_ in (TokenType.END, TokenType.EOF):
                return statements
            else:
                self._error("expected ';'")

    def statement(self) -> Node:
        """statement ::= complex_statement | assignment | empty."""
        type_ = self._current_token.type_
        if type_ == TokenType.BEGIN:
            return self.complex_statement()
        if type_ == TokenType.ID:
            return self.assignment()
        if type_ == TokenType.PRINT:
            return self.print_statement()
        return Empty()

    def assignment(self) -> Assign:
        """assignment ::= variable ASSIGN expr."""
        variable = self.variable()
        self.check_token(TokenType.ASSIGN, "':='")
        return Assign(variable, self.expr())

    def variable(self) -> Var:
        """variable ::= ID."""
        token = self._current_token
        self.check_token(TokenType.ID, "identifier")
        return Var(token)

    def expr(self) -> Node:
        """expr ::= term { ( '+' | '-' ) term }."""
        node = self.term()
        while (self._current_token.type_ == TokenType.OPERATOR
               and self._current_token.value in ("+", "-")):
            op = self._current_token
            self._advance()
            node = BinOp(node, op, self.term())
        return node

    def term(self) -> Node:
        """term ::= factor { ( '*' | '/' | mod) factor }."""
        node = self.factor()
        while (self._current_token.type_ == TokenType.OPERATOR
               and self._current_token.value in ("*", "/")) or self._current_token.type_ == TokenType.MOD:
            op = self._current_token
            self._advance()
            node = BinOp(node, op, self.factor())
        return node

    def factor(self) -> Node:
        """factor ::= ('+'|'-') factor | NUMBER | LPAREN expr RPAREN | variable."""
        token = self._current_token
        if token.type_ == TokenType.NUMBER:
            self._advance()
            return Number(token)
        if token.type_ == TokenType.ID:
            return self.variable()
        if token.type_ == TokenType.OPERATOR and token.value in ("+", "-"):
            self._advance()
            return UnaryOp(token, self.factor())
        if token.type_ == TokenType.LPAREN:
            self._advance()
            node = self.expr()
            self.check_token(TokenType.RPAREN, "')'")
            return node
        if token.type_ == TokenType.EOF:
            self._error("unexpected end of file")
        self._error(f"unexpected token {token.value!r}")

    def parse(self, code: str) -> Program:
        self._tokens = self._tokenize(code)
        self._pos = 0
        self._current_token = self._tokens[0]
        return self.program()

    def print_statement(self):
        self.check_token(TokenType.PRINT, "'PRINT'")
        return Print(self.expr())