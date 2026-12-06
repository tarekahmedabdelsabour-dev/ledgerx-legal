"""Deadline rules engine: pure Python, no Frappe.

compute_deadline(start, rule, calendar) -> Result(due, steps)

Counting: `days` rules count calendar days; `months` / `years` rules land on the corresponding day number
(clamped to the month's length). With exclude_start the start day is not counted (day 1 is the next day).
Then, in this order: weekend / holiday roll-forward, judicial recess. Every adjustment is written to `steps`
so a lawyer can see how the date was reached; nothing is silent.
"""
import calendar as _cal
from dataclasses import dataclass, field
from datetime import date, timedelta

UNITS = ("days", "months", "years")
CALENDARS = ("gregorian", "hijri")
RECESS_POLICIES = ("none", "extend_to_end")
_MAX_LOOPS = 400


@dataclass
class Rule:
	days: int
	unit: str = "days"
	calendar: str = "gregorian"
	exclude_start: bool = True
	roll_forward: bool = True
	recess_policy: str = "none"


@dataclass
class Calendar:
	weekend_days: set = field(default_factory=set)  # date.weekday() numbers, Monday = 0
	holidays: set = field(default_factory=set)
	recess: list = field(default_factory=list)  # [(first_day, last_day)]


@dataclass
class Result:
	due: date
	steps: list


def _validate(start, rule, cal):
	if not isinstance(start, date):
		raise ValueError("Start date is required")
	if not isinstance(rule.days, int) or rule.days <= 0:
		raise ValueError("The rule must count at least 1 day/month/year")
	if rule.unit not in UNITS:
		raise ValueError(f"Unknown unit: {rule.unit}")
	if rule.calendar not in CALENDARS:
		raise ValueError(f"Unknown calendar: {rule.calendar}")
	if rule.recess_policy not in RECESS_POLICIES:
		raise ValueError(f"Unknown recess policy: {rule.recess_policy}")
	if not set(cal.weekend_days) <= set(range(7)):
		raise ValueError("Weekend days must be 0-6")


def _add_months_gregorian(d, months):
	index = d.year * 12 + (d.month - 1) + months
	year, month = divmod(index, 12)
	month += 1
	return date(year, month, min(d.day, _cal.monthrange(year, month)[1]))


def _add_months_hijri(d, months):
	from hijridate import Gregorian, Hijri

	try:
		h = Gregorian(d.year, d.month, d.day).to_hijri()
		index = h.year * 12 + (h.month - 1) + months
		year, month = divmod(index, 12)
		month += 1
		day = min(h.day, Hijri(year, month, 1).month_length())
		g = Hijri(year, month, day).to_gregorian()
	except (ValueError, OverflowError) as e:
		raise ValueError(f"Hijri conversion is out of range: {e}") from e
	return date(g.year, g.month, g.day)


def _counted_end(start, rule):
	if rule.unit == "days":
		return start + timedelta(days=rule.days if rule.exclude_start else rule.days - 1)
	months = rule.days * (12 if rule.unit == "years" else 1)
	add = _add_months_hijri if rule.calendar == "hijri" else _add_months_gregorian
	end = add(start, months)
	return end if rule.exclude_start else end - timedelta(days=1)


def _blocked(d, cal):
	return d.weekday() in cal.weekend_days or d in cal.holidays


def _roll(d, cal, steps):
	moved_from = d
	for _ in range(_MAX_LOOPS):
		if not _blocked(d, cal):
			break
		d += timedelta(days=1)
	else:
		raise ValueError("No working day found: check the weekend and holiday settings")
	if d != moved_from:
		steps.append(f"Moved from {moved_from.isoformat()} (weekend or holiday) to {d.isoformat()}")
	return d


def compute_deadline(start, rule, cal):
	_validate(start, rule, cal)
	steps = [f"Start {start.isoformat()}; {rule.days} {rule.unit} ({rule.calendar}), "
	         f"start day {'not counted' if rule.exclude_start else 'counted'}"]
	due = _counted_end(start, rule)
	steps.append(f"Counted end {due.isoformat()}")
	for _ in range(_MAX_LOOPS):
		before = due
		if rule.roll_forward:
			due = _roll(due, cal, steps)
		if rule.recess_policy == "extend_to_end":
			for first, last in cal.recess:
				if first <= due <= last:
					due = last + timedelta(days=1)
					steps.append(f"Falls in the judicial recess ({first.isoformat()} to {last.isoformat()}); moved to {due.isoformat()}")
					break
		if due == before:
			break
	else:
		raise ValueError("Deadline did not settle: check the recess and holiday settings")
	steps.append(f"Due {due.isoformat()}")
	return Result(due=due, steps=steps)
