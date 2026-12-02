#!/usr/bin/env python3
"""Run the watch logic against every fake scenario in tests/world.py and print what it does."""

import datetime
import shutil
import sys

import world
from world import watch

for name, (st, w) in world.scenarios().items():
    root = world.make_root(st)
    print("=== %s" % name)
    try:
        watch.run_check(w, root, datetime.date(2026, 12, 2), dry_run="--apply" not in sys.argv)
    finally:
        shutil.rmtree(root)
    print()
