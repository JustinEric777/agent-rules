import argparse
from pathlib import Path

from bootstrap.dispatch import lifecycle
from bootstrap.orders import execute


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    parser.add_argument("key")
    parser.add_argument("label", nargs="?")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--cancel", action="store_true")
    group.add_argument("--status", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.status or args.cancel:
            if args.label is not None:
                parser.error("unexpected label")
            with lifecycle(args.path) as service:
                if args.cancel:
                    service.cancel(args.key)
                result = service.get(args.key).status.value
        else:
            result = execute(args.path, args.key, args.label)
        print(result)
    except ValueError as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
