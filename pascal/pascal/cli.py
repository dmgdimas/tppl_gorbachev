import json
import sys

from .errors import PascalError
from .interpreter import Interpreter


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("usage: python main.py path/to/program.pas", file=sys.stderr)
        return 1
    path = args[0]
    try:
        with open(path, encoding="utf-8") as source_file:
            source = source_file.read()
    except OSError as exc:
        print(f"error: cannot read file {path!r}: {exc.strerror}", file=sys.stderr)
        return 1
    except UnicodeDecodeError:
        print(f"error: cannot read file {path!r}: invalid UTF-8 encoding", file=sys.stderr)
        return 1
    try:
        result = Interpreter().run(source)
    except PascalError as exc:
        print(exc.format(path), file=sys.stderr)
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0