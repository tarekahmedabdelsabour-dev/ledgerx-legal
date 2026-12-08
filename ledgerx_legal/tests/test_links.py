import ast
import json
import os

from ledgerx_legal.utils import links

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _read(*p):
	with open(os.path.join(PKG, *p), encoding="utf-8") as fh:
		return fh.read()


def _fn(name):
	return next(n for n in ast.parse(_read("api.py")).body if isinstance(n, ast.FunctionDef) and n.name == name)


def test_party_from_crm_lead_and_deal():
	lead = {"lead_name": "Ahmed Ali", "mobile_no": "0100", "email": "a@x.com", "organization": ""}
	assert links.party_from_crm(lead) == {"party_name": "Ahmed Ali", "phone": "0100", "email": "a@x.com", "is_company": 0}
	deal = {"lead_name": "", "first_name": "Sara", "last_name": "Hassan", "organization_name": "Delta Co", "phone": "02", "email": None}
	p = links.party_from_crm(deal)
	assert p["party_name"] == "Delta Co" and p["is_company"] == 1 and p["phone"] == "02" and p["email"] == ""


def test_party_from_crm_without_any_name_is_refused():
	assert links.party_from_crm({}) is None


def test_raven_channel_name_is_valid_for_raven():
	assert links.raven_channel_name("MAT-2026-00001") == "mat-2026-00001"
	assert links.raven_channel_name("MAT 2026/1") == "mat-2026-1"


def test_related_record_doctype_rules():
	assert links.related_doctype_allowed("Property")
	assert not links.related_doctype_allowed("")
	assert not links.related_doctype_allowed("Legal Trust Account")  # client money stays behind its own permissions
	assert not links.related_doctype_allowed("User")


def test_new_apis_are_post_and_checked():
	for name in ("create_matter_from_crm", "open_matter_chat"):
		fn = _fn(name)
		assert "POST" in ast.unparse(fn.decorator_list[0])
		assert "has_permission" in ast.unparse(fn) or "check_permission" in ast.unparse(fn)


def test_related_records_child_table_and_matter_field():
	t = json.loads(_read("legal_practice", "doctype", "legal_related_record", "legal_related_record.json"))
	f = {x["fieldname"]: x for x in t["fields"]}
	assert t["istable"] == 1 and f["link_name"]["fieldtype"] == "Dynamic Link" and f["link_name"]["options"] == "link_doctype"
	m = json.loads(_read("legal_practice", "doctype", "legal_matter", "legal_matter.json"))
	assert any(x["fieldname"] == "related_records" and x["options"] == "Legal Related Record" for x in m["fields"])


def test_calendar_views_for_hearings_and_deadlines():
	assert "hearing_date" in _read("legal_practice", "doctype", "legal_hearing", "legal_hearing_calendar.js")
	assert "due_date" in _read("legal_practice", "doctype", "legal_deadline", "legal_deadline_calendar.js")


def test_crm_fields_are_only_created_when_crm_is_installed():
	src = _read("install.py")
	assert "crm_lead" in src and "CRM Lead" in src and "exists" in src
