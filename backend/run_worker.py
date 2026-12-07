"""Dedicated Recovery & Background Worker service entrypoint (for systemd / Docker worker container)."""

from __future__ import annotations

import os
import signal
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from autohost.db import db
from autohost.recovery import recovery_manager

_running = True


def _handle_sig(_signum, _frame):
    global _running
    _running = False


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, _handle_sig)
    signal.signal(signal.SIGINT, _handle_sig)
    db.run_migrations()
    recovery_manager.start()
    print("AutoHost Project Recovery Manager worker started.")
    try:
        while _running:
            time.sleep(1)
    finally:
        recovery_manager.stop()
        db.close()
        print("AutoHost Project Recovery Manager worker stopped gracefully.")
