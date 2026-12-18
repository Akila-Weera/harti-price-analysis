import argparse
from pathlib import Path

from .analysis import reconcile, report
from .pipeline import build, download, extract


def main():
    cli = argparse.ArgumentParser(description="Work with HARTI daily prices")
    commands = cli.add_subparsers(dest="action", required=True)
    for name, function, args in [
        ("download", download, ("manifest", "output")),
        ("extract", extract, ("source", "output")),
        ("build", build, ("source", "output")),
        ("report", report, ("path", "output")),
        ("reconcile", reconcile, ("path", "original")),
    ]:
        cmd = commands.add_parser(name)
        for arg in args:
            cmd.add_argument(arg, type=Path)
        if name == "download":
            cmd.add_argument("--limit", type=int, default=1)
        cmd.set_defaults(function=function)
    options = vars(cli.parse_args())
    if options.get("limit", 1) < 1:
        cli.error("--limit must be positive")
    function = options.pop("function")
    options.pop("action")
    function(**options)


if __name__ == "__main__":
    main()
