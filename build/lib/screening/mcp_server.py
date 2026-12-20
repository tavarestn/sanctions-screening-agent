"""MCP server exposing screening as a tool, so an AI assistant can screen names on request.

    python -m screening.mcp_server --watchlist data/sample_watchlist.csv

Then register it in any MCP client (Claude Desktop, Claude Code, etc.) as a stdio server.
The tool returns scored hits with reasons; it never decides whether a customer is a true match.
"""
from __future__ import annotations

import argparse
import os

from mcp.server.mcpserver import MCPServer

from .matcher import Watchlist, screen
from .paths import sample_watchlist

server = MCPServer("sanctions-screening")
_WATCHLIST: Watchlist | None = None


def _wl() -> Watchlist:
    global _WATCHLIST
    if _WATCHLIST is None:
        _WATCHLIST = Watchlist.from_csv(os.getenv("WATCHLIST_PATH") or str(sample_watchlist()))
    return _WATCHLIST


@server.tool()
def screen_name(name: str, kind: str = "any", birth_year: str | None = None,
                country: str | None = None, threshold: float = 85.0) -> list[dict]:
    """Screen a person or entity name against the configured sanctions watchlist.

    kind: 'person', 'entity' or 'any'. birth_year (YYYY) and country (ISO-2) refine the score.
    Returns potential matches with a score and the reasons behind it. A human must confirm any match.
    """
    return [h.to_dict() for h in screen(name, _wl(), kind=kind, birth_year=birth_year,
                                        country=country, threshold=threshold)]


def main() -> None:
    ap = argparse.ArgumentParser(prog="screening-mcp")
    ap.add_argument("--watchlist", default=None)
    a = ap.parse_args()
    if a.watchlist:
        os.environ["WATCHLIST_PATH"] = a.watchlist
    server.run()


if __name__ == "__main__":
    main()
