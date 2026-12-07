"""Review gate helpers (pure Python)."""

# Changing any of these on a reviewed rule changes what the rule means, so the review no longer applies.
SUBSTANTIVE = ("days", "unit", "calendar", "exclude_start", "roll_forward", "recess_policy", "jurisdiction")

NOT_REVIEWED = "Not reviewed"
REVIEWED = "Reviewed"


def needs_rereview(old: dict, new: dict) -> bool:
	"""True when a rule that was reviewed has been changed in a way that affects the computed date."""
	if old.get("review_status") != REVIEWED:
		return False
	return any(str(old.get(k) if old.get(k) is not None else "") != str(new.get(k) if new.get(k) is not None else "")
	           for k in SUBSTANTIVE)
