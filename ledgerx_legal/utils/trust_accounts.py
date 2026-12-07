"""Frappe-side helpers for client trust money: the per-client liability account, the balance and the journal entry."""
import frappe
from frappe import _

from ledgerx_legal.engine.trust import DEPOSIT, FEE_TRANSFER, WITHDRAWAL, balance_of

GROUP = "Client Trust Funds"


def _group_account(company):
	"""The parent group is created on first use for a company, never at install."""
	name = frappe.db.get_value("Account", {"company": company, "account_name": ["in", [GROUP, _(GROUP)]], "is_group": 1})
	if name:
		return name
	root = frappe.db.get_value("Account", {"company": company, "account_name": "Current Liabilities", "is_group": 1})
	if not root:
		frappe.throw(_("The company has no 'Current Liabilities' account group"))
	return frappe.get_doc({"doctype": "Account", "account_name": _(GROUP), "company": company, "parent_account": root,
	                       "is_group": 1, "root_type": "Liability"}).insert(ignore_permissions=True).name


def ensure_ledger_account(trust_account):
	"""One liability account per client. Idempotent."""
	if trust_account.account:
		return trust_account.account
	client_name = frappe.db.get_value("Legal Party", trust_account.client, "party_name") or trust_account.client
	acc = frappe.get_doc({
		"doctype": "Account", "account_name": _("Trust - {0}").format(client_name), "company": trust_account.company,
		"parent_account": _group_account(trust_account.company), "is_group": 0, "root_type": "Liability",
	}).insert(ignore_permissions=True)
	trust_account.db_set("account", acc.name, update_modified=False)
	return acc.name


def trust_balance(trust_account):
	# a locking read ("for update") sees the latest committed rows, not the snapshot taken before we waited for the lock;
	# a transaction whose Journal Entry was cancelled in the books no longer counts
	rows = frappe.db.sql(
		"""select t.kind, t.amount from `tabLegal Trust Transaction` t
		   join `tabJournal Entry` je on je.name = t.journal_entry
		   where t.trust_account = %s and t.status = 'Posted' and je.docstatus = 1 for update""",
		(trust_account,),
	)
	return balance_of([(k, float(a)) for k, a in rows])


def cash_side(ta):
	if ta.bank_account:
		return ta.bank_account
	acc = frappe.db.get_value("Company", ta.company, ["default_bank_account", "default_cash_account"], as_dict=True)
	acc = (acc.default_bank_account or acc.default_cash_account) if acc else None
	if not acc:
		frappe.throw(_("Set a default bank or cash account on the company, or choose a bank account on the trust account"))
	return acc


def invoice_outstanding(txn, ta):
	inv = frappe.db.get_value("Sales Invoice", txn.invoice, ["docstatus", "customer", "outstanding_amount", "debit_to", "currency", "company"],
	                          as_dict=True, for_update=True)
	customer = frappe.db.get_value("Legal Party", ta.client, "customer")
	if not inv or inv.docstatus != 1 or inv.customer != customer or inv.company != ta.company:
		frappe.throw(_("The invoice must be submitted and belong to this client"))
	if inv.currency != frappe.get_cached_value("Company", ta.company, "default_currency"):
		frappe.throw(_("The invoice currency must be the company currency"))
	txn.flags.debit_to = inv.debit_to
	return float(inv.outstanding_amount)


def make_journal_entry(txn, ta):
	liability, amount = ensure_ledger_account(ta), float(txn.amount)
	cash = cash_side(ta)
	lines = []
	if txn.kind == DEPOSIT:
		lines = [{"account": cash, "debit_in_account_currency": amount}, {"account": liability, "credit_in_account_currency": amount}]
		remark = _("Trust deposit")
	elif txn.kind == WITHDRAWAL:
		lines = [{"account": liability, "debit_in_account_currency": amount}, {"account": cash, "credit_in_account_currency": amount}]
		remark = _("Trust withdrawal")
	else:
		receivable = txn.flags.get("debit_to") or frappe.db.get_value("Sales Invoice", txn.invoice, "debit_to")
		if not receivable:
			frappe.throw(_("The company has no default receivable account"))
		customer = frappe.db.get_value("Legal Party", ta.client, "customer")
		lines = [
			{"account": liability, "debit_in_account_currency": amount},
			{"account": receivable, "credit_in_account_currency": amount, "party_type": "Customer", "party": customer,
			 "reference_type": "Sales Invoice", "reference_name": txn.invoice},
		]
		remark = _("Trust transfer to fees")
	je = frappe.get_doc({"doctype": "Journal Entry", "voucher_type": "Journal Entry", "company": ta.company,
	                     "posting_date": txn.posting_date, "user_remark": f"{remark}: {txn.reason}", "accounts": lines})
	je.insert(ignore_permissions=True)
	je.submit()
	return je.name


def block_cancel_of_trust_entry(doc, method=None):
	"""A trust Journal Entry is corrected with an opposite trust transaction, not cancelled behind the module's back."""
	if frappe.db.exists("Legal Trust Transaction", {"journal_entry": doc.name, "status": "Posted"}):
		frappe.throw(_("This entry belongs to a posted trust transaction. Correct it with an opposite trust transaction."))
