"""Whitelisted methods and helpers for the rules engine."""
import json

import frappe
from frappe import _

from ledgerx_legal.engine.deadlines import Calendar, Rule
from ledgerx_legal.engine.billing import price_hours
from ledgerx_legal.engine.deadlines import compute_deadline
from ledgerx_legal.engine.inputs import can_confirm
from ledgerx_legal.engine.review import REVIEWED
from ledgerx_legal.engine.trust import DEPOSIT, FEE_TRANSFER, WITHDRAWAL, check_deposit, check_fee_transfer, check_withdrawal
from ledgerx_legal.utils.locking import need_status

WEEKDAY_FIELDS = ("weekend_mon", "weekend_tue", "weekend_wed", "weekend_thu", "weekend_fri", "weekend_sat", "weekend_sun")


def rule_and_calendar(rule_name):
	"""Load a Legal Deadline Rule and its jurisdiction's calendar as engine objects."""
	rule = frappe.get_doc("Legal Deadline Rule", rule_name)
	jur = frappe.get_doc("Legal Jurisdiction", rule.jurisdiction)
	weekend = {i for i, f in enumerate(WEEKDAY_FIELDS) if jur.get(f)}
	holidays = {frappe.utils.getdate(h.holiday_date) for h in jur.holidays if h.holiday_date}
	recess = [(frappe.utils.getdate(r.from_date), frappe.utils.getdate(r.to_date)) for r in jur.recess
	          if r.from_date and r.to_date]
	return (
		Rule(days=int(rule.days), unit=rule.unit, calendar=rule.calendar, exclude_start=bool(rule.exclude_start),
		     roll_forward=bool(rule.roll_forward), recess_policy=rule.recess_policy),
		Calendar(weekend_days=weekend, holidays=holidays, recess=recess),
	)


@frappe.whitelist(methods=["POST"])
def mark_rule_reviewed(rule):
	"""A lawyer confirms the rule. Only the Legal Rules Reviewer role can do this."""
	frappe.only_for("Legal Rules Reviewer")
	if not frappe.db.exists("Legal Deadline Rule", rule):
		frappe.throw(_("Rule {0} does not exist").format(rule))
	# lock the row so two clicks cannot both write
	current = frappe.db.get_value("Legal Deadline Rule", rule, "review_status", for_update=True)
	if current == REVIEWED:
		frappe.throw(_("This rule is already reviewed"))
	frappe.db.set_value("Legal Deadline Rule", rule, {
		"review_status": REVIEWED, "reviewed_by": frappe.session.user, "reviewed_on": frappe.utils.today(),
	})


@frappe.whitelist(methods=["POST"])
def propose_deadline(court_case, rule, start_date):
	"""Compute a deadline from a rule. It is only a proposal until a lawyer confirms it."""
	if not frappe.has_permission("Legal Deadline", "create"):
		frappe.throw(_("You are not allowed to create deadlines"), frappe.PermissionError)
	frappe.has_permission("Court Case", "read", court_case, throw=True)
	doc = frappe.get_doc({"doctype": "Legal Deadline", "court_case": court_case, "rule": rule, "start_date": start_date})
	doc.insert()  # validate computes the date; an invalid or already-passed deadline is rejected there
	return doc.name


@frappe.whitelist(methods=["POST"])
def confirm_deadline(name):
	"""Confirm a proposed deadline. Refused while its rule is not reviewed, or if the rule or calendar changed since."""
	frappe.only_for(("Legal Lawyer", "Legal Admin"))
	doc = frappe.get_doc("Legal Deadline", name)
	doc.check_permission("write")
	need_status(doc, "Proposed", message=_("The deadline is {0}"))
	review = frappe.db.get_value("Legal Deadline Rule", doc.rule, "review_status", for_update=True)
	if not can_confirm(review):
		frappe.throw(_("The rule {0} has not been reviewed by a lawyer, so this deadline cannot be confirmed yet.").format(doc.rule))
	# the rule, holidays or weekend may have changed since the proposal: certify only a date that still comes out the same
	rule, cal = rule_and_calendar(doc.rule)
	try:
		fresh = compute_deadline(frappe.utils.getdate(doc.start_date), rule, cal)
	except ValueError as e:
		frappe.throw(_(str(e)))
	if fresh.due != frappe.utils.getdate(doc.due_date):
		frappe.throw(_("The rule or calendar changed since this deadline was proposed (it now comes to {0}). Recalculate it first.").format(fresh.due))
	doc.flags.from_api = True
	doc.status, doc.confirmed_by, doc.confirmed_on = "Confirmed", frappe.session.user, frappe.utils.today()
	doc.save()
	return doc.name


