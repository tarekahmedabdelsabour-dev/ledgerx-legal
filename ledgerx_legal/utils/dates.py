from datetime import date


def hijri_label(d):
	"""Hijri date shown beside a Gregorian one, e.g. '1447-09-12 هـ'. Blank when there is no date or it is outside the
	converter's range (never an error, so a form always opens)."""
	if not d:
		return ""
	if not isinstance(d, date):
		try:
			d = date.fromisoformat(str(d)[:10])
		except ValueError:
			return ""
	try:
		from hijridate import Gregorian

		h = Gregorian(d.year, d.month, d.day).to_hijri()
	except (ValueError, OverflowError):
		return ""
	return f"{h.year}-{h.month:02d}-{h.day:02d} هـ"
