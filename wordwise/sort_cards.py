"""Menu action that puts new cards in order of frequency (see card_order.py)."""

from __future__ import annotations

from aqt import mw
from aqt.operations import CollectionOp, QueryOp
from aqt.utils import askUser, showInfo, showWarning, tooltip, tr

from . import auto_fill, card_order, config_schema


def _remarks(plan: card_order.Plan) -> str:
    text = ""
    if plan.without_frequency:
        text += (
            f"\n\nWithout a frequency, so they go last: {plan.without_frequency}. "
            "Fill Missing Fields… can fill in words that are in your frequency list."
        )
    if plan.example:
        word, number, rank = plan.example
        text += (
            f"\n\nWith another number than your frequency list: {plan.differing}, "
            f'e.g. "{word}" has {number} instead of {rank}. Versions of Wordwise before 0.4.0 saved word counts, '
            "which put rare words first. To replace them, empty the field with Notes ▸ Find and Replace… in the "
            "Browser, run Fill Missing Fields…, then sort again."
        )
    if plan.problems:
        text += "\n\nNot sorted (fix in Tools ▸ Wordwise Settings…):\n" + "\n".join(plan.problems)
    return text


def _advice(plan: card_order.Plan) -> str:
    """How to make Anki show new cards in the sorted order, if its deck options don't."""
    if not plan.other_order:
        return ""
    names = ", ".join(f'"{name}"' for name in plan.other_order)
    return (
        f"\n\nWith the deck options {names}, Anki can still show new cards in another order. To get the most "
        "common words first, open the options of the deck you study and choose:\n"
        f"{tr.deck_config_new_gather_priority()}: {tr.deck_config_new_gather_priority_position_lowest_first()}\n"
        f"{tr.deck_config_new_card_sort_order()}: {tr.deck_config_sort_order_gather()}"
    )


def _on_planned(plan: card_order.Plan) -> None:
    count = sum(len(card_ids) for card_ids in plan.queues)
    if not count:
        found = "your new cards are already in order" if plan.card_count else "there are no new cards to sort"
        showInfo(f"Wordwise: {found}." + _remarks(plan) + _advice(plan), parent=mw)
        return

    text = (
        f"New cards to sort by frequency: {count}\n\n"
        "The most common words will come first. Cards you have already studied don't change, "
        "and Edit ▸ Undo brings back the old order." + _remarks(plan) + "\n\nSort them now?"
    )
    if not askUser(text, parent=mw):
        return

    def on_success(_) -> None:
        done = f"Wordwise: sorted {count} new cards."
        if plan.other_order:
            showInfo(done + _advice(plan), parent=mw)
        else:
            tooltip(done, parent=mw)

    CollectionOp(mw, lambda col: card_order.apply(col, plan)).success(on_success).run_in_background()


def sort_new_cards() -> None:
    if mw.col is None:
        return
    cfg = config_schema.get_config()
    if not any(profile.get("frequency_field") for profile in cfg["profiles"]):
        showWarning(
            "None of your Wordwise profiles has a Frequency field. Choose one in Tools ▸ Wordwise Settings… first.",
            parent=mw,
        )
        return
    auto_fill.stop()
    QueryOp(parent=mw, op=lambda col: card_order.plan(col, cfg), success=_on_planned).with_progress(
        "Wordwise: looking at your new cards…"
    ).run_in_background()
