import frappe
from frappe import _
from frappe.model.document import Document


class CourtCase(Document):
	def validate(self):
		if frappe.db.get_value("Legal Matter", self.matter, "status") == "Closed" and self.is_new():
			frappe.throw(_("The matter is closed. Reopen it before adding a case."))
