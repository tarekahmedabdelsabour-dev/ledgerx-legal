"""Guards that read the app's own files (no bench needed)."""
import ast
import os

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)


def _read(*parts):
	with open(os.path.join(PKG, *parts), encoding="utf-8") as fh:
		return fh.read()


def _hooks():
	tree = ast.parse(_read("hooks.py"))
	out = {}
	for node in tree.body:
		if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
			try:
				out[node.targets[0].id] = ast.literal_eval(node.value)
			except Exception:
				pass
	return out


def test_package_is_a_ledgerx_app():
	h = _hooks()
	assert {"erpnext", "hrms"} <= set(h["required_apps"])
	assert h["add_to_apps_screen"][0]["name"] == "ledgerx_legal"
	assert "Legal Practice" in _read("modules.txt").splitlines()


def test_only_reviewer_role_can_mark_reviewed():
	tree = ast.parse(_read("api.py"))
	fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "mark_rule_reviewed")
	deco = ast.unparse(fn.decorator_list[0])
	assert "whitelist" in deco and "POST" in deco
	body = ast.unparse(fn)
	assert "only_for" in body and "Legal Rules Reviewer" in body


def _fn(name):
	tree = ast.parse(_read("api.py"))
	return next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name)


def test_confirm_and_propose_are_post_and_checked():
	for name in ("propose_deadline", "confirm_deadline"):
		fn = _fn(name)
		assert "POST" in ast.unparse(fn.decorator_list[0])
		body = ast.unparse(fn)
		assert "check_permission" in body or "has_permission" in body


def test_confirm_locks_the_row():
	body = ast.unparse(_fn("confirm_deadline"))
	assert "need_status" in body and "can_confirm" in body
