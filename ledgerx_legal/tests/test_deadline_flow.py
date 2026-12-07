from datetime import date

import pytest

from ledgerx_legal.engine.inputs import can_confirm, ensure_not_past_due, parse_start_date


def test_confirm_refused_for_not_reviewed_rule():
	assert can_confirm("Not reviewed") is False
	assert can_confirm("") is False
	assert can_confirm("Reviewed") is True


@pytest.mark.parametrize("bad", [None, "", "  ", "not-a-date", "2026-13-40"])
def test_missing_or_invalid_start_rejected(bad):
	with pytest.raises(ValueError):
		parse_start_date(bad)


def test_valid_start_parsed():
	assert parse_start_date("2026-03-01") == date(2026, 3, 1)
	assert parse_start_date("2026-03-01 10:00:00") == date(2026, 3, 1)


def test_past_start_ok_but_passed_deadline_rejected():
	ensure_not_past_due(date(2026, 12, 20), date(2026, 12, 7))
	with pytest.raises(ValueError):
		ensure_not_past_due(date(2026, 12, 1), date(2026, 12, 7))
