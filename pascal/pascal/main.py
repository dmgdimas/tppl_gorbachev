"""Точка входа: python main.py path/to/program.pas"""

import sys
from pathlib import Path

# работает и как `python pascal/main.py`, и как `python main.py` внутри каталога
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pascal.cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())