def _close_deadline(name, new_status):
	frappe.only_for(("Legal Lawyer", "Legal Admin", "Legal Staff"))
	doc = frappe.get_doc("Legal Deadline", name)
	doc.check_permission("write")
	need_status(doc, "Confirmed", message=_("The deadline is {0}"))
	doc.flags.from_api = True
	doc.status = new_status
	doc.save()
	return doc.name


@frappe.whitelist(methods=["POST"])
def complete_deadline(name):
	"""The action required by a confirmed deadline was done: stops the reminders."""
	return _close_deadline(name, "Done")


@frappe.whitelist(methods=["POST"])
def mark_deadline_missed(name):
	"""A confirmed deadline passed without the action being done."""
	return _close_deadline(name, "Missed")


def _ensure_service_item(name, label):
	if not frappe.db.exists("Item", name):
		frappe.get_doc({"doctype": "Item", "item_code": name, "item_name": label, "item_group": "Services",
		                "stock_uom": "Nos", "is_stock_item": 0}).insert(ignore_permissions=True)
	return name


@frappe.whitelist(methods=["POST"])
def invoice_matter_time(matter):
	"""Build a draft Sales Invoice from the matter's unbilled billable time (at the hourly fee agreement rate) and
	its billable uninvoiced expenses. Rows already on an open invoice are skipped, so a second click cannot bill twice."""
	frappe.only_for(("Legal Admin", "Legal Accountant", "Legal Lawyer"))
	m = frappe.get_doc("Legal Matter", matter)
	m.check_permission("read")
	need_status(m, "Open", "On hold", message=_("The matter is {0}"))  # also takes the row lock

	agreement = frappe.db.get_value("Legal Fee Agreement", {"matter": matter, "fee_type": "Hourly", "status": "Active"},
	                                ["rate", "currency"], as_dict=True, order_by="creation desc")
	rows = frappe.db.sql(
		"""select td.name, td.parent, td.from_time, td.to_time, td.activity_type, td.description,
		          if(ifnull(td.billing_hours, 0) > 0, td.billing_hours, td.hours) as hours, ts.company
		   from `tabTimesheet Detail` td join `tabTimesheet` ts on ts.name = td.parent
		   where td.legal_matter = %s and td.is_billable = 1 and ifnull(td.sales_invoice, '') = '' and ts.docstatus = 1
		     and not exists (select 1 from `tabSales Invoice Timesheet` sit join `tabSales Invoice` si on si.name = sit.parent
		                     where sit.timesheet_detail = td.name and si.docstatus < 2)
		   order by td.from_time for update""",
		(matter,), as_dict=True,
	)
	expenses = frappe.db.sql(
		"select name, amount from `tabLegal Expense` where matter = %s and billable = 1 and invoiced = 0 for update",
		(matter,), as_dict=True,
	)
	if not rows and not expenses:
		frappe.throw(_("Nothing to invoice for matter {0}").format(matter))
	if rows and not (agreement and agreement.rate):
		frappe.throw(_("Matter {0} has no active hourly fee agreement").format(matter))

	customer = frappe.db.get_value("Legal Party", m.client, "customer")
	company = (rows[0].company if rows else None) or frappe.defaults.get_user_default("Company")
	inv = frappe.new_doc("Sales Invoice")
	inv.update({"customer": customer, "company": company, "legal_matter": matter,
	            "currency": (agreement.currency if agreement and agreement.currency else None) or inv.get("currency")})
	if rows:
		total = price_hours([(float(r.hours), float(agreement.rate)) for r in rows])  # validates every row
		hours = round(sum(float(r.hours) for r in rows), 4)
		inv.append("items", {"item_code": _ensure_service_item("LEGAL-SERVICES", _("Legal Services")),
		                     "qty": hours, "rate": float(agreement.rate)})
		for r in rows:
			inv.append("timesheets", {
				"time_sheet": r.parent, "timesheet_detail": r.name, "from_time": r.from_time, "to_time": r.to_time,
				"billing_hours": r.hours, "billing_amount": round(float(r.hours) * float(agreement.rate), 2),
				"activity_type": r.activity_type, "description": r.description,
			})
	if expenses:
		inv.append("items", {"item_code": _ensure_service_item("LEGAL-EXPENSES", _("Legal Expenses (billable)")),
		                     "qty": 1, "rate": round(sum(float(e.amount) for e in expenses), 2)})
	inv.insert(ignore_permissions=True)  # the permission and matter-scope checks above are the gate
	for e in expenses:
		frappe.db.set_value("Legal Expense", e.name, {"invoiced": 1, "sales_invoice": inv.name})
	return inv.name


