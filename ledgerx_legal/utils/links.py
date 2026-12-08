"""Pure helpers for linking the legal module to the rest of LedgerX (no frappe)."""
import re

# Client money and identity records keep their own permissions: they cannot be pinned to a matter from here.
BLOCKED_RELATED = {"User", "DocType", "Legal Trust Account", "Legal Trust Transaction", "Legal Access Log", "Legal Settings"}


def party_from_crm(row):
	"""Map a CRM Lead or CRM Deal row to the fields of a Legal Party; None when it names nobody.

	A lead that has a person's name is a person; a deal (or lead) with only a company name is a company."""
	def g(k):
		v = row.get(k)
		return v.strip() if isinstance(v, str) else ""

	lead_name = g("lead_name")
	company = g("organization") or g("organization_name")
	person = " ".join(x for x in (g("first_name"), g("last_name")) if x)
	if lead_name:
		name, is_company = lead_name, 0
	elif company:
		name, is_company = company, 1
	elif person:
		name, is_company = person, 0
	else:
		return None
	return {"party_name": name, "phone": g("mobile_no") or g("phone"), "email": g("email"), "is_company": is_company}


def raven_channel_name(matter):
	return re.sub(r"[^a-z0-9_]+", "-", str(matter).lower()).strip("-")


def related_doctype_allowed(doctype):
	return bool(doctype) and doctype not in BLOCKED_RELATED
