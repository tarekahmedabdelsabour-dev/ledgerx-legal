import frappe
from frappe import _


def need_status(doc, *statuses, message=None):
	"""Read the stored status under a row lock and require one of statuses (same contract as ledgerx.shared.need_status).

	A second click, a retry or a forged client copy cannot repeat a step that already happened.
	"""
	if not doc.is_new() and doc.name:
		stored = frappe.db.get_value(doc.doctype, doc.name, "status", for_update=True)
		if stored:
			doc.status = stored
	if doc.status not in statuses:
		frappe.throw((message or _("The document is {0}")).format(_(doc.status)))
