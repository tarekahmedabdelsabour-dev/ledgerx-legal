"""Pure helpers for the case file (no frappe): serial codes per case type and checks on uploaded files."""

TYPE_CODES = {
	"Civil": "CIV", "Criminal": "CRM", "Commercial": "COM", "Family": "FAM", "Labor": "LAB",
	"Administrative": "ADM", "Real Estate": "REL", "Corporate": "CRP", "Arbitration": "ARB", "Other": "OTH",
}
MAX_BATCH = 500


def type_code(case_type):
	return TYPE_CODES.get(case_type or "", TYPE_CODES["Other"])


def series_prefix(case_type):
	"""Frappe naming-series prefix: one counter per type and year, e.g. CIV-2026-00001."""
	return f"{type_code(case_type)}-.YYYY.-"


def clean_urls(urls):
	out = []
	for u in urls or ():
		u = (u or "").strip()
		if u and u not in out:
			out.append(u)
	return out


def file_is_takeable(file_row, user):
	"""A file may be filed into a case only if the user uploaded it, it is private, and nothing else holds it."""
	return (
		file_row.get("owner") == user
		and not file_row.get("attached_to_doctype")
		and bool(file_row.get("is_private"))
	)


def next_serial(last):
	return int(last or 0) + 1
