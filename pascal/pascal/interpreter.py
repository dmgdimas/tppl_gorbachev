from .errors import PascalRuntimeError
from .nodes import Assign, BinOp, Block, Empty, Node, Number, Program, UnaryOp, Var, Print
from .parser import Parser


class NodeVisitor:
    def visit(self, node: Node):
        method = getattr(self, f"visit_{type(node).__name__.lower()}", None)
        if method is None:
            raise TypeError(f"no visitor for {type(node).__name__}")
        return method(node)


class Interpreter(NodeVisitor):
    """Вычисление AST со стеком областей видимости."""

    def __init__(self):
        self.parser = Parser()
        self._scopes: list[dict] = [{}]

    def _execute(self, statements: list) -> None:
        for statement in statements:
            self.visit(statement)

    def visit_number(self, node: Number):
        text = node.token.value
        return float(text) if "." in text else int(text)

    def visit_var(self, node: Var):
        name = node.token.value
        for scope in reversed(self._scopes):
            if name in scope:
                return scope[name]
        raise PascalRuntimeError(f"undefined variable {name!r}",
                                 node.token.line, node.token.column)

    def visit_unaryop(self, node: UnaryOp):
        value = self.visit(node.operand)
        return -value if node.op.value == "-" else value

    def visit_binop(self, node: BinOp):
        left = self.visit(node.left)
        right = self.visit(node.right)
        op = node.op.value
        if op == "+":
            return left + right
        if op == "-":
            return left - right
        if op == "*":
            return left * right
        if right == 0:
            raise PascalRuntimeError("division by zero", node.op.line, node.op.column)
        if op == "mod":
            if isinstance(left, float) or isinstance(right, float):
                raise PascalRuntimeError("float values in mod operation", node.op.line, node.op.column)
            return left % right
        return left / right

    def visit_assign(self, node: Assign) -> None:
        value = self.visit(node.expr)
        name = node.variable.token.value
        for scope in reversed(self._scopes):
            if name in scope:
                scope[name] = value
                return
        self._scopes[-1][name] = value

    def visit_empty(self, node: Empty) -> None:
        """Пустой оператор ничего не делает."""

    def visit_block(self, node: Block) -> None:
        self._scopes.append({})
        self._execute(node.statements)
        self._scopes.pop()

    def visit_program(self, node: Program) -> dict:
        self._scopes = [{}]
        self._execute(node.block.statements)
        return dict(self._scopes[0])

    def run(self, code: str) -> dict:
        return self.visit(self.parser.parse(code))

    def visit_print(self, node: Print) -> None:
        print(self.visit(node.expr))