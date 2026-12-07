"""Whitelisted methods and helpers for the rules engine."""
import frappe
from frappe import _

from ledgerx_legal.engine.deadlines import Calendar, Rule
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
