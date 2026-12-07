import ast
import json
import os
from urllib.parse import parse_qs, urlparse

import pytest

from ledgerx_legal.utils.whatsapp import build_link, build_template_payload, normalize_phone

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.mark.parametrize("raw,expected", [
	("01012345678", "201012345678"),
	("+20 101 234 5678", "201012345678"),
	("0020 101-234-5678", "201012345678"),
	("201012345678", "201012345678"),
	("+966 5 1234 5678", "966512345678"),
])
def test_phone_is_normalized_to_international_digits(raw, expected):
	assert normalize_phone(raw, "20") == expected


@pytest.mark.parametrize("bad", [None, "", "abc", "12345", "0", "+"])
def test_bad_phone_numbers_rejected(bad):
	with pytest.raises(ValueError):
		normalize_phone(bad, "20")


def test_link_encodes_text_and_uses_normalized_number():
	url = build_link("01012345678", "جلسة غداً & مهمة", "20")
	u = urlparse(url)
	assert u.netloc == "wa.me" and u.path == "/201012345678"
	assert parse_qs(u.query)["text"] == ["جلسة غداً & مهمة"]


def test_template_payload_shape():
	p = build_template_payload("01012345678", "hearing_reminder", "ar", ["غداً"], "20")
	assert p["messaging_product"] == "whatsapp" and p["to"] == "201012345678" and p["type"] == "template"
	assert p["template"]["name"] == "hearing_reminder" and p["template"]["language"]["code"] == "ar"
	assert p["template"]["components"][0]["parameters"] == [{"type": "text", "text": "غداً"}]


def _src(*p):
	return open(os.path.join(PKG, *p), encoding="utf-8").read()


def _fn(name):
	return next(n for n in ast.parse(_src("api.py")).body if isinstance(n, ast.FunctionDef) and n.name == name)


def test_send_whatsapp_is_post_checked_and_needs_opt_in():
	fn = _fn("send_whatsapp")
	assert "POST" in ast.unparse(fn.decorator_list[0])
	body = ast.unparse(fn)
	assert "has_permission" in body and "whatsapp_opt_in" in body and "Legal Settings" in body


def test_access_token_is_a_password_field_and_modes_exist():
	doc = json.loads(_src("legal_practice", "doctype", "legal_settings", "legal_settings.json"))
	fields = {f["fieldname"]: f for f in doc["fields"]}
	assert fields["whatsapp_access_token"]["fieldtype"] == "Password"
	assert fields["whatsapp_mode"]["options"].split("\n") == ["Off", "Click-to-chat", "Cloud API"]
	assert fields["whatsapp_mode"]["default"] == "Click-to-chat"


def test_automatic_reminders_are_off_by_default_and_need_cloud_api():
	doc = json.loads(_src("legal_practice", "doctype", "legal_settings", "legal_settings.json"))
	f = {x["fieldname"]: x for x in doc["fields"]}
	assert not f["auto_remind_hearings"].get("default")
	body = ast.unparse(next(n for n in ast.parse(_src("tasks.py")).body if isinstance(n, ast.FunctionDef) and n.name == "remind_hearings_by_whatsapp"))
	assert "Cloud API" in body and "whatsapp_opt_in" in body and "reminder_sent_on" in body


def test_manual_najiz_and_tax_reference_fields_exist():
	case = json.loads(_src("legal_practice", "doctype", "court_case", "court_case.json"))
	assert {"najiz_reference", "najiz_link"} <= {f["fieldname"] for f in case["fields"]}
	assert "legal_tax_reference" in _src("install.py")
