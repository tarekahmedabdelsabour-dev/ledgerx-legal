import frappe
from frappe import _
from frappe.model.document import Document

from ledgerx_legal.engine.deadlines import compute_deadline
from ledgerx_legal.engine.inputs import ensure_not_past_due, parse_start_date

PROTECTED = ("due_date", "explanation", "status", "confirmed_by", "confirmed_on")


class LegalDeadline(Document):
	def validate(self):
		if self.is_new():
			self.status, self.confirmed_by, self.confirmed_on = "Proposed", None, None
			self.calculate()
			return
		stored = frappe.db.get_value(self.doctype, self.name, list(PROTECTED) + ["rule", "start_date", "court_case"], as_dict=True)
		if self.flags.get("from_api"):
			return
		if stored.court_case != self.court_case:
			frappe.throw(_("A deadline cannot be moved to another case"))
		# status and the computed date change only through the API methods, whatever a client sends
		if stored.rule != self.rule or str(stored.start_date) != str(self.start_date):
			if stored.status != "Proposed":
				frappe.throw(_("Only a proposed deadline can be recalculated"))
			self.calculate()
		else:
			for f in PROTECTED:
				self.set(f, stored.get(f))

	def calculate(self):
		from ledgerx_legal.api import rule_and_calendar

		try:
			start = parse_start_date(self.start_date)
			rule, cal = rule_and_calendar(self.rule)
			result = compute_deadline(start, rule, cal)
			ensure_not_past_due(result.due, frappe.utils.getdate(frappe.utils.today()))
		except ValueError as e:
			frappe.throw(_(str(e)))
		self.due_date = result.due
		self.explanation = "\n".join(result.steps)
