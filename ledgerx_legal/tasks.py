import frappe
from frappe import _

WINDOW_DAYS = 7


def daily():
	remind_due_deadlines()


def remind_due_deadlines():
	"""A ToDo for every team member of a matter whose deadline falls within the next 7 days (once per deadline and user)."""
	today = frappe.utils.getdate(frappe.utils.today())
	limit = frappe.utils.add_days(today, WINDOW_DAYS)
	rows = frappe.get_all(
		"Legal Deadline", filters={"status": ["in", ["Proposed", "Confirmed"]], "due_date": ["between", [today, limit]]},
		fields=["name", "matter", "due_date", "court_case", "status", "rule_review_status as review"],
	)
	for r in rows:
		if not r.matter:
			continue
		users = frappe.get_all("Legal Matter Team", filters={"parent": r.matter, "parenttype": "Legal Matter"}, pluck="user")
		for user in users:
			if frappe.db.exists("ToDo", {"reference_type": "Legal Deadline", "reference_name": r.name, "allocated_to": user, "status": "Open"}):
				continue
			caveat = "" if r.status == "Confirmed" and r.review == "Reviewed" else _("PROPOSED, rule not reviewed: do not rely on this date") + " - "
			try:
				frappe.get_doc({
					"doctype": "ToDo", "allocated_to": user, "reference_type": "Legal Deadline", "reference_name": r.name,
					"date": r.due_date, "description": caveat + _("Deadline due on {0}: {1}").format(r.due_date, r.court_case),
				}).insert(ignore_permissions=True)
			except Exception:  # one bad user must not stop everyone else's reminders
				frappe.log_error(title="ledgerx_legal reminder failed")
