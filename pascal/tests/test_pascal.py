import sys

import pytest

import main as root_main
import pascal.main as pascal_main
from pascal import Interpreter, PascalError
from pascal.cli import main
from pascal.interpreter import NodeVisitor
from pascal.nodes import Node
from pascal.token import Token, TokenType


@pytest.fixture(scope="function")
def interpreter():
    return Interpreter()


class TestInterpreter:
    def test_assign(self, interpreter):
        assert interpreter.run("BEGIN END.") == {}
        assert interpreter.run("BEGIN ; ; END.") == {}
        assert interpreter.run("BEGIN x := 1 END.") == {"x": 1}
        assert interpreter.run("BEGIN x := 1; y := 2; END.") == {"x": 1, "y": 2}

    def test_add_and_sub(self, interpreter):
        assert interpreter.run("BEGIN x := 2 + 2 END.") == {"x": 4}
        assert interpreter.run("BEGIN x := 2 - 2 END.") == {"x": 0}
        assert interpreter.run("BEGIN x := 10 - 2 - 3 END.") == {"x": 5}

    def test_mul_and_div(self, interpreter):
        assert interpreter.run("BEGIN x := 2 * 3 * 4 END.") == {"x": 24}
        assert interpreter.run("BEGIN x := 2 / 2 END.") == {"x": 1.0}
        assert interpreter.run("BEGIN x := 10 / 4 END.") == {"x": 2.5}
        assert interpreter.run("BEGIN x := 10 / 2 / 5 END.") == {"x": 1.0}

    def test_precedence(self, interpreter):
        assert interpreter.run("BEGIN x := 2 + 3 * 4 END.") == {"x": 14}
        assert interpreter.run("BEGIN x := (2 + 3) * 4 END.") == {"x": 20}
        assert interpreter.run("BEGIN x := 2 + 3 * (2 + 3) END.") == {"x": 17}

    def test_unary(self, interpreter):
        assert interpreter.run("BEGIN x := -2 + 3 END.") == {"x": 1}
        assert interpreter.run("BEGIN x := 2 * -3 END.") == {"x": -6}
        assert interpreter.run("BEGIN x := --2 END.") == {"x": 2}
        assert interpreter.run("BEGIN x := +2 END.") == {"x": 2}
        assert interpreter.run("BEGIN x := -(1 + 2) * 3 END.") == {"x": -9}

    def test_float_numbers(self, interpreter):
        assert interpreter.run("BEGIN x := 1.5 END.") == {"x": 1.5}
        assert interpreter.run("BEGIN x := 1.5 * 2 END.") == {"x": 3.0}
        assert interpreter.run("BEGIN x := 1 / 4 END.") == {"x": 0.25}
        assert interpreter.run("BEGIN x := -7 / 2 END.") == {"x": -3.5}
        assert interpreter.run("BEGIN x := 1; y := x + 0.5 END.") == {"x": 1, "y": 1.5}
        assert isinstance(interpreter.run("BEGIN x := 2 / 2 END.")["x"], float)

    def test_scopes(self, interpreter):
        assert interpreter.run("BEGIN x := 1; BEGIN x := x + 1; y := 10 END; z := x END.") == {"x": 2, "z": 2}
        assert interpreter.run("BEGIN BEGIN a := 1 END; b := 2 END.") == {"b": 2}
        assert interpreter.run("BEGIN x := 1; X := 2 END.") == {"x": 1, "X": 2}
        assert interpreter.run("BEGIN x := 1; BEGIN x := x + 1; BEGIN x := x * 10 END END END.") == {"x": 20}

    @pytest.mark.parametrize("code", [
        "BEGIN x := 1 END.",
        "begin x := 1 end.",
        "BeGiN x:=1 eNd.",
        "BEGIN x := 1; END.",
        "BEGIN ; x := 1; ; END.",
        "  BEGIN\n\tx := 1\nEND.\n",
    ])
    def test_spaces_and_case(self, interpreter, code):
        assert interpreter.run(code) == {"x": 1}

    @pytest.mark.parametrize("code", [
        "BEGIN x := 1 @ 2 END.",
        "BEGIN x = 1 END.",
        "BEGIN x : 1 END.",
        "BEGIN x := 'a' END.",
    ])
    def test_bad_token(self, interpreter, code):
        with pytest.raises(PascalError) as err:
            interpreter.run(code)
        assert err.value.category == "lexical"

    @pytest.mark.parametrize("code", [
        "BEGIN x := 1 y := 2 END.",
        "BEGIN x := 1",
        "BEGIN END",
        "x := 1 END.",
        "BEGIN x := ; END.",
        "BEGIN x :=",
        "BEGIN x := (1 + 2 END.",
        "BEGIN x 1 END.",
        "BEGIN END. BEGIN",
        "BEGIN x := 5. END.",
        "BEGIN x := .5 END.",
    ])
    def test_invalid_syntax(self, interpreter, code):
        with pytest.raises(PascalError) as err:
            interpreter.run(code)
        assert err.value.category == "syntax"

    @pytest.mark.parametrize("code", [
        "BEGIN x := 1 / 0 END.",
        "BEGIN x := 1 / 0.0 END.",
        "BEGIN x := 2 / (1 - 1) END.",
        "BEGIN x := y + 1 END.",
        "BEGIN BEGIN y := 1 END; x := y END.",
    ])
    def test_runtime_error(self, interpreter, code):
        with pytest.raises(PascalError) as err:
            interpreter.run(code)
        assert err.value.category == "runtime"

    def test_reusable_after_error(self, interpreter):
        with pytest.raises(PascalError):
            interpreter.run("BEGIN x := 1 / 0 END.")
        assert interpreter.run("BEGIN x := 1 END.") == {"x": 1}

    def test_token_and_visitor(self):
        token = Token(TokenType.NUMBER, "1", 1, 1)
        assert str(token) == "Token(NUMBER, '1', 1:1)"
        assert repr(token) == str(token)
        with pytest.raises(TypeError):
            NodeVisitor().visit(Node())


