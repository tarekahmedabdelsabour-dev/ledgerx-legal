import frappe
from frappe import _

WINDOW_DAYS = 7


def daily():
	remind_due_deadlines()
	remind_hearings_by_whatsapp()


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


def remind_hearings_by_whatsapp():
	"""Day-before WhatsApp reminder for each hearing. Needs Cloud API mode and the setting switched on; goes only to
	clients who agreed to receive WhatsApp messages; each hearing is messaged at most once."""
	from ledgerx_legal.utils import whatsapp_send as ws

	settings = frappe.get_single("Legal Settings")
	if settings.whatsapp_mode != "Cloud API" or not settings.auto_remind_hearings:
		return
	tomorrow = frappe.utils.add_days(frappe.utils.today(), 1)
	for h in frappe.get_all("Legal Hearing", filters={"hearing_date": tomorrow, "reminder_sent_on": ["is", "not set"]},
	                        fields=["name", "matter", "court_case", "hearing_date"]):
		try:
			client = ws.client_phone(h.matter)
			if not (client and client.phone and client.whatsapp_opt_in):
				continue
			ws.send_cloud(settings, client.phone, ws.hearing_text(frappe._dict(h)))
			frappe.db.set_value("Legal Hearing", h.name, "reminder_sent_on", frappe.utils.today())
			frappe.db.commit()
		except Exception:  # one bad number must not stop the other reminders
			frappe.log_error(title="ledgerx_legal hearing reminder failed")
