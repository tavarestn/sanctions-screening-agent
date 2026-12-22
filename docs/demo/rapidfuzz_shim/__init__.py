"""Pure-Python stand-in for the parts of rapidfuzz used by sanctions-screening-agent.

Used only by the in-browser demo (Pyodide has no rapidfuzz build). Same formulas as
rapidfuzz 3.x; verified against the real library in docs/demo/verify_shim.py.
"""
from . import fuzz, process  # noqa: F401
from .distance import JaroWinkler  # noqa: F401
