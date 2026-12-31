"""Genesis command-line interface.

Usage:
    genesis list
    genesis run <module> --param key=value [--param key=value ...] [--out DIR]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from genesis.core.pipeline import export, run
from genesis.registry import MODULES

DISCLAIMER = (
    "Genesis is proprietary software, provided AS IS with no warranty.\n"
    "All outputs are theoretical estimates only, not validated against\n"
    "real-world data. You are solely responsible for verifying any design\n"
    "before building, printing, or using it. See TERMS_AND_DISCLAIMER.md\n"
    "and LICENSE.md for full terms.\n"
)


def _parse_params(pairs: list[str]) -> dict[str, float | str]:
    params: dict[str, float | str] = {}
    for pair in pairs:
        key, _, value = pair.partition("=")
        if not _:
            raise SystemExit(f"Invalid --param '{pair}', expected key=value")
        try:
            params[key] = float(value)
        except ValueError:
            params[key] = value
    return params


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="genesis")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("list", help="List available modules")

    run_parser = sub.add_parser("run", help="Run a module")
    run_parser.add_argument("module", choices=sorted(MODULES))
    run_parser.add_argument(
        "--param", action="append", default=[], help="key=value, repeatable"
    )
    run_parser.add_argument("--out", default="./genesis_output", help="Output directory")

    args = parser.parse_args(argv)

    print(DISCLAIMER)

    if args.command == "list":
        for module_name in sorted(MODULES):
            print(module_name)
        return 0

    if args.command == "run":
        module = MODULES[args.module]
        params = _parse_params(args.param)
        output = run(module, params)
        paths = export(output, Path(args.out), args.module)
        result = {
            "predictions": output.simulation.predictions,
            "warnings": output.simulation.warnings,
            "files": {k: str(v) for k, v in paths.items()},
        }
        print(json.dumps(result, indent=2))
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
