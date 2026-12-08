import ast
import json
import os

from ledgerx_legal.utils import case_file, scope

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _read(*p):
	with open(os.path.join(PKG, *p), encoding="utf-8") as fh:
		return fh.read()


def test_every_practice_area_has_a_distinct_serial_code():
	areas = ["Civil", "Criminal", "Commercial", "Family", "Labor", "Administrative", "Real Estate",
	         "Corporate", "Arbitration", "Other"]
	codes = [case_file.type_code(a) for a in areas]
	assert len(set(codes)) == len(areas) and all(c.isalpha() and c.isupper() for c in codes)


def test_unknown_or_empty_type_falls_back_to_other():
	assert case_file.type_code("") == case_file.type_code("Other") == case_file.type_code("nonsense")


def test_series_key_is_per_type_and_year():
	assert case_file.series_prefix("Civil") == "CIV-.YYYY.-"
	assert case_file.series_prefix("Criminal") != case_file.series_prefix("Civil")


def test_batch_limit_and_clean_urls():
	urls = case_file.clean_urls(["/private/files/a.jpg", " /private/files/a.jpg ", "", None, "/private/files/b.pdf"])
	assert urls == ["/private/files/a.jpg", "/private/files/b.pdf"]
	assert case_file.MAX_BATCH >= 200


def test_only_private_unattached_own_files_may_be_taken():
	ok = {"owner": "me", "attached_to_doctype": None, "is_private": 1}
	assert case_file.file_is_takeable(ok, "me")
	assert not case_file.file_is_takeable({**ok, "owner": "other"}, "me")
	assert not case_file.file_is_takeable({**ok, "attached_to_doctype": "Court Case"}, "me")
	assert not case_file.file_is_takeable({**ok, "is_private": 0}, "me")


def test_next_serial_never_reuses_a_number():
	assert case_file.next_serial(0) == 1
	assert case_file.next_serial(41) == 42


def test_case_file_and_documents_are_scoped_through_the_matter():
	for dt in ("Legal Case File", "Legal Case Document"):
		assert scope.condition_for(dt, "l@x.com", []).startswith(f"`tab{dt}`.`matter` in (")
		hooks = _read("hooks.py")
		assert hooks.count(f'"{dt}": "ledgerx_legal.utils.scope.') == 2, dt


def test_forged_case_file_cannot_move_a_document_out_of_scope():
	class D(dict):
		__getattr__ = dict.get
	db = {("Legal Case File", "CIV-1", "matter"): "M1"}
	doc = D(doctype="Legal Case Document", case_file="CIV-1", matter="MINE", name=None)
	assert scope.matters_of(doc, lambda dt, n, f: db.get((dt, n, f))) == {"M1", "MINE"}


def test_api_methods_are_post_and_checked():
	tree = ast.parse(_read("api.py"))
	for name in ("open_case_file", "add_case_documents"):
		fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name)
		assert "POST" in ast.unparse(fn.decorator_list[0])
		body = ast.unparse(fn)
		assert "has_permission" in body or "check_permission" in body
	body = ast.unparse(next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "add_case_documents"))
	assert "for_update" in body or "for update" in body  # serial numbers are handed out under a lock
	assert "file_is_takeable" in body


def test_doctypes_exist_with_expected_shape():
	cf = json.loads(_read("legal_practice", "doctype", "legal_case_file", "legal_case_file.json"))
	cd = json.loads(_read("legal_practice", "doctype", "legal_case_document", "legal_case_document.json"))
	f = {x["fieldname"]: x for x in cf["fields"]}
	assert f["court_case"]["unique"] == 1 and f["case_type"]["set_only_once"] == 1
	d = {x["fieldname"]: x for x in cd["fields"]}
	assert d["file"]["fieldtype"] == "Attach" and d["file"]["reqd"] == 1 and d["doc_no"]["read_only"] == 1
	assert cd["image_field"] == "file"
