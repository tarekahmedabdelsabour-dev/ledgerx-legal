from datetime import date

from ledgerx_legal.engine.deadlines import Calendar, Rule, compute_deadline
from ledgerx_legal.engine.review import needs_rereview
from ledgerx_legal.seed import egypt


def test_egypt_seed_marks_every_rule_not_reviewed():
	assert egypt.RULES
	for r in egypt.RULES:
		assert "review_status" not in r and "review_status" not in egypt.RULE_DEFAULTS
		assert "not reviewed" in r["description"].lower()


def test_egypt_is_default_and_weekend_is_friday_saturday():
	assert egypt.JURISDICTION["is_default"] == 1
	assert set(egypt.JURISDICTION["weekend_days"]) == {4, 5}


def test_every_seeded_rule_is_computable_and_unique():
	names = [r["rule_name"] for r in egypt.RULES]
	assert len(names) == len(set(names))
	cal = Calendar({4, 5}, set(), [])
	for r in egypt.RULES:
		rule = Rule(days=r["days"], **{k: (bool(v) if isinstance(v, int) else v) for k, v in egypt.RULE_DEFAULTS.items()})
		assert compute_deadline(date(2026, 3, 1), rule, cal).due > date(2026, 3, 1)


def test_editing_a_reviewed_rule_requires_new_review():
	old = {"review_status": "Reviewed", "days": 40, "unit": "days"}
	assert needs_rereview(old, {**old, "days": 30})
	assert not needs_rereview(old, {**old})
	assert not needs_rereview({**old, "review_status": "Not reviewed"}, {**old, "days": 30})
