import argparse
from pathlib import Path

from bootstrap.orders import execute


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    parser.add_argument("key")
    parser.add_argument("label", nargs="?")
    args = parser.parse_args(argv)
    try:
        print(execute(args.path, args.key, args.label))
    except ValueError as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
