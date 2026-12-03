"""Обёртка для запуска из корня репозитория: python main.py program.pas"""

from pascal.cli import main

if __name__ == "__main__":
    raise SystemExit(main())