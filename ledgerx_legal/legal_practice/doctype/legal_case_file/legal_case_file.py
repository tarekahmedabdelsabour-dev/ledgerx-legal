import frappe
from frappe import _
from frappe.model.document import Document
from frappe.model.naming import make_autoname

from ledgerx_legal.utils.case_file import series_prefix


class LegalCaseFile(Document):
	def autoname(self):
		# One counter per case type and year, so Civil and Criminal files are numbered separately.
		self.name = make_autoname(series_prefix(self.case_type) + ".#####", self.doctype)

	def validate(self):
		if self.is_new():
			if frappe.db.get_value("Legal Matter", self.matter or frappe.db.get_value("Court Case", self.court_case, "matter"), "status") == "Closed":
				frappe.throw(_("The matter is closed. Reopen it before adding a case file."))
