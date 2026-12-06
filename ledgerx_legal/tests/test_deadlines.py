import os
import sys
from datetime import date

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from ledgerx_legal.engine.deadlines import Calendar, Rule, compute_deadline  # noqa: E402

EG = Calendar(weekend_days={4, 5}, holidays=set(), recess=[])  # Friday, Saturday


def test_days_exclude_start():
	assert compute_deadline(date(2026, 3, 1), Rule(days=30), EG).due == date(2026, 3, 31)


def test_include_start_day():
	assert compute_deadline(date(2026, 3, 1), Rule(days=30, exclude_start=False), EG).due == date(2026, 3, 30)


def test_roll_off_weekend():
	r = compute_deadline(date(2026, 3, 4), Rule(days=30), EG)
	assert r.due == date(2026, 4, 5)  # counted end Friday 2026-04-03, Saturday skipped too
	assert any("moved" in s.lower() for s in r.steps)


def test_roll_off_holiday():
	cal = Calendar({4, 5}, {date(2026, 4, 5)}, [])
	assert compute_deadline(date(2026, 3, 4), Rule(days=30), cal).due == date(2026, 4, 6)


def test_no_roll_when_disabled():
	assert compute_deadline(date(2026, 3, 4), Rule(days=30, roll_forward=False), EG).due == date(2026, 4, 3)


def test_recess_extend_to_end():
	cal = Calendar({4, 5}, set(), [(date(2026, 7, 1), date(2026, 9, 30))])
	r = compute_deadline(date(2026, 6, 15), Rule(days=30, recess_policy="extend_to_end"), cal)
	assert r.due == date(2026, 10, 1)
	assert any("recess" in s.lower() for s in r.steps)


def test_recess_ignored_when_policy_none():
	cal = Calendar({4, 5}, set(), [(date(2026, 7, 1), date(2026, 9, 30))])
	assert compute_deadline(date(2026, 6, 15), Rule(days=30), cal).due == date(2026, 7, 15)


def test_months_end_of_month_clamps():
	# 28 Feb 2026 is a Saturday: without the roll the clamp alone gives 28 Feb; with it, Sunday 1 Mar
	assert compute_deadline(date(2026, 1, 31), Rule(days=1, unit="months", roll_forward=False), EG).due == date(2026, 2, 28)
	assert compute_deadline(date(2026, 1, 31), Rule(days=1, unit="months"), EG).due == date(2026, 3, 1)


def test_years_leap_day_clamps():
	assert compute_deadline(date(2024, 2, 29), Rule(days=1, unit="years"), EG).due == date(2025, 3, 2)  # 28 Feb is Fri, 1 Mar Sat -> Sun 2 Mar


def test_zero_days_rejected():
	with pytest.raises(ValueError):
		compute_deadline(date(2026, 3, 1), Rule(days=0), EG)


@pytest.mark.parametrize("bad", [dict(unit="weeks"), dict(calendar="julian"), dict(recess_policy="skip")])
def test_unknown_options_rejected(bad):
	with pytest.raises(ValueError):
		compute_deadline(date(2026, 3, 1), Rule(days=5, **bad), EG)


def test_hijri_month_rule():
	from hijridate import Hijri

	expected = Hijri(1447, 2, 15).to_gregorian()
	start = Hijri(1447, 1, 15).to_gregorian()
	no_weekend = Calendar(set(), set(), [])
	assert compute_deadline(start, Rule(days=1, unit="months", calendar="hijri"), no_weekend).due == date(
		expected.year, expected.month, expected.day
	)


def test_hijri_year_boundary():
	from hijridate import Hijri

	start = Hijri(1447, 12, 20).to_gregorian()
	expected = Hijri(1448, 1, 20).to_gregorian()
	r = compute_deadline(date(start.year, start.month, start.day), Rule(days=1, unit="months", calendar="hijri"), Calendar(set(), set(), []))
	assert r.due == date(expected.year, expected.month, expected.day)


def test_steps_explain_every_adjustment():
	r = compute_deadline(date(2026, 3, 4), Rule(days=30), EG)
	assert r.steps and r.steps[-1].lower().startswith("due")
	plain = compute_deadline(date(2026, 3, 1), Rule(days=30), EG)
	assert not any("moved" in s.lower() for s in plain.steps)
