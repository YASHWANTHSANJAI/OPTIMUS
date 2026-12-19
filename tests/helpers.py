"""Optimus is one big file, so the tests load just the parts they need.

load_block(start_marker, end_marker, **names) runs the source between two
markers in optimus.py with the given stand-ins for everything else.
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = open(os.path.join(ROOT, "optimus.py"), encoding="utf-8").read()


def load_block(start, end, **names):
    i = SOURCE.index(start)
    j = SOURCE.index(end, i)
    ns = dict(names)
    exec(compile(SOURCE[i:j], "optimus.py[%s]" % start[:20], "exec"), ns)
    return ns
