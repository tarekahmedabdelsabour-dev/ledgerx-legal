"""Field specs for every Legal Practice DocType. See gen.py."""


def F(fieldname, ftype, label, **o):
	return ("F", fieldname, ftype, label, o)


def S(label="", **o):
	return ("S", label, o)


def C(**o):
	return ("C", o)


DOCTYPES = []
EXTRA_STRINGS = []

# --------------------------------------------------------------------------- jurisdictions and deadline rules
DOCTYPES.append(dict(
	name="Legal Holiday", istable=True,
	fields=[
		F("holiday_date", "Date", "Date", reqd=1, in_list_view=1),
		F("label", "Data", "Label", in_list_view=1),
		F("kind", "Select", "Kind", in_list_view=1, options="Official\nJudicial", default="Official"),
	],
))

DOCTYPES.append(dict(
	name="Legal Recess", istable=True,
	fields=[
		F("from_date", "Date", "From", reqd=1, in_list_view=1),
		F("to_date", "Date", "To", reqd=1, in_list_view=1),
		F("label", "Data", "Label", in_list_view=1),
	],
))

DOCTYPES.append(dict(
	name="Legal Jurisdiction", autoname="field:jurisdiction_name", title_field="jurisdiction_name",
	icon="fa fa-balance-scale", search_fields="jurisdiction_name,country",
	fields=[
		S("Jurisdiction"),
		F("jurisdiction_name", "Data", "Jurisdiction Name", reqd=1, unique=1),
		F("country", "Link", "Country", options="Country"),
		C(),
		F("is_default", "Check", "Default Jurisdiction",
			description="Used when a matter does not name another jurisdiction. Only one can be the default."),
		S("Weekend"),
		F("weekend_mon", "Check", "Monday"),
		F("weekend_tue", "Check", "Tuesday"),
		F("weekend_wed", "Check", "Wednesday"),
		F("weekend_thu", "Check", "Thursday"),
		C(),
		F("weekend_fri", "Check", "Friday"),
		F("weekend_sat", "Check", "Saturday"),
		F("weekend_sun", "Check", "Sunday"),
		S("Holidays"),
		F("holidays", "Table", "Holidays", options="Legal Holiday",
			description="Official holidays change every year. Enter them here before relying on a deadline that falls near one."),
		S("Judicial Recess"),
		F("recess", "Table", "Judicial Recess", options="Legal Recess"),
	],
))

DOCTYPES.append(dict(
	name="Legal Deadline Rule", autoname="field:rule_name", title_field="rule_name", icon="fa fa-hourglass-half",
	search_fields="rule_name,jurisdiction,review_status",
	fields=[
		S("Rule"),
		F("rule_name", "Data", "Rule Name", reqd=1, unique=1, in_list_view=1),
		F("jurisdiction", "Link", "Jurisdiction", options="Legal Jurisdiction", reqd=1, in_list_view=1, in_standard_filter=1),
		F("description", "Small Text", "Legal Source and Notes",
			description="The article or law this period comes from. A lawyer must confirm it before the rule is used."),
		S("Counting"),
		F("days", "Int", "Period", reqd=1, in_list_view=1),
		F("unit", "Select", "Unit", reqd=1, default="days", options="days\nmonths\nyears"),
		F("calendar", "Select", "Calendar", reqd=1, default="gregorian", options="gregorian\nhijri"),
		C(),
		F("exclude_start", "Check", "Do Not Count the Start Day", default=1),
		F("roll_forward", "Check", "Move to the Next Working Day", default=1,
			description="If the last day is a weekend or holiday, the deadline moves to the next working day."),
		F("recess_policy", "Select", "Judicial Recess", default="none", options="none\nextend_to_end",
			description="extend_to_end: a deadline that falls inside the recess moves to the day after it ends."),
		S("Review"),
		F("review_status", "Select", "Review Status", default="Not reviewed", options="Not reviewed\nReviewed",
			read_only=1, in_list_view=1, in_standard_filter=1, no_copy=1),
		C(),
		F("reviewed_by", "Link", "Reviewed By", options="User", read_only=1, no_copy=1),
		F("reviewed_on", "Date", "Reviewed On", read_only=1, no_copy=1),
	],
))
