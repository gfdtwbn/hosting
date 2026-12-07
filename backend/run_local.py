"""Local / zero-dependency entrypoint for AutoHost."""

from __future__ import annotations

import argparse
import os
import sys

# Ensure backend/ is on sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from autohost.config import settings
from autohost.standalone_app import run_standalone

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run AutoHost standalone server")
    parser.add_argument("--host", default=os.getenv("AUTOHOST_HOST", settings.host))
    parser.add_argument("--port", type=int, default=int(os.getenv("AUTOHOST_PORT", str(settings.port))))
    args = parser.parse_args()
    run_standalone(host=args.host, port=args.port)
