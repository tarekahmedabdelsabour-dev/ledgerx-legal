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
		seen = set()
		for r in self.team:
			if r.user in seen:
				frappe.throw(_("{0} is listed twice in the team").format(r.user))
			seen.add(r.user)
