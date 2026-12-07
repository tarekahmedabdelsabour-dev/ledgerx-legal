import frappe
from frappe import _
from frappe.model.document import Document

from ledgerx_legal.utils.trust_accounts import ensure_ledger_account, trust_balance


class LegalTrustAccount(Document):
	def validate(self):
		if self.is_new() and frappe.db.exists("Legal Trust Account", {"client": self.client, "company": self.company}):
			frappe.throw(_("This client already has a trust account for this company"))
		if not self.is_new():
			stored = frappe.db.get_value(self.doctype, self.name, ["account", "balance"], as_dict=True)
			self.account, self.balance = stored.account, stored.balance  # only the ledger code changes these
		else:
			self.account, self.balance = None, 0

	def after_insert(self):
		ensure_ledger_account(self)

	def refresh_balance(self):
		self.db_set("balance", trust_balance(self.name), update_modified=False)
