import frappe
from frappe import _
from frappe.model.document import Document

from ledgerx_legal.utils.case_file import next_serial


class LegalCaseDocument(Document):
	def before_insert(self):
		# Number inside the case file, handed out under a row lock so two uploads never share a number
		# and a deleted document's number is never reused.
		last = frappe.db.get_value("Legal Case File", self.case_file, "last_doc_no", for_update=True)
		self.doc_no = next_serial(last)
		frappe.db.set_value("Legal Case File", self.case_file, "last_doc_no", self.doc_no, update_modified=False)

	def validate(self):
		if frappe.db.get_value("Legal Case File", self.case_file, "status") == "Archived" and self.is_new():
			frappe.throw(_("The case file is archived. Reopen it before adding documents."))
