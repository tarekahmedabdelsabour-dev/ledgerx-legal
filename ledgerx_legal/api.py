"""Whitelisted methods and helpers for the rules engine."""
import frappe
from frappe import _

from ledgerx_legal.engine.deadlines import Calendar, Rule
from ledgerx_legal.engine.billing import price_hours
from ledgerx_legal.engine.inputs import can_confirm
from ledgerx_legal.engine.review import REVIEWED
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
	"""Confirm a proposed deadline. Refused while its rule is not reviewed by a lawyer."""
	doc = frappe.get_doc("Legal Deadline", name)
	doc.check_permission("write")
	need_status(doc, "Proposed", message=_("The deadline is {0}"))
	review = frappe.db.get_value("Legal Deadline Rule", doc.rule, "review_status", for_update=True)
	if not can_confirm(review):
		frappe.throw(_("The rule {0} has not been reviewed by a lawyer, so this deadline cannot be confirmed yet.").format(doc.rule))
	doc.flags.from_api = True
	doc.status, doc.confirmed_by, doc.confirmed_on = "Confirmed", frappe.session.user, frappe.utils.today()
	doc.save()
	return doc.name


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
		   order by td.from_time""",
		(matter,), as_dict=True,
	)
	expenses = frappe.get_all("Legal Expense", filters={"matter": matter, "billable": 1, "invoiced": 0},
	                          fields=["name", "amount"])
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
