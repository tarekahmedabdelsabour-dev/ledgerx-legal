"""Pure input checks for deadlines. They raise ValueError with a message meant for the user."""
from datetime import date, datetime

from ledgerx_legal.engine.review import REVIEWED


def parse_start_date(value) -> date:
	if isinstance(value, datetime):
		return value.date()
	if isinstance(value, date):
		return value
	if not value or not str(value).strip():
		raise ValueError("Start date is required")
	try:
		return date.fromisoformat(str(value).strip()[:10])
	except ValueError:
		raise ValueError(f"Start date is not a valid date: {value}") from None


def ensure_not_past_due(due: date, today: date):
	"""A start date in the past is normal (a judgment issued last week); a deadline that has already passed is not."""
	if due < today:
		raise ValueError(f"The computed deadline ({due.isoformat()}) has already passed: check the start date")


def can_confirm(rule_review_status: str) -> bool:
	return rule_review_status == REVIEWED