@frappe.whitelist(methods=["POST"])
def post_trust_transaction(name):
	"""Post a Draft trust transaction: re-check the balance under a lock, create the Journal Entry, mark it Posted."""
	from ledgerx_legal.utils import trust_accounts as ta_utils

	frappe.only_for(("Legal Admin", "Legal Accountant"))
	txn = frappe.get_doc("Legal Trust Transaction", name)
	txn.check_permission("write")
	need_status(txn, "Draft", message=_("The transaction is {0}"))  # locks this transaction row; a second click stops here
	# lock the client's trust account so two postings cannot both spend the same balance
	frappe.db.get_value("Legal Trust Account", txn.trust_account, "name", for_update=True)
	ta = frappe.get_doc("Legal Trust Account", txn.trust_account)
	balance = ta_utils.trust_balance(ta.name)
	try:
		if txn.kind == DEPOSIT:
			check_deposit(txn.amount)
		elif txn.kind == WITHDRAWAL:
			check_withdrawal(balance, txn.amount)
		else:
			check_fee_transfer(balance, txn.amount, ta_utils.invoice_outstanding(txn, ta))
	except ValueError as e:
		frappe.throw(_(str(e)))
	je = ta_utils.make_journal_entry(txn, ta)
	txn.flags.from_api = True
	txn.status, txn.journal_entry = "Posted", je
	txn.save(ignore_permissions=True)
	ta.refresh_balance()
	return je


LOGGED = {"Legal Matter", "Court Case", "Legal Hearing", "Legal Deadline", "Legal Party", "Legal Trust Account",
          "Legal Trust Transaction", "Legal Fee Agreement"}


def _write_log(doctype, name, action):
	frappe.get_doc({"doctype": "Legal Access Log", "user": frappe.session.user, "reference_doctype": doctype,
	                "reference_name": name, "action": action, "accessed_at": frappe.utils.now_datetime()}).insert(ignore_permissions=True)


@frappe.whitelist(methods=["POST"])
def log_access(doctype, name):
	"""Record that the current user opened a sensitive legal document (once a minute per user and document)."""
	if doctype not in LOGGED:
		frappe.throw(_("This document type is not logged"))
	frappe.has_permission(doctype, "read", name, throw=True)
	since = frappe.utils.add_to_date(frappe.utils.now_datetime(), minutes=-1)
	if frappe.db.exists("Legal Access Log", {"user": frappe.session.user, "reference_doctype": doctype,
	                                         "reference_name": name, "action": "Opened", "accessed_at": [">", since]}):
		return
	_write_log(doctype, name, "Opened")


@frappe.whitelist()
def get_hijri_label(date):
	from ledgerx_legal.utils.dates import hijri_label

	return hijri_label(date)


