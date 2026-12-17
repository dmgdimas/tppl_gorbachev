"""python main.py program.glow [--device ПОРТ] - собирает Java и запускает Main"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "src"
OUT = HERE / "out"
MAIN_CLASS = "Main"


def sources():
    return sorted(SRC.rglob("*.java"))


def needs_build(files):
    marker = OUT / (MAIN_CLASS.replace(".", "/") + ".class")
    if not marker.exists():
        return True
    stamp = marker.stat().st_mtime
    return any(path.stat().st_mtime > stamp for path in files)


def main():
    files = sources()
    if not files:
        print(f"не найдены .java файлы в {SRC}", file=sys.stderr)
        return 1
    if needs_build(files):
        OUT.mkdir(exist_ok=True)
        subprocess.run(["javac", "-encoding", "UTF-8", "-d", str(OUT)]
                       + [str(p) for p in files], check=True)
    return subprocess.call(["java", "-cp", str(OUT), MAIN_CLASS] + sys.argv[1:])


if __name__ == "__main__":
    sys.exit(main())