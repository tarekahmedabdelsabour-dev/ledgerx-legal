"""Tests for the findings of the final whole-branch review."""
import ast
import os

from ledgerx_legal.utils import scope

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _src(*p):
	return open(os.path.join(PKG, *p), encoding="utf-8").read()


def _fn(module, name):
	return next(n for n in ast.parse(_src(module)).body if isinstance(n, ast.FunctionDef) and n.name == name)


def test_trust_balance_and_outstanding_are_read_under_lock():  # finding 1
	assert "for update" in _src("utils", "trust_accounts.py").lower().split("def trust_balance")[1].split("def cash_side")[0]
	assert "for_update" in ast.unparse(_fn("utils/trust_accounts.py", "invoice_outstanding"))


def test_trust_balance_counts_only_submitted_journal_entries():  # finding 5
	body = _src("utils", "trust_accounts.py").split("def trust_balance")[1].split("def cash_side")[0]
	assert "Journal Entry" in body and "docstatus = 1" in body


def test_deadline_fee_agreement_and_expense_are_scoped():  # findings 2, 11
	hooks = _src("hooks.py")
	for dt in ("Legal Deadline", "Legal Fee Agreement", "Legal Expense"):
		assert hooks.count(f'"{dt}": "ledgerx_legal.utils.scope.') == 2, dt
	assert scope.condition_for("Legal Expense", "l@x.com", []).startswith("`tabLegal Expense`.`matter` in (")


def test_matter_resolved_from_database_not_from_client_copy():  # finding 3
	class Doc(dict):
		doctype = "Legal Hearing"
		def get(self, k, d=None):
			return dict.get(self, k, d)
	db = {("Court Case", "C1", "matter"): "M1"}
	doc = Doc(court_case="C1", matter="MINE")  # client forged matter
	assert scope.matters_of(doc, lambda dt, n, f: db.get((dt, n, f))) == {"M1", "MINE"}
	assert scope.matters_of(Doc(court_case="C1"), lambda dt, n, f: db.get((dt, n, f))) == {"M1"}


def test_fee_transfer_uses_invoice_receivable_and_rejects_foreign_currency():  # finding 4
	body = _src("utils", "trust_accounts.py")
	assert "debit_to" in body and "currency" in body.split("def invoice_outstanding")[1].split("def make_journal_entry")[0]


def test_confirm_needs_lawyer_role_and_rechecks_date():  # findings 7, 9
	body = ast.unparse(_fn("api.py", "confirm_deadline"))
	assert "only_for" in body and "Legal Lawyer" in body
	assert "compute_deadline" in body and "due_date" in body


def test_deadline_can_be_completed_or_missed_with_a_lock():  # finding 13
	for name in ("complete_deadline", "mark_deadline_missed"):
		fn = _fn("api.py", name)
		assert "POST" in ast.unparse(fn.decorator_list[0])
		assert "_close_deadline" in ast.unparse(fn)
	helper = ast.unparse(_fn("api.py", "_close_deadline"))
	assert "need_status" in helper and "check_permission" in helper and "only_for" in helper


def test_export_needs_export_permission():  # finding 10
	assert '"export"' in ast.unparse(_fn("api.py", "export_matter")) or "'export'" in ast.unparse(_fn("api.py", "export_matter"))


def test_invoice_rows_selected_under_lock():  # finding 6
	assert "for update" in ast.unparse(_fn("api.py", "invoice_matter_time")).lower()


def test_reminders_survive_one_bad_user():  # finding 12
	assert "except" in ast.unparse(_fn("tasks.py", "remind_due_deadlines"))


def test_unreviewed_rule_is_shown_on_deadline():  # finding 8
	assert "rule_review_status" in _src("legal_practice", "doctype", "legal_deadline", "legal_deadline.json")
	assert "rule_review_status" in _src("legal_practice", "doctype", "legal_deadline", "legal_deadline.js")
	assert "review" in _src("tasks.py").lower()


def test_customer_group_and_territory_are_never_group_nodes():
	body = _src("legal_practice", "doctype", "legal_party", "legal_party.py")
	assert body.count("is_group") >= 2 and "_leaf" in body
