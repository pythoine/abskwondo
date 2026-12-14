"""Select the existing Qt or GTK frontend without loading the other toolkit."""
from __future__ import annotations

import argparse
import sys
from . import __version__


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Abskwondo image metadata inspector and cleaner")
    frontend = parser.add_mutually_exclusive_group()
    frontend.add_argument("--gtk", action="store_true", help="Launch the GTK 4 interface")
    frontend.add_argument("--qt", action="store_true", help="Launch the Qt 6 interface (default)")
    parser.add_argument("--version", action="version", version=f"Abskwondo {__version__}")
    args = parser.parse_args(argv)
    # Toolkit launchers inspect sys.argv themselves. Do not pass our selector to them.
    sys.argv = [sys.argv[0]]
    if args.gtk:
        from .gtk_gui import main as launch
    else:
        from .qt_gui import main as launch
    return launch()


if __name__ == "__main__":
    raise SystemExit(main())
