"""Command line handling for scripts run through `blender --python x.py -- args`."""

import argparse
import sys

from .paths import PipelineError


def script_args():
    """Arguments after "--"; everything before it belongs to Blender."""
    return sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []


def parser(prog, description):
    return argparse.ArgumentParser(prog=prog, description=description, allow_abbrev=False)


def add_scene_source(arg_parser):
    group = arg_parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--source", help="existing .blend inside blender-assets")
    group.add_argument("--builder", help="module name in scripts/builders (without .py)")


def run(main):
    """Run a script entry point and turn expected errors into exit code 1.

    Unexpected exceptions propagate; the runner passes --python-exit-code 1 so
    Blender still exits non-zero.
    """
    try:
        main()
    except PipelineError as error:
        sys.stdout.flush()
        print(f"ERROR: {error}", file=sys.stderr, flush=True)
        sys.exit(1)
