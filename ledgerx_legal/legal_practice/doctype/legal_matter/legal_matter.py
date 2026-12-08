import frappe
from frappe import _
from frappe.model.document import Document


class LegalMatter(Document):
	def validate(self):
		ptype = frappe.db.get_value("Legal Party", self.client, "party_type")
		if ptype != "Client":
			frappe.throw(_("{0} is not a Client. Change the party type first or choose another client.").format(self.client))
		if self.is_new() and not any(r.user == frappe.session.user for r in self.team):
			# the creator keeps access and leads the matter
			self.append("team", {"user": frappe.session.user, "team_role": "Lead" if not self.team else "Member"})
		from ledgerx_legal.utils.links import related_doctype_allowed

		for r in self.related_records:
			if not related_doctype_allowed(r.link_doctype):
				frappe.throw(_("{0} records cannot be linked to a matter").format(_(r.link_doctype)))
			if not frappe.db.exists(r.link_doctype, r.link_name):
				frappe.throw(_("{0} {1} does not exist").format(_(r.link_doctype), r.link_name))
			frappe.has_permission(r.link_doctype, "read", r.link_name, throw=True)
		seen = set()
		for r in self.team:
			r.employee = frappe.db.get_value("Employee", {"user_id": r.user, "status": "Active"}, "name")
			if r.user in seen:
				frappe.throw(_("{0} is listed twice in the team").format(r.user))
			seen.add(r.user)
