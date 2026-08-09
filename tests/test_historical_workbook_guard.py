"""Tests for _looks_like_canonical_workbook (the 2026-07-27 "all my
customers" ticket guard) -- catches historical_ryan drifting to a one-off
downloaded report snapshot instead of the real canonical accumulator.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.main import _looks_like_canonical_workbook  # noqa: E402


@pytest.mark.parametrize(
    "path,expected",
    [
        (r"C:\Users\EricVilla\Catom Trucking\Catom Trucking Shared - Documents"
         r"\Catom Trucking Shared Files\2026 RYAN MOVES - Copy.xlsx", True),
        (r"C:\Users\EricVilla\Downloads\2026 RYAN MOVES.xlsx", True),
        (r"C:\Users\EricVilla\Downloads\2026 RYAN MOVES.csv", True),
        # The exact stray file from the 2026-07-27 ticket.
        (r"C:\Users\EricVilla\OneDrive - Catom Trucking\Desktop\Ryan AI Equip"
         r"\New RYAN 2026-06-24 142013.csv", False),
        (r"C:\Users\EricVilla\Downloads\Order Master Report 2026-08-06 085920.csv", False),
        (r"C:\Users\EricVilla\Downloads\audit info 2026-08-06 085951.csv", False),
    ],
)
def test_looks_like_canonical_workbook(path: str, expected: bool) -> None:
    assert _looks_like_canonical_workbook(Path(path)) is expected
