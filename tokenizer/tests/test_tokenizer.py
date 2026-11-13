import os
import subprocess
import sys
import tempfile

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from main import tokenize, format_token


def tok_types(tokens):
    return [t[0] for t in tokens]


def tok_values(tokens):
    return [t[1] for t in tokens]


def tok_positions(tokens):
    return [(t[2], t[3]) for t in tokens]


def run_cli(source, filename="input.txt"):
    with tempfile.TemporaryDirectory() as tmpdir:
        filepath = os.path.join(tmpdir, filename)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(source)

        result = subprocess.run(
            [sys.executable,
             os.path.join(os.path.dirname(__file__), "..", "main.py"),
             filepath],
            capture_output=True,
            text=True,
        )
        return result.returncode, result.stdout, result.stderr
    


def test_example_from_statement():
    """x = y * 2 + z * 3"""
    source = "x = y * 2 + z * 3"
    tokens = tokenize(source)
    expected = [
        ("IDENT", "x", 1, 1),
        ("OP", "=", 1, 3),
        ("IDENT", "y", 1, 5),
        ("OP", "*", 1, 7),
        ("INT", "2", 1, 9),
        ("OP", "+", 1, 11),
        ("IDENT", "z", 1, 13),
        ("OP", "*", 1, 15),
        ("INT", "3", 1, 17),
    ]
    assert tokens == expected


def test_example_unexpected_character():
    """a @ b"""
    rc, stdout, stderr = run_cli("a @ b", filename="input.txt")
    assert rc != 0
    assert "input.txt:1:3: lexical: unexpected character '@'" in stderr



def test_simple_identifier():
    tokens = tokenize("foo")
    assert tokens == [("IDENT", "foo", 1, 1)]


def test_identifier_with_underscore():
    tokens = tokenize("_foo_bar_1")
    assert tokens == [("IDENT", "_foo_bar_1", 1, 1)]


def test_identifier_with_digits():
    tokens = tokenize("x1 y2 z34")
    assert tok_values(tokens) == ["x1", "y2", "z34"]
    assert tok_types(tokens) == ["IDENT", "IDENT", "IDENT"]


def test_identifier_starts_with_underscore():
    tokens = tokenize("_private")
    assert tokens == [("IDENT", "_private", 1, 1)]


def test_all_keywords():
    source = "if else while return for def"
    tokens = tokenize(source)
    assert all(t[0] == "KEYWORD" for t in tokens)
    assert tok_values(tokens) == ["if", "else", "while", "return", "for", "def"]


def test_keyword_prefix_is_identifier():
    """'iffy' - это идентификатор, а не ключевое слово 'if' + 'fy'."""
    tokens = tokenize("iffy")
    assert tokens == [("IDENT", "iffy", 1, 1)]


def test_keyword_suffix_is_identifier():
    tokens = tokenize("returning")
    assert tokens == [("IDENT", "returning", 1, 1)]


def test_identifier_positions():
    tokens = tokenize("abc def")
    assert tok_positions(tokens) == [(1, 1), (1, 5)]



def test_integer_literal():
    tokens = tokenize("42")
    assert tokens == [("INT", "42", 1, 1)]


def test_zero_literal():
    tokens = tokenize("0")
    assert tokens == [("INT", "0", 1, 1)]


def test_large_integer():
    tokens = tokenize("1234567890")
    assert tokens == [("INT", "1234567890", 1, 1)]


def test_float_literal():
    tokens = tokenize("3.14")
    assert tokens == [("FLOAT", "3.14", 1, 1)]


def test_float_trailing_dot():
    tokens = tokenize("1.")
    assert tokens == [("FLOAT", "1.", 1, 1)]


def test_float_leading_zero():
    tokens = tokenize("0.5")
    assert tokens == [("FLOAT", "0.5", 1, 1)]


def test_multiple_numbers():
    tokens = tokenize("1 2.5 3")
    assert tok_types(tokens) == ["INT", "FLOAT", "INT"]
    assert tok_values(tokens) == ["1", "2.5", "3"]


def test_number_positions():
    tokens = tokenize("10 20")
    assert tok_positions(tokens) == [(1, 1), (1, 4)]


def test_simple_string():
    tokens = tokenize('"hello"')
    assert tokens == [("STRING", '"hello"', 1, 1)]


def test_empty_string():
    tokens = tokenize('""')
    assert tokens == [("STRING", '""', 1, 1)]


def test_string_with_spaces():
    tokens = tokenize('"hello world"')
    assert tokens == [("STRING", '"hello world"', 1, 1)]


def test_string_with_escape():
    tokens = tokenize(r'"a\"b"')
    assert tokens == [("STRING", r'"a\"b"', 1, 1)]


def test_string_with_backslash():
    tokens = tokenize(r'"a\\b"')
    assert tokens == [("STRING", r'"a\\b"', 1, 1)]


def test_string_position():
    tokens = tokenize('x = "hi"')
    assert tokens[2] == ("STRING", '"hi"', 1, 5)


def test_unterminated_string():
    rc, _, stderr = run_cli('"hello')
    assert rc != 0
    assert "lexical" in stderr
    assert "unterminated" in stderr


