import frappe
from frappe import _
from frappe.model.document import Document

from ledgerx_legal.engine.review import NOT_REVIEWED, SUBSTANTIVE, needs_rereview


class LegalDeadlineRule(Document):
	def validate(self):
		if self.days is None or int(self.days) <= 0:
			frappe.throw(_("The period must be at least 1"))
		if self.is_new():
			# a new rule is never born reviewed, whatever a forged client copy says
			self.review_status, self.reviewed_by, self.reviewed_on = NOT_REVIEWED, None, None
			return
		old = frappe.db.get_value("Legal Deadline Rule", self.name, list(SUBSTANTIVE) + ["review_status"], as_dict=True)
		if old and needs_rereview(old, self.as_dict()):
			self.review_status, self.reviewed_by, self.reviewed_on = NOT_REVIEWED, None, None
			frappe.msgprint(_("The rule changed, so it must be reviewed again."), indicator="orange")
		elif old:
			# review fields can only change through mark_rule_reviewed
			self.review_status, self.reviewed_by, self.reviewed_on = (
				old.review_status, frappe.db.get_value(self.doctype, self.name, "reviewed_by"),
				frappe.db.get_value(self.doctype, self.name, "reviewed_on"))
