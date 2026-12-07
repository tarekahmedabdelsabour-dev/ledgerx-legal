import frappe
from frappe import _
from frappe.model.document import Document


class LegalJurisdiction(Document):
	def validate(self):
		for r in self.recess:
			if r.from_date and r.to_date and r.to_date < r.from_date:
				frappe.throw(_("Recess row {0}: the end is before the start").format(r.idx))
		if self.is_default:
			others = frappe.get_all("Legal Jurisdiction", filters={"is_default": 1, "name": ["!=", self.name]})
			for o in others:
				frappe.db.set_value("Legal Jurisdiction", o.name, "is_default", 0)
