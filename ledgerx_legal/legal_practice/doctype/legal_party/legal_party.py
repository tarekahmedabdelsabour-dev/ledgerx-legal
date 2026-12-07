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
		group = _leaf("Customer Group", frappe.db.get_single_value("Selling Settings", "customer_group"))
		territory = _leaf("Territory", frappe.db.get_single_value("Selling Settings", "territory"))
		cust = frappe.get_doc({
			"doctype": "Customer", "customer_name": self.party_name,
			"customer_type": "Company" if self.is_company else "Individual",
			"customer_group": group, "territory": territory,
		}).insert(ignore_permissions=True)
		self.db_set("customer", cust.name, update_modified=False)


def _leaf(doctype, preferred):
	"""ERPNext refuses a group node (like 'All Customer Groups') on a Customer: use the preferred one if it is a leaf,
	otherwise the first leaf."""
	if preferred and not frappe.db.get_value(doctype, preferred, "is_group"):
		return preferred
	leaf = frappe.db.get_value(doctype, {"is_group": 0}, "name", order_by="creation asc")
	if not leaf:
		frappe.throw(_("Create a {0} that is not a group first").format(_(doctype)))
	return leaf
