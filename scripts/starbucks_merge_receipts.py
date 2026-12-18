#!/usr/bin/env python3
"""Merge browser-pulled Starbucks receipts into the canonical ledger.

This is the second half of the browser fetch path. The first half (a signed-in
browser reading starbucks.ca/account/history and each "View receipt" dialog)
only produces a JSON file; this script merges that file into
data/starbucks/history.json and does nothing else. Aggregations and diagrams
are regenerated separately by starbucks_import.py and
render_starbucks_map.py, so a fetch can be reviewed in the ledger before
anything derived from it is rebuilt.

Usage: python3 scripts/starbucks_merge_receipts.py receipts.json
       [--ledger data/starbucks/history.json]

receipts.json:
  {"purchases": [{"receipt": "73593096", "local_date": "2026-12-18",
                  "local_time": "10:22",          # HH:MM, store-local
                  "store_name": "221 Queen Street West",
                  "store_number": "82862-311997", # or null if unknown
                  "items": ["Venti Starbucks Iced Coffee Blend"],
                  "total": 6.25, "stars_earned": 7.9,
                  # optional: "stars_redeemed": 60, "currency": "CAD",
                  # "utc_offset_hours": -5 (default; -4 during EDT)
                 }],
   "stars_events": [{"local_date": "2026-11-23", "local_time": "09:00",
                     "label": "promotion", "delta": 50}]}  # optional

Receipt numbers are the dedupe key, so re-running the same file adds no
visits. Builds canonical visits in the
exact shape starbucks_history.api_visits produces, merges them via
merge_history (canonical-events adapter path), then fixes the observation
stubs' provenance to browser_receipt and appends the Stars entries
merge_history only adds from raw API history items.
"""

import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))

from starbucks_history import key, merge_history, stable_id  # noqa: E402

DEFAULT_LEDGER = REPO / "data" / "starbucks" / "history.json"


def build(p: dict) -> tuple[dict, dict | None]:
    local = datetime.fromisoformat(f"{p['local_date']}T{p['local_time']}:00")
    offset = timedelta(hours=p.get("utc_offset_hours", -5))
    utc = (local - offset).replace(tzinfo=timezone.utc)
    currency = p.get("currency", "CAD")
    # Short in-cafe receipt numbers may repeat across stores/days; disambiguate.
    rid = p["receipt"]
    if len(rid) < 8:
        rid = f"{rid}-{p['local_date']}-{p['local_time'].replace(':', '')}"
    oid = f"browser_receipt:{rid}"
    items = [
        {"name": n, "name_key": key(n), "quantity": None} for n in p["items"]
    ]
    visit = {
        "visit_id": stable_id("browser_receipt", p["receipt"]),
        "status": "active",
        "occurred_at": utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "occurred_at_precision": "minute",
        "time_basis": "utc",
        "local_date": p["local_date"],
        "local_second": local.strftime("%Y-%m-%d %H:%M:%S"),
        "source_profile_countries": ["US"] if currency == "USD" else ["CA"],
        "currency": currency,
        "amount_lines_sum": None,
        "amount_order_total": p["total"],
        "store": {
            "name_raw": p["store_name"],
            "name_key": key(p["store_name"]),
            "catalog_store_number": p["store_number"],
            "in_gta_catalog": False,
            "standalone": False,
            "region": None,
            "match_method": "unresolved",
        },
        "items": items,
        "source_kinds": ["browser_receipt"],
        "source_observation_ids": [oid],
        "dedupe": {"method": "receipt_number", "confidence": "exact"},
    }
    stars = []
    if p.get("stars_earned"):
        stars.append({
            "star_id": stable_id("browser_receipt_stars", rid),
            "occurred_on": p["local_date"],
            "occurred_on_precision": "day",
            "stars_delta": p["stars_earned"],
            "point_type": "Points",
            "source_kind": "browser_receipt",
            "source_observation_id": f"{oid}:stars",
            "status": "active",
        })
    if p.get("stars_redeemed"):
        stars.append({
            "star_id": stable_id("browser_receipt_stars_redeemed", rid),
            "occurred_on": p["local_date"],
            "occurred_on_precision": "day",
            "stars_delta": -p["stars_redeemed"],
            "point_type": "Points",
            "source_kind": "browser_receipt",
            "source_observation_id": f"{oid}:stars_redeemed",
            "status": "active",
        })
    return visit, stars


def build_event(e: dict) -> dict:
    """Standalone Stars activity (bonus/redemption with no purchase receipt)."""
    tag = f"{e['local_date']}-{e.get('local_time', '0000').replace(':', '')}-{e['label']}"
    return {
        "star_id": stable_id("browser_stars_event", tag),
        "occurred_on": e["local_date"],
        "occurred_on_precision": "day",
        "stars_delta": e["delta"],
        "point_type": "Points",
        "source_kind": "browser_receipt",
        "source_observation_id": f"browser_event:{tag}:stars",
        "status": "active",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("receipts", type=Path, help="browser-pulled receipts JSON")
    parser.add_argument("--ledger", type=Path, default=DEFAULT_LEDGER)
    args = parser.parse_args()
    ledger_path = args.ledger
    week = json.loads(args.receipts.read_text())
    visits, stars = [], []
    for p in week["purchases"]:
        v, ss = build(p)
        visits.append(v)
        stars.extend(ss)
    for e in week.get("stars_events", []):
        stars.append(build_event(e))

    before = json.loads(ledger_path.read_text())
    n_visits_before = len(before["visits"])
    known_star_ids = {s.get("source_observation_id") for s in before.get("stars", [])}

    ledger = merge_history(ledger_path, visits)

    # merge_history's adapter path labels observation stubs api_export;
    # restore honest provenance for the ones this job added.
    new_oids = {v["source_observation_ids"][0] for v in visits}
    for obs in ledger["observations"]:
        if obs.get("observation_id") in new_oids:
            obs["record_type"] = "browser_receipt"
            obs["source_kind"] = "browser_receipt"

    added_stars = 0
    for star in stars:
        if star["source_observation_id"] not in known_star_ids:
            ledger.setdefault("stars", []).append(star)
            added_stars += 1

    ledger["sources"] = sorted(
        set(ledger.get("sources", []))
        | {o.get("source_kind") for o in ledger["observations"] if o.get("source_kind")}
    )
    ledger_path.write_text(json.dumps(ledger, indent=2, ensure_ascii=False) + "\n")
    print(
        f"visits {n_visits_before} -> {len(ledger['visits'])} "
        f"(+{len(ledger['visits']) - n_visits_before}), stars +{added_stars}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
