"""Whitelisted methods and helpers for the rules engine."""
import frappe
from frappe import _

from ledgerx_legal.engine.deadlines import Calendar, Rule
from ledgerx_legal.engine.review import REVIEWED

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
