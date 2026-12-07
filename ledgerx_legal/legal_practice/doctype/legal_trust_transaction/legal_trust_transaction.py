import frappe
from frappe import _
from frappe.model.document import Document

from ledgerx_legal.engine.trust import FEE_TRANSFER, check_deposit


class LegalTrustTransaction(Document):
	def validate(self):
		if self.flags.get("from_api"):
			pass  # post_trust_transaction sets status and journal entry itself
		elif not self.is_new():
			stored = frappe.db.get_value(self.doctype, self.name, ["status", "journal_entry"], as_dict=True)
			if stored.status == "Posted":
				frappe.throw(_("A posted transaction cannot be changed or deleted"))
			self.status, self.journal_entry = stored.status, stored.journal_entry
		else:
			self.status, self.journal_entry = "Draft", None
		try:
			check_deposit(self.amount)  # amount must be above zero for every kind
		except ValueError as e:
			frappe.throw(_(str(e)))
		if self.kind == FEE_TRANSFER and not self.invoice:
			frappe.throw(_("The invoice must be submitted and belong to this client"))

	def on_trash(self):
		if self.status == "Posted":
			frappe.throw(_("A posted transaction cannot be changed or deleted"))
