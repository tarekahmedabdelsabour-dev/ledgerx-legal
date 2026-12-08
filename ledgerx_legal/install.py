import frappe

MODULE = "Legal Practice"
ROLES = ("Legal Admin", "Legal Lawyer", "Legal Staff", "Legal Accountant", "Legal Rules Reviewer")


def check_app_permission():
	if frappe.session.user == "Administrator":
		return True
	return bool(set(frappe.get_roles()) & (set(ROLES) | {"System Manager"}))


def ensure_modules():
	if not frappe.db.exists("Module Def", MODULE):
		frappe.get_doc({"doctype": "Module Def", "module_name": MODULE, "app_name": "ledgerx_legal"}).insert(
			ignore_permissions=True
		)


def ensure_roles():
	for role in ROLES:
		if not frappe.db.exists("Role", role):
			frappe.get_doc({"doctype": "Role", "role_name": role, "desk_access": 1}).insert(ignore_permissions=True)


CUSTOM_FIELDS = {
	"Timesheet Detail": [dict(fieldname="legal_matter", fieldtype="Link", options="Legal Matter", label="Legal Matter",
		insert_after="project", in_list_view=1)],
	"Sales Invoice": [dict(fieldname="legal_tax_reference", fieldtype="Data", label="Tax Authority Reference",
		insert_after="legal_matter", no_copy=1,
		description="Entered by hand (for example the electronic invoice number). LedgerX does not connect to the tax authority here."),
	dict(fieldname="legal_matter", fieldtype="Link", options="Legal Matter", label="Legal Matter",
		insert_after="customer_name", read_only=1, no_copy=1, in_standard_filter=1)],
}


def crm_fields():
	"""Legal Party remembers which CRM lead/deal it came from, only when Frappe CRM is installed."""
	if not (frappe.db.exists("DocType", "CRM Lead") and frappe.db.exists("DocType", "CRM Deal")):
		return {}
	return {"Legal Party": [
		dict(fieldname="crm_lead", fieldtype="Link", options="CRM Lead", label="CRM Lead", insert_after="customer", read_only=1, no_copy=1),
		dict(fieldname="crm_deal", fieldtype="Link", options="CRM Deal", label="CRM Deal", insert_after="crm_lead", read_only=1, no_copy=1),
	]}


def ensure_custom_fields():
	from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

	create_custom_fields({**CUSTOM_FIELDS, **crm_fields()}, update=True)


def seed_egypt():
	"""Idempotent: creates the Egypt jurisdiction and draft rules once; never overwrites or re-marks anything."""
	from ledgerx_legal.api import WEEKDAY_FIELDS
	from ledgerx_legal.seed import egypt

	if not frappe.db.exists("Legal Jurisdiction", egypt.JURISDICTION["jurisdiction_name"]):
		j = egypt.JURISDICTION
		doc = {"doctype": "Legal Jurisdiction", "jurisdiction_name": j["jurisdiction_name"], "country": j["country"],
		       "is_default": 0 if frappe.db.exists("Legal Jurisdiction", {"is_default": 1}) else j["is_default"]}
		for i, f in enumerate(WEEKDAY_FIELDS):
			doc[f] = 1 if i in j["weekend_days"] else 0
		frappe.get_doc(doc).insert(ignore_permissions=True)
	for r in egypt.RULES:
		if not frappe.db.exists("Legal Deadline Rule", r["rule_name"]):
			frappe.get_doc({"doctype": "Legal Deadline Rule", "jurisdiction": egypt.JURISDICTION["jurisdiction_name"],
			                **egypt.RULE_DEFAULTS, **r}).insert(ignore_permissions=True)


def _run(fn):
	"""One failing step must never abort install/migrate: log it and continue."""
	try:
		fn()
		frappe.db.commit()
	except Exception:
		frappe.db.rollback()
		frappe.log_error(title=f"ledgerx_legal install step failed: {fn.__name__}")


def after_install():
	_run(ensure_modules)
	_run(ensure_roles)
	_run(seed_egypt)
	_run(ensure_custom_fields)
	frappe.clear_cache()


def after_migrate():
	_run(ensure_modules)
	_run(ensure_roles)
	_run(seed_egypt)
	_run(ensure_custom_fields)
	frappe.clear_cache()


DEMO_CLIENT = "Demo Client - Al Nour Trading"


def load_demo():
	"""Idempotent demo data: one client, one matter with two cases, hearings, a fee agreement and a proposed deadline.
	Run: bench --site SITE execute ledgerx_legal.install.load_demo"""
	from frappe.utils import add_days, today

	seed_egypt()
	if frappe.db.exists("Legal Party", {"party_name": DEMO_CLIENT}):
		return "already loaded"
	client = frappe.get_doc({"doctype": "Legal Party", "party_name": DEMO_CLIENT, "party_type": "Client", "is_company": 1,
	                         "commercial_register": "DEMO-12345"}).insert(ignore_permissions=True)
	frappe.get_doc({"doctype": "Legal Party", "party_name": "Demo Opponent - Delta Co", "party_type": "Opponent",
	                "is_company": 1}).insert(ignore_permissions=True)
	matter = frappe.get_doc({"doctype": "Legal Matter", "title": "Demo: supply contract dispute", "client": client.name,
	                         "practice_area": "Commercial"}).insert(ignore_permissions=True)
	cases = []
	for level, court, number in (("First instance", "Cairo Economic Court", "1450"), ("Appeal", "Cairo Court of Appeal", "880")):
		cases.append(frappe.get_doc({"doctype": "Court Case", "matter": matter.name, "level": level, "court": court,
		                             "case_number": number, "case_year": int(today()[:4])}).insert(ignore_permissions=True))
	for offset in (14, 42):
		frappe.get_doc({"doctype": "Legal Hearing", "court_case": cases[0].name, "hearing_date": add_days(today(), offset)}).insert(ignore_permissions=True)
	frappe.get_doc({"doctype": "Legal Fee Agreement", "matter": matter.name, "fee_type": "Hourly", "rate": 500}).insert(ignore_permissions=True)
	frappe.get_doc({"doctype": "Legal Deadline", "court_case": cases[0].name, "rule": "EG - Appeal of a civil or commercial judgment",
	                "start_date": today()}).insert(ignore_permissions=True)
	frappe.db.commit()
	return "loaded"
