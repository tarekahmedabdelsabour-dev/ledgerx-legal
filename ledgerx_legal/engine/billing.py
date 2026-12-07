"""Pure pricing helpers."""


def price_hours(rows):
	"""rows: [(hours, rate)]. Returns the sum of hours x rate rounded to 2 places. Empty or non-positive rows raise."""
	if not rows:
		raise ValueError("There are no billable hours to invoice")
	total = 0.0
	for hours, rate in rows:
		if hours <= 0 or rate < 0:
			raise ValueError("Hours must be above zero and the rate cannot be negative")
		total += hours * rate
	return round(total, 2)