@frappe.whitelist(methods=["POST"])
def export_matter(matter):
	"""Everything the firm holds about one matter, as JSON, for the client or an auditor. Honors the user's read permission."""
	m = frappe.get_doc("Legal Matter", matter)
	m.check_permission("read")
	frappe.has_permission("Legal Matter", "export", throw=True)
	cases = frappe.get_list("Court Case", filters={"matter": matter}, fields=["*"])
	out = {
		"matter": m.as_dict(),
		"client": frappe.get_doc("Legal Party", m.client).as_dict() if frappe.has_permission("Legal Party", "read", m.client) else None,
		"court_cases": cases,
		"hearings": frappe.get_list("Legal Hearing", filters={"matter": matter}, fields=["*"]),
		"deadlines": frappe.get_list("Legal Deadline", filters={"matter": matter}, fields=["*"]),
		"fee_agreements": frappe.get_list("Legal Fee Agreement", filters={"matter": matter}, fields=["*"]),
		"expenses": frappe.get_list("Legal Expense", filters={"matter": matter}, fields=["*"]),
		"time_entries": frappe.get_all("Timesheet Detail", filters={"legal_matter": matter, "parenttype": "Timesheet"},
		                               fields=["parent", "from_time", "to_time", "hours", "is_billable", "description", "sales_invoice"]),
		"trust_accounts": frappe.get_list("Legal Trust Account", filters={"client": m.client}, fields=["name", "company", "balance"]),
	}
	_write_log("Legal Matter", matter, "Exported")
	return out


@frappe.whitelist(methods=["POST"])
def open_case_file(court_case):
	"""Return the case file of a court case, creating it (numbered by the matter's practice area) if it does not exist yet."""
	frappe.has_permission("Court Case", "read", court_case, throw=True)
	existing = frappe.db.get_value("Legal Case File", {"court_case": court_case})
	if existing:
		return existing
	frappe.has_permission("Legal Case File", "create", throw=True)
	matter = frappe.db.get_value("Court Case", court_case, "matter")
	area = frappe.db.get_value("Legal Matter", matter, "practice_area") or "Other"
	doc = frappe.get_doc({"doctype": "Legal Case File", "court_case": court_case, "case_type": area})
	doc.insert()
	return doc.name


@frappe.whitelist(methods=["POST"])
def add_case_documents(case_file, file_urls, doc_type="Other"):
	"""File many uploaded images/PDFs into a case file at once; each becomes a numbered document.

	Only private files the user just uploaded and that belong to nothing else can be taken (nobody can file someone
	else's attachment into a case). Numbers are handed out one at a time under the case file's row lock."""
	from ledgerx_legal.utils.case_file import MAX_BATCH, clean_urls, file_is_takeable

	if isinstance(file_urls, str):
		file_urls = json.loads(file_urls)
	urls = clean_urls(file_urls)
	if not urls:
		frappe.throw(_("No files were sent"))
	if len(urls) > MAX_BATCH:
		frappe.throw(_("Send at most {0} files at a time").format(MAX_BATCH))
	frappe.has_permission("Legal Case File", "write", case_file, throw=True)
	frappe.has_permission("Legal Case Document", "create", throw=True)
	frappe.db.get_value("Legal Case File", case_file, "name", for_update=True)
	added = 0
	for url in urls:
		row = frappe.db.get_value("File", {"file_url": url}, ["name", "file_name", "owner", "attached_to_doctype", "is_private"], as_dict=True)
		if not row or not file_is_takeable(row, frappe.session.user):
			frappe.throw(_("The file {0} cannot be added to a case file").format(frappe.bold(url)))
		doc = frappe.get_doc({"doctype": "Legal Case Document", "case_file": case_file, "title": row.file_name or url.rsplit("/", 1)[-1],
		                      "doc_type": doc_type, "file": url})
		doc.insert()
		frappe.db.set_value("File", row.name, {"attached_to_doctype": "Legal Case Document", "attached_to_name": doc.name,
		                                       "attached_to_field": "file"}, update_modified=False)
		added += 1
	return {"added": added}


