"""Frappe-side WhatsApp sending (Cloud API) and message text."""
import frappe
import requests
from frappe import _

from ledgerx_legal.utils.whatsapp import build_template_payload


def hearing_text(hearing):
	return _("Reminder: hearing in case {0} on {1}").format(hearing.court_case, hearing.hearing_date)


def deadline_text(deadline):
	return _("Reminder: legal deadline in case {0} due on {1}").format(deadline.court_case, deadline.due_date)


def client_phone(matter):
	client = frappe.db.get_value("Legal Matter", matter, "client")
	return frappe.db.get_value("Legal Party", client, ["phone", "whatsapp_opt_in", "party_name"], as_dict=True)


def send_cloud(settings, phone, text):
	"""Send one template message through the WhatsApp Cloud API. Raises a clear error on any failure."""
	token = settings.get_password("whatsapp_access_token", raise_exception=False)
	if not (token and settings.whatsapp_phone_number_id and settings.whatsapp_template_name):
		frappe.throw(_("Fill in the WhatsApp phone number ID, access token and template name in Legal Settings"))
	try:
		payload = build_template_payload(phone, settings.whatsapp_template_name, settings.whatsapp_template_language or "ar",
		                                 [text], settings.default_country_code or "20")
	except ValueError as e:
		frappe.throw(_(str(e)))
	url = f"https://graph.facebook.com/{settings.graph_api_version or 'v21.0'}/{settings.whatsapp_phone_number_id}/messages"
	try:
		r = requests.post(url, json=payload, headers={"Authorization": f"Bearer {token}"}, timeout=15)
	except requests.RequestException:
		frappe.log_error(title="ledgerx_legal whatsapp request failed")
		frappe.throw(_("Could not reach WhatsApp. Try again later."))
	if not r.ok:
		frappe.log_error(title="ledgerx_legal whatsapp rejected", message=r.text[:2000])
		frappe.throw(_("WhatsApp rejected the message. Check the template, the number and the access token."))