class TestCli:
    def test_json_output(self, tmp_path, capsys, monkeypatch):
        path = tmp_path / "input.pas"
        path.write_text("BEGIN\n  y := 2 / 2;\n  x := 17\nEND.\n", encoding="utf-8")
        assert main([str(path)]) == 0
        assert capsys.readouterr().out == '{"x": 17, "y": 1.0}\n'

        monkeypatch.setattr(sys, "argv", ["main.py", str(path)])
        assert main() == 0
        assert root_main.main() == 0
        assert pascal_main.main() == 0
        assert capsys.readouterr().out == '{"x": 17, "y": 1.0}\n' * 3

    def test_error_message(self, tmp_path, capsys):
        path = tmp_path / "input.pas"
        path.write_text("BEGIN\n    x := 1 / 0\nEND.\n", encoding="utf-8")
        assert main([str(path)]) == 1
        captured = capsys.readouterr()
        assert captured.out == ""
        assert captured.err == f"{path}:2:12: runtime: division by zero\n"

        path.write_text("BEGIN\n    x := y + 1\nEND.\n", encoding="utf-8")
        assert main([str(path)]) == 1
        assert capsys.readouterr().err == f"{path}:2:10: runtime: undefined variable 'y'\n"

    def test_bad_input(self, tmp_path, capsys):
        assert main([]) == 1
        assert "usage:" in capsys.readouterr().err

        assert main([str(tmp_path / "no.pas")]) == 1
        assert "cannot read file" in capsys.readouterr().err

        path = tmp_path / "bad.pas"
        path.write_bytes(b"BEGIN x := 1 END.\xff")
        assert main([str(path)]) == 1
        assert "cannot read file" in capsys.readouterr().err