@frappe.whitelist(methods=["POST"])
def create_matter_from_crm(doctype, name):
	"""Turn a CRM lead or deal into a client (Legal Party) and a new matter in one step; reuses the client if it already exists."""
	from ledgerx_legal.utils.links import party_from_crm

	if doctype not in ("CRM Lead", "CRM Deal") or "crm" not in frappe.get_installed_apps():
		frappe.throw(_("Frappe CRM is not installed, or this is not a CRM lead or deal"))
	frappe.has_permission(doctype, "read", name, throw=True)
	frappe.has_permission("Legal Matter", "create", throw=True)
	frappe.has_permission("Legal Party", "create", throw=True)
	field = "crm_lead" if doctype == "CRM Lead" else "crm_deal"
	row = frappe.db.get_value(doctype, name, ["lead_name", "first_name", "last_name", "organization", "organization_name", "mobile_no", "phone", "email"], as_dict=True) \
		if doctype == "CRM Deal" else frappe.db.get_value(doctype, name, ["lead_name", "first_name", "last_name", "organization", "mobile_no", "phone", "email"], as_dict=True)
	data = party_from_crm(row or {})
	if not data:
		frappe.throw(_("The CRM record has no name to create a client from"))
	party = frappe.db.get_value("Legal Party", {field: name})
	if not party:
		party = frappe.get_doc({"doctype": "Legal Party", "party_type": "Client", field: name, **data}).insert().name
	matter = frappe.get_doc({"doctype": "Legal Matter", "title": data["party_name"], "client": party}).insert()
	return matter.name


@frappe.whitelist(methods=["POST"])
def open_matter_chat(matter):
	"""Open (creating once) a private Raven chat room for the matter and put the team in it."""
	from ledgerx_legal.utils.links import raven_channel_name

	if "raven" not in frappe.get_installed_apps():
		frappe.throw(_("Raven is not installed"))
	frappe.has_permission("Legal Matter", "read", matter, throw=True)
	channel = frappe.db.get_value("Raven Channel", {"linked_doctype": "Legal Matter", "linked_document": matter})
	team = [r.user for r in frappe.get_doc("Legal Matter", matter).team]
	if not channel:
		workspace = frappe.db.get_value("Raven Workspace", {}, "name") if frappe.db.exists("DocType", "Raven Workspace") else None
		ch = frappe.get_doc({"doctype": "Raven Channel", "channel_name": raven_channel_name(matter), "type": "Private",
		                     "channel_description": frappe.db.get_value("Legal Matter", matter, "title"),
		                     "linked_doctype": "Legal Matter", "linked_document": matter, "workspace": workspace})
		ch.insert(ignore_permissions=True)
		channel = ch.name
	for user in team:
		if not frappe.db.exists("Raven Channel Member", {"channel_id": channel, "user_id": user}):
			frappe.get_doc({"doctype": "Raven Channel Member", "channel_id": channel, "user_id": user}).insert(ignore_permissions=True)
	return {"channel": channel, "workspace": frappe.db.get_value("Raven Channel", channel, "workspace")}


SENDABLE = {"Legal Hearing", "Legal Deadline"}


@frappe.whitelist(methods=["POST"])
def send_whatsapp(doctype, name):
	"""Message the client about a hearing or deadline. Click-to-chat mode returns a wa.me link for the lawyer to send;
	Cloud API mode sends it (only to a client who agreed to receive WhatsApp messages)."""
	from ledgerx_legal.utils import whatsapp_send as ws
	from ledgerx_legal.utils.whatsapp import build_link

	if doctype not in SENDABLE:
		frappe.throw(_("This document type cannot be sent"))
	frappe.has_permission(doctype, "read", name, throw=True)
	frappe.only_for(("Legal Admin", "Legal Lawyer", "Legal Staff"))
	settings = frappe.get_single("Legal Settings")
	mode = settings.whatsapp_mode or "Click-to-chat"
	if mode == "Off":
		frappe.throw(_("WhatsApp is turned off in Legal Settings"))
	doc = frappe.get_doc(doctype, name)
	client = ws.client_phone(doc.matter)
	if not (client and client.phone):
		frappe.throw(_("The client has no phone number"))
	text = ws.hearing_text(doc) if doctype == "Legal Hearing" else ws.deadline_text(doc)
	if mode == "Click-to-chat":
		try:
			return {"mode": "link", "url": build_link(client.phone, text, settings.default_country_code or "20")}
		except ValueError as e:
			frappe.throw(_(str(e)))
	if not client.whatsapp_opt_in:
		frappe.throw(_("This client has not agreed to receive WhatsApp messages"))
	ws.send_cloud(settings, client.phone, text)
	_write_log(doctype, name, "Messaged")
	return {"mode": "sent"}
