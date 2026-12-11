from .token import Token


class Node:
    """Базовый узел AST."""

    def __str__(self) -> str:
        fields = ", ".join(f"{name}={value}" for name, value in vars(self).items())
        return f"{type(self).__name__}({fields})"

    def __repr__(self) -> str:
        return self.__str__()


class Number(Node):
    def __init__(self, token: Token):
        self.token = token


class Var(Node):
    def __init__(self, token: Token):
        self.token = token


class UnaryOp(Node):
    def __init__(self, op: Token, operand: Node):
        self.op = op
        self.operand = operand


class BinOp(Node):
    def __init__(self, left: Node, op: Token, right: Node):
        self.left = left
        self.op = op
        self.right = right


class Assign(Node):
    def __init__(self, variable: Var, expr: Node):
        self.variable = variable
        self.expr = expr


class Empty(Node):
    """Пустой оператор: empty ::= ''."""


class Block(Node):
    """complex_statement ::= BEGIN statement_list END."""

    def __init__(self, statements: list):
        self.statements = statements


class Program(Node):
    """program ::= complex_statement DOT."""

    def __init__(self, block: Block):
        self.block = block

class Print(Node):
    def __init__(self, expr: Node):
        self.expr = expr