def test_string_with_newline_is_error():
    rc, _, stderr = run_cli('"hello\nworld"')
    assert rc != 0
    assert "lexical" in stderr


def test_single_char_operators():
    tokens = tokenize("+ - * / = < >")
    assert all(t[0] == "OP" for t in tokens)
    assert tok_values(tokens) == ["+", "-", "*", "/", "=", "<", ">"]


def test_double_char_operators():
    tokens = tokenize("== <= >=")
    assert all(t[0] == "OP" for t in tokens)
    assert tok_values(tokens) == ["==", "<=", ">="]


def test_operator_positions():
    tokens = tokenize("a+b")
    assert tok_positions(tokens) == [(1, 1), (1, 2), (1, 3)]


def test_operator_less_than_not_confused():
    """'<' - это оператор, '<=' - тоже оператор."""
    tokens = tokenize("< <=")
    assert tok_values(tokens) == ["<", "<="]


def test_operator_equal_not_confused():
    tokens = tokenize("= ==")
    assert tok_values(tokens) == ["=", "=="]



def test_all_separators():
    tokens = tokenize("( ) { } , ;")
    assert all(t[0] == "SEP" for t in tokens)
    assert tok_values(tokens) == ["(", ")", "{", "}", ",", ";"]


def test_separator_positions():
    tokens = tokenize("f(x)")
    expected_positions = [(1, 1), (1, 2), (1, 3), (1, 4)]
    assert tok_positions(tokens) == expected_positions



def test_spaces_ignored():
    tokens = tokenize("a   b")
    assert tok_values(tokens) == ["a", "b"]


def test_tabs_ignored():
    tokens = tokenize("a\tb")
    assert tok_values(tokens) == ["a", "b"]


def test_mixed_whitespace():
    tokens = tokenize("a \t b \t c")
    assert tok_values(tokens) == ["a", "b", "c"]


def test_comment_to_end_of_line():
    tokens = tokenize("a # comment\nb")
    assert tok_values(tokens) == ["a", "b"]
    assert tok_positions(tokens) == [(1, 1), (2, 1)]


def test_comment_only():
    tokens = tokenize("# just a comment")
    assert tokens == []


def test_comment_after_code():
    tokens = tokenize("x = 1 # assign")
    assert tok_values(tokens) == ["x", "=", "1"]


def test_multiline():
    source = "a = 1\nb = 2\nc = 3"
    tokens = tokenize(source)
    assert tok_values(tokens) == ["a", "=", "1", "b", "=", "2", "c", "=", "3"]
    assert tok_positions(tokens) == [
        (1, 1), (1, 3), (1, 5),
        (2, 1), (2, 3), (2, 5),
        (3, 1), (3, 3), (3, 5),
    ]



def test_unexpected_at_sign():
    rc, _, stderr = run_cli("a @ b")
    assert rc != 0
    assert "unexpected character '@'" in stderr


def test_unexpected_dollar():
    rc, _, stderr = run_cli("$x")
    assert rc != 0
    assert "unexpected character '$'" in stderr


def test_unexpected_ampersand():
    rc, _, stderr = run_cli("a & b")
    assert rc != 0
    assert "unexpected character '&'" in stderr


def test_error_format():
    """Проверяем точный формат сообщения об ошибке."""
    rc, _, stderr = run_cli("a @ b", filename="test.txt")
    assert rc != 0
    assert stderr.strip() == "test.txt:1:3: lexical: unexpected character '@'"


def test_error_on_second_line():
    source = "a\n@"
    rc, _, stderr = run_cli(source, filename="f.txt")
    assert rc != 0
    assert "f.txt:2:1: lexical: unexpected character '@'" in stderr


def test_error_returns_nonzero():
    rc, _, _ = run_cli("@")
    assert rc != 0


def test_empty_input():
    assert tokenize("") == []


def test_only_whitespace():
    assert tokenize("   \t\n  ") == []


def test_only_comment():
    assert tokenize("# comment\n") == []


def test_complex_program():
    source = """def foo(x, y):
    if x > y:
        return x * 2.5
    else:
        return y + 1
"""
    tokens = tokenize(source)
    types = [t[0] for t in tokens]
    values = [t[1] for t in tokens]
    assert values[:6] == ["def", "foo", "(", "x", ",", "y"]
    assert "KEYWORD" in types
    assert "IDENT" in types
    assert "OP" in types
    assert "SEP" in types
    assert "FLOAT" in types
    assert "INT" in types


def test_string_inside_expression():
    tokens = tokenize('x = "hello" + "world"')
    assert tok_types(tokens) == ["IDENT", "OP", "STRING", "OP", "STRING"]


def test_adjacent_tokens():
    """Токены без пробелов между ними."""
    tokens = tokenize("f(x)")
    assert tok_values(tokens) == ["f", "(", "x", ")"]
    assert tok_types(tokens) == ["IDENT", "SEP", "IDENT", "SEP"]


def test_format_token_output():
    token = ("IDENT", "x", 1, 1)
    assert format_token(token) == "(IDENT, x, 1:1)"


def test_format_token_string():
    token = ("STRING", '"hi"', 1, 5)
    assert format_token(token) == '(STRING, "hi", 1:5)'