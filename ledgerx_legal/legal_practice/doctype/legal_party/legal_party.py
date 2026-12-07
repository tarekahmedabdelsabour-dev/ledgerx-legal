import frappe
from frappe import _
from frappe.model.document import Document


class LegalParty(Document):
	def after_insert(self):
		self.ensure_customer()

	def on_update(self):
		if self.party_type == "Client":
			self.ensure_customer()

	def ensure_customer(self):
		"""Clients get an ERPNext Customer so invoices, payments and trust accounts work."""
		if self.party_type != "Client" or self.customer:
			return
		group = frappe.db.get_single_value("Selling Settings", "customer_group") or "All Customer Groups"
		territory = frappe.db.get_single_value("Selling Settings", "territory") or "All Territories"
		cust = frappe.get_doc({
			"doctype": "Customer", "customer_name": self.party_name,
			"customer_type": "Company" if self.is_company else "Individual",
			"customer_group": group, "territory": territory,
		}).insert(ignore_permissions=True)
		self.db_set("customer", cust.name, update_modified=False)
