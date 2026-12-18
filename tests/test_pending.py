"""Tests for loading, applying and removing pending transactions."""

from __future__ import annotations

from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest
from beancount import loader

from beanschedule import actions, reconcile
from beanschedule.narration import comment_narration
from beanschedule.pending import (
    load_pending_transactions,
    remove_pending_transactions,
)

PENDING = """; Pending transactions
2026-02-20 * "Amazon" "Wireless headphones ordered"
  Assets:Checking  -89.99 USD ; plain comment
  Expenses:Electronics:Audio  85.00 USD ;; Bose QuietComfort 45 ; trailing
  Expenses:Shopping:Shipping  4.99 USD ;; ignored
    narration: "explicit"
"""


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("  Expenses:Food 10 USD ;; lunch", "lunch"),
        ("  Expenses:Food 10 USD ;;  padded  ; extra", "padded"),
        ("  Expenses:Food 10 USD ; plain", None),
        ("  Expenses:Food 10 USD ; ; spaced", None),
        ("  Expenses:Food 10 USD ;; ;", None),
        ("  Expenses:Food 10 USD", None),
    ],
)
def test_comment_narration_matches_autobean(line: str, expected: str | None) -> None:
    assert comment_narration(line) == expected


def test_load_pending_applies_comment_narration(tmp_path: Path) -> None:
    path = tmp_path / "pending.bean"
    path.write_text(PENDING, encoding="utf-8")
    pending = load_pending_transactions(path)
    assert len(pending) == 1
    txn = pending[0]
    assert txn.lineno == 2
    meta = {posting.account: posting.metadata for posting in txn.postings}
    assert meta["Assets:Checking"] == {}
    assert meta["Expenses:Electronics:Audio"] == {"narration": "Bose QuietComfort 45"}
    assert meta["Expenses:Shopping:Shipping"] == {"narration": "explicit"}


def test_pending_comment_narration_survives_reconcile(tmp_path: Path) -> None:
    path = tmp_path / "pending.bean"
    path.write_text(PENDING, encoding="utf-8")
    pending = load_pending_transactions(path)
    entries, _errors, options = loader.load_string(
        """option "operating_currency" "USD"
2020-01-01 open Assets:Checking
2020-01-01 open Expenses:Electronics:Audio
2020-01-01 open Expenses:Shopping:Shipping

2026-02-21 * "Amazon" "AMZN 1234"
  Assets:Checking  -89.99 USD
  Expenses:Electronics:Audio  89.99 USD
"""
    )
    plan = reconcile.plan(list(entries), [], pending, options, today=date(2026, 2, 22))
    assert len(plan.pending) == 1
    enriched = reconcile.enrich_pending(plan.pending[0])
    audio = next(
        posting
        for posting in enriched.postings
        if posting.account == "Expenses:Electronics:Audio"
    )
    assert audio.meta == {"narration": "Bose QuietComfort 45"}
    assert 'narration: "Bose QuietComfort 45"' in actions.render(enriched)


def test_remove_pending_preserves_comments_and_other_entries(tmp_path: Path) -> None:
    path = tmp_path / "pending.bean"
    path.write_text(
        "; Pending file\n"
        '2026-02-20 * "Amazon" "One"\n'
        "  Assets:Checking  -10.00 USD\n"
        "  Expenses:Audio    10.00 USD ;; first note\n"
        "\n"
        '2026-02-21 * "Target" "Two"\n'
        "  Assets:Checking  -20.00 USD\n"
        "  Expenses:Shopping 20.00 USD ;; keep this note\n",
        encoding="utf-8",
    )
    pending = load_pending_transactions(path)
    remove_pending_transactions(path, [pending[0]])
    updated = path.read_text(encoding="utf-8")
    assert "; Pending file" in updated
    assert '"Amazon"' not in updated
    assert '2026-02-21 * "Target" "Two"' in updated
    assert ";; keep this note" in updated
    assert ";; first note" not in updated


def test_remove_pending_falls_back_to_matching_fields(tmp_path: Path) -> None:
    path = tmp_path / "pending.bean"
    path.write_text(
        '2026-02-20 * "Amazon" "One"\n'
        "  Assets:Checking  -10.00 USD\n"
        "  Expenses:Audio    10.00 USD ;; note\n",
        encoding="utf-8",
    )
    pending = load_pending_transactions(path)
    remove_pending_transactions(path, [replace(pending[0], lineno=None)])
    updated = path.read_text(encoding="utf-8")
    assert "Amazon" not in updated
