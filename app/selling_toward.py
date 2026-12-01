"""Purchase Goals "Selling toward": items a player plans to sell to afford a
setup. The list lives on GearSetup.selling_toward as [{"itemId", "itemName",
"quantity"}]; this module searches what the player owns (the same storages the
Storages Viewer shows) and values entries at live Grand Exchange prices.
Their sale value only extends the setup's progress bar (a dimmed segment);
"Next purchase" and slot colours keep using liquid coins alone.

This module imports app.possessions and app.purchase_goals at module level, so
purchase_goals imports it only inside functions (never at module level) to
avoid an import cycle.
"""
from typing import Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from app.models import GameAccount
from app.possessions import get_owned_breakdown, resolve_item_display
from app.purchase_goals import (
    COINS_ITEM_ID,
    derived_price_for,
    get_latest_prices,
    get_mapping,
    unit_price_for,
)

SEARCH_LIMIT = 20


def _unit_price(item_id: int, prices: dict) -> Optional[int]:
    price, _ = unit_price_for(item_id, prices)
    if price is None:
        price, _ = derived_price_for(item_id, prices)
    return price


def owned_totals(db: Session, game_account: GameAccount) -> Dict[int, int]:
    """{item_id: total owned across every storage}, coins excluded (coins are
    already the liquid side of the progress bar).
    """
    return {
        item_id: entry["total"]
        for item_id, entry in get_owned_breakdown(db, game_account).items()
        if item_id != COINS_ITEM_ID and entry["total"] > 0
    }


def search_owned_items(db: Session, game_account: GameAccount, query: str, limit: int = SEARCH_LIMIT) -> List[dict]:
    """Owned items whose name matches `query` (starts-with first, then
    contains), for the "Selling toward" search box. Each result carries the
    quantity owned and its current unit price (None if it has no GE value).
    """
    q = (query or "").strip().lower()
    if not q:
        return []
    mapping, _ = get_mapping()
    prices, _ = get_latest_prices()
    breakdown = get_owned_breakdown(db, game_account)
    starts, contains = [], []
    for item_id, entry in breakdown.items():
        if item_id == COINS_ITEM_ID or entry["total"] <= 0:
            continue
        display = resolve_item_display(item_id, entry.get("itemName"), mapping)
        name = display["name"]
        low = name.lower()
        if q not in low:
            continue
        row = {
            "id": item_id,
            "name": name,
            "icon": display["icon"],
            "owned": entry["total"],
            "tradeable": display["tradeable"],
            "unitPrice": _unit_price(item_id, prices),
        }
        (starts if low.startswith(q) else contains).append(row)
    key = lambda r: (len(r["name"]), r["name"].lower())
    starts.sort(key=key)
    contains.sort(key=key)
    return (starts + contains)[:limit]


def resolve_selling_toward(
    raw: Optional[list], owned: Dict[int, int], mapping: dict, prices: dict
) -> Tuple[List[dict], int]:
    """Turns a stored list into the rows the page renders plus the total sale
    value. Quantity is clamped to what is owned right now (the stored number is
    kept, so re-acquiring an item restores it). Items with no GE value are
    listed with value None and add nothing.
    """
    rows: List[dict] = []
    total = 0
    for entry in raw or []:
        item_id = entry.get("itemId")
        if not isinstance(item_id, int):
            continue
        have = owned.get(item_id, 0)
        wanted = int(entry.get("quantity") or 0)
        quantity = min(wanted, have)
        display = resolve_item_display(item_id, entry.get("itemName"), mapping)
        unit = _unit_price(item_id, prices)
        value = unit * quantity if unit is not None else None
        if value:
            total += value
        rows.append({
            "itemId": item_id,
            "itemName": display["name"],
            "icon": display["icon"],
            "quantity": quantity,
            # What is stored, before clamping to what is owned: the page sends
            # it back unchanged when another row is edited.
            "requested": wanted,
            "owned": have,
            "unitPrice": unit,
            "value": value,
        })
    return rows, total
