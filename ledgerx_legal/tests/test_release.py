import ast
import csv
import glob
import json
import os
import re
from datetime import date

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _src(*p):
	with open(os.path.join(PKG, *p), encoding="utf-8") as fh:
		return fh.read()


def _arabic():
	with open(os.path.join(PKG, "translations", "ar.csv"), encoding="utf-8", newline="") as fh:
		return {r[0] for r in csv.reader(fh) if len(r) >= 2 and r[1].strip()}


def test_hijri_label_matches_converter():
	from hijridate import Gregorian

	from ledgerx_legal.utils.dates import hijri_label

	h = Gregorian(2026, 3, 1).to_hijri()
	assert hijri_label(date(2026, 3, 1)) == f"{h.year}-{h.month:02d}-{h.day:02d} هـ"
	assert hijri_label(None) == ""
	assert hijri_label(date(1800, 1, 1)) == ""  # outside the converter's range: blank, never an error


def test_every_label_has_arabic():
	ar = _arabic()
	missing = set()
	for path in glob.glob(os.path.join(PKG, "legal_practice", "doctype", "*", "*.json")):
		doc = json.load(open(path, encoding="utf-8"))
		strings = {doc["name"]}
		for f in doc["fields"]:
			if f.get("label"):
				strings.add(f["label"])
			if f.get("description"):
				strings.add(f["description"])
			if f["fieldtype"] == "Select":
				strings.update(o for o in (f.get("options") or "").split("\n") if o)
		missing |= {s for s in strings if s not in ar}
	assert not missing, sorted(missing)


def test_every_message_in_code_has_arabic():
	ar = _arabic()
	missing = set()
	for path in glob.glob(os.path.join(PKG, "**", "*.py"), recursive=True):
		if "/tests/" in path or "/seed/" in path:
			continue
		for node in ast.walk(ast.parse(open(path, encoding="utf-8").read())):
			if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "_" and node.args \
					and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
				if node.args[0].value not in ar:
					missing.add(node.args[0].value)
	for path in glob.glob(os.path.join(PKG, "**", "*.js"), recursive=True):
		missing |= {m for m in re.findall(r'__\("([^"]+)"\)', open(path, encoding="utf-8").read()) if m not in ar}
	assert not missing, sorted(missing)


def _fn(name):
	return next(n for n in ast.parse(_src("api.py")).body if isinstance(n, ast.FunctionDef) and n.name == name)


def test_log_access_is_post_and_checked():
	fn = _fn("log_access")
	assert "POST" in ast.unparse(fn.decorator_list[0])
	assert "has_permission" in ast.unparse(fn)


def test_export_requires_read_permission():
	body = ast.unparse(_fn("export_matter"))
	assert "check_permission" in body and "read" in body


def test_version_bumped():
	assert 'version__ = "0.4.2"' in _src("__init__.py")


def test_export_is_post_because_it_writes_the_access_log():
	assert "POST" in ast.unparse(_fn("export_matter").decorator_list[0])


def test_every_workspace_has_the_fields_frappe_16_needs_to_show_its_home_page():
	for path in glob.glob(os.path.join(PKG, "**", "workspace", "*", "*.json"), recursive=True):
		d = json.load(open(path, encoding="utf-8"))
		assert d.get("title") == d.get("label") == d.get("name"), path
		assert d.get("type") == "Workspace" and d.get("standard") == 1, path


def test_every_dashboard_block_has_its_card_or_chart_file_and_arabic_name():
	ar = _arabic()
	for path in glob.glob(os.path.join(PKG, "**", "workspace", "*", "*.json"), recursive=True):
		ws = json.load(open(path, encoding="utf-8"))
		module_dir = os.path.dirname(os.path.dirname(os.path.dirname(path)))
		blocks = json.loads(ws["content"])
		kinds = {"number_card": ("number_card", "number_card_name", "Number Card"), "chart": ("dashboard_chart", "chart_name", "Dashboard Chart")}
		for b in blocks:
			if b["type"] not in kinds:
				continue
			folder, key, doctype = kinds[b["type"]]
			name = b["data"][key]
			slug = "".join(c.lower() if c.isalnum() else "_" for c in name).strip("_")
			doc = json.load(open(os.path.join(module_dir, folder, slug, slug + ".json"), encoding="utf-8"))
			assert doc["doctype"] == doctype and doc["name"] == name and doc["is_standard"] == 1 and doc["is_public"] == 1, name
			assert name in ar, name
			if doctype == "Dashboard Chart" and doc["chart_type"] == "Group By":
				assert doc["number_of_groups"] > 0, name
		assert {r["number_card_name"] for r in ws["number_cards"]} == {b["data"]["number_card_name"] for b in blocks if b["type"] == "number_card"}
		assert {r["chart_name"] for r in ws["charts"]} == {b["data"]["chart_name"] for b in blocks if b["type"] == "chart"}
