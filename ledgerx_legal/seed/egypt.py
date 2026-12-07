"""Draft Egyptian procedural periods.

EVERY rule here is a DRAFT written from general knowledge of the Egyptian procedural laws. None is marked
Reviewed: the system refuses to confirm a deadline from a rule until a lawyer has reviewed it (see
engine/review.py and api.mark_rule_reviewed). Official holidays are not seeded because they change every year
(several follow the Hijri calendar); the office enters them under Legal Jurisdiction.
"""

JURISDICTION = {
	"jurisdiction_name": "Egypt",
	"country": "Egypt",
	"is_default": 1,
	"weekend_days": [4, 5],  # Friday, Saturday (date.weekday(): Monday = 0)
}

_CIVIL = "Civil and Commercial Procedures Law No. 13 of 1968"
_CRIM = "Criminal Procedure Law No. 150 of 1950"
_CASS = "Law No. 57 of 1959 on Cassation Appeals"
_NOTE = " DRAFT: not reviewed by a lawyer."

RULES = [
	dict(rule_name="EG - Appeal of a civil or commercial judgment", days=40,
	     description=f"{_CIVIL}, art. 227: 40 days from the date the judgment is issued or notified, as the law provides.{_NOTE}"),
	dict(rule_name="EG - Appeal of a summary (urgent) judgment", days=15,
	     description=f"{_CIVIL}, art. 227: 15 days for urgent-matter judgments.{_NOTE}"),
	dict(rule_name="EG - Cassation appeal (civil and criminal)", days=60,
	     description=f"{_CASS}, art. 34: 60 days from the judgment date or notification as the law provides.{_NOTE}"),
	dict(rule_name="EG - Appeal of a misdemeanor judgment", days=10,
	     description=f"{_CRIM}, art. 406: 10 days from the judgment date.{_NOTE}"),
	dict(rule_name="EG - Opposition to a judgment in absentia (misdemeanor)", days=10,
	     description=f"{_CRIM}, art. 398: 10 days from the notification.{_NOTE}"),
	dict(rule_name="EG - Annulment of an administrative decision", days=60,
	     description=f"State Council Law No. 47 of 1972, art. 24: 60 days from publication or notification of the decision.{_NOTE}"),
	dict(rule_name="EG - Action to annul an arbitration award", days=90,
	     description=f"Arbitration Law No. 27 of 1994, art. 54: 90 days from the date the award is notified.{_NOTE}"),
]

RULE_DEFAULTS = dict(unit="days", calendar="gregorian", exclude_start=1, roll_forward=1, recess_policy="none")
