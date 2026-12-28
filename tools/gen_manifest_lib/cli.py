"""CLI entry ``main`` of the ``manifest`` module (private implementation).

Argparse: ``--root`` (default: repository root = directory that is the parent
of ``tools/``, computed from the facade file location — independent of this
package's depth) and a required mutually exclusive group ``--write`` |
``--check``. Usage errors are printed to stderr by argparse and raise
``SystemExit(2)``; ``--check`` returns ``check(root)``, ``--write`` returns
``write(root)``.
"""
from __future__ import annotations

import argparse
import os

from .check import check
from .write import write

# Facade location (parent of this package = tools/); repo root is its parent.
_TOOLS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _repo_root() -> str:
    """Repository root = parent of tools/, independent of internal depth."""
    return os.path.dirname(_TOOLS_DIR)


def _build_parser() -> argparse.ArgumentParser:
    """CLI contract: [--root ROOT] (--write | --check), --write|--check required."""
    parser = argparse.ArgumentParser(
        description="Generate docs-manifest.yaml from frontmatter.")
    parser.add_argument("--root", default=_repo_root(),
                        help="repository root (default: parent of tools/)")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--write", action="store_true",
                       help="atomically regenerate the manifest")
    group.add_argument("--check", action="store_true",
                       help="byte-compare generated manifest against on-disk file")
    return parser


def main(argv: list | None = None) -> int:
    """CLI entry: ``--check`` -> check(root), ``--write`` -> write(root)."""
    args = _build_parser().parse_args(argv)
    if args.check:
        return check(args.root)
    return write(args.root)