"""
Лексический анализатор (токенизатор)
"""

import sys
import os

KEYWORDS = frozenset({"if", "else", "while", "return", "for", "def"})
SEPARATORS = frozenset({"(", ")", "{", "}", ",", ";", ":"})
TWO_CHAR_OPS = frozenset({"==", "<=", ">="})
ONE_CHAR_OPS = frozenset({"+", "-", "*", "/", "=", "<", ">"})


def lexical_error(filename, line, col, message):
    print(f"{filename}:{line}:{col}: lexical: {message}", file=sys.stderr)
    sys.exit(1)


def tokenize(source, filename="<input>"):
    tokens = []
    i = 0
    line = 1
    col = 1
    n = len(source)

    while i < n:
        c = source[i]

        if c in " \t\r":
            i += 1
            col += 1
            continue

        if c == "\n":
            i += 1
            line += 1
            col = 1
            continue

        if c == "#":
            while i < n and source[i] != "\n":
                i += 1
            continue

        if c == '"':
            start_line, start_col = line, col
            i += 1
            col += 1
            value = '"'
            while i < n and source[i] != '"':
                if source[i] == "\n":
                    lexical_error(filename, start_line, start_col,
                                  "unterminated string literal")
                if source[i] == "\\":
                    value += source[i]
                    i += 1
                    col += 1
                    if i >= n:
                        lexical_error(filename, start_line, start_col,
                                      "unterminated string literal")
                    value += source[i]
                    i += 1
                    col += 1
                else:
                    value += source[i]
                    i += 1
                    col += 1
            if i >= n:
                lexical_error(filename, start_line, start_col,
                              "unterminated string literal")
            value += '"'
            i += 1
            col += 1
            tokens.append(("STRING", value, start_line, start_col))
            continue

        if c.isdigit():
            start_line, start_col = line, col
            value = ""
            while i < n and source[i].isdigit():
                value += source[i]
                i += 1
                col += 1
            if i < n and source[i] == ".":
                value += "."
                i += 1
                col += 1
                while i < n and source[i].isdigit():
                    value += source[i]
                    i += 1
                    col += 1
                tokens.append(("FLOAT", value, start_line, start_col))
            else:
                tokens.append(("INT", value, start_line, start_col))
            continue

        if c.isalpha() or c == "_":
            start_line, start_col = line, col
            value = ""
            while i < n and (source[i].isalnum() or source[i] == "_"):
                value += source[i]
                i += 1
                col += 1
            if value in KEYWORDS:
                tokens.append(("KEYWORD", value, start_line, start_col))
            else:
                tokens.append(("IDENT", value, start_line, start_col))
            continue

        if c in "+-*/=<>":
            start_line, start_col = line, col
            if i + 1 < n and source[i:i + 2] in TWO_CHAR_OPS:
                tokens.append(("OP", source[i:i + 2], start_line, start_col))
                i += 2
                col += 2
            elif c in ONE_CHAR_OPS:
                tokens.append(("OP", c, start_line, start_col))
                i += 1
                col += 1
            else:
                lexical_error(filename, line, col,
                              f"unexpected character '{c}'")
            continue

        if c in SEPARATORS:
            tokens.append(("SEP", c, line, col))
            i += 1
            col += 1
            continue

        lexical_error(filename, line, col, f"unexpected character '{c}'")

    return tokens


def format_token(token):
    t_type, t_value, t_line, t_col = token
    return f"({t_type}, {t_value}, {t_line}:{t_col})"


def main():
    if len(sys.argv) != 2:
        print(f"Usage: {sys.argv[0]} <source-file>", file=sys.stderr)
        sys.exit(2)

    filepath = sys.argv[1]
    if not os.path.isfile(filepath):
        print(f"Error: file '{filepath}' not found", file=sys.stderr)
        sys.exit(2)

    with open(filepath, "r", encoding="utf-8") as f:
        source = f.read()

    filename = os.path.basename(filepath)

    tokens = tokenize(source, filename=filename)
    for tok in tokens:
        print(format_token(tok))


if __name__ == "__main__":
    main()