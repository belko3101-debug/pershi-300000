"""Live check of a parser against the real site, without the bot or the DB.

Usage:
    python -m app.check_parser alberlet
    python -m app.check_parser alberlet --details 2
"""
from __future__ import annotations

import argparse
import asyncio
import sys

from app.parsers import BlockedError, LayoutError, ParserError, get_parsers
from app.parsers.common import district_label
from app.parsers.http import PoliteClient


async def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("source")
    ap.add_argument("--details", type=int, default=0, help="also fetch N detail pages")
    args = ap.parse_args()

    parsers = get_parsers()
    parser = parsers.get(args.source)
    if not parser:
        print(f"Unknown or disabled source. Enabled: {', '.join(parsers)}")
        return 2
    async with PoliteClient() as client:
        try:
            items = await parser.fetch_listings(client)
        except BlockedError as e:
            print(f"BLOCKED by anti-bot protection: {e}")
            return 1
        except LayoutError as e:
            print(f"LAYOUT problem: {e}")
            return 1
        except ParserError as e:
            print(f"ERROR: {e}")
            return 1
        for it in items[: args.details]:
            await parser.enrich(client, it)

    print(f"OK: {len(items)} listings from {parser.display_name}\n")
    for it in items[:15]:
        print(
            f"- {it.external_id} | {it.price_huf or '?'} HUF | {district_label(it.district)} ker | "
            f"{it.rooms if it.rooms is not None else '?'}{'+' + str(it.half_rooms) + ' fél' if it.half_rooms else ''} szoba | "
            f"{it.area or '?'} m² | furn={it.furnished} pets={it.pets}\n  {it.title[:80]}\n  {it.url}\n  photo: {it.photo_url}"
        )
    missing = {
        f: sum(1 for i in items if getattr(i, f) in (None, ""))
        for f in ("price_huf", "district", "rooms", "area", "photo_url")
    }
    print(f"\nMissing fields (of {len(items)}): {missing}")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
