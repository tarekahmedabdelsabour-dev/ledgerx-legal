import frappe
from frappe import _

from ledgerx_legal.utils.scope import visible_matters_sql


def execute(filters=None):
	filters = frappe._dict(filters or {})
	by_lawyer = filters.group_by == "Lawyer"
	scope = visible_matters_sql(frappe.session.user, frappe.get_roles(), frappe.db.escape)
	matter_cond = " and lm.name = %(matter)s" if filters.matter else ""
	scope_cond = f" and {scope}".replace("`tabLegal Matter`", "lm") if scope else ""
	# time cost and hours per matter (and lawyer)
	time_rows = frappe.db.sql(
		f"""select lm.name as matter, lm.title, ts.employee_name as lawyer, sum(td.hours) as hours, sum(td.costing_amount) as cost
		    from `tabTimesheet Detail` td join `tabTimesheet` ts on ts.name = td.parent and ts.docstatus = 1
		    join `tabLegal Matter` lm on lm.name = td.legal_matter
		    where 1 = 1 {matter_cond}{scope_cond} group by lm.name, ts.employee_name""",
		filters, as_dict=True,
	)
	billed = {r.matter: r.billed for r in frappe.db.sql(
		f"""select si.legal_matter as matter, sum(si.base_net_total) as billed from `tabSales Invoice` si
		    join `tabLegal Matter` lm on lm.name = si.legal_matter
		    where si.docstatus = 1 {matter_cond}{scope_cond} group by si.legal_matter""", filters, as_dict=True)}
	spent = {r.matter: r.spent for r in frappe.db.sql(
		f"""select le.matter, sum(le.amount) as spent from `tabLegal Expense` le
		    join `tabLegal Matter` lm on lm.name = le.matter where 1 = 1 {matter_cond}{scope_cond} group by le.matter""",
		filters, as_dict=True)}
	# a matter's billed fees and expenses are shared out across its lawyers by hours, so per-lawyer margins add up
	hours_of = {}
	for r in time_rows:
		hours_of[r.matter] = hours_of.get(r.matter, 0) + (r.hours or 0)
	rows = []
	for r in time_rows:
		share = (r.hours or 0) / hours_of[r.matter] if hours_of[r.matter] else 0
		rows.append({
			"matter": r.matter, "title": r.title, "lawyer": r.lawyer, "hours": round(r.hours or 0, 2),
			"billed": round((billed.get(r.matter, 0) or 0) * share, 2), "cost": round(r.cost or 0, 2),
			"expenses": round((spent.get(r.matter, 0) or 0) * share, 2),
		})
	for matter in set(billed) | set(spent):  # matters with fees or expenses but no time yet still show
		if matter not in hours_of:
			rows.append({"matter": matter, "title": frappe.db.get_value("Legal Matter", matter, "title"), "lawyer": "",
			             "hours": 0, "billed": round(billed.get(matter, 0) or 0, 2), "cost": 0,
			             "expenses": round(spent.get(matter, 0) or 0, 2)})
	if not by_lawyer:
		merged = {}
		for r in rows:
			t = merged.setdefault(r["matter"], {**r, "lawyer": "", "hours": 0, "billed": 0, "cost": 0, "expenses": 0})
			for k in ("hours", "billed", "cost", "expenses"):
				t[k] = round(t[k] + r[k], 2)
		rows = list(merged.values())
	for r in rows:
		r["margin"] = round(r["billed"] - r["cost"] - r["expenses"], 2)
	rows.sort(key=lambda r: (r["matter"], r["lawyer"] or ""))
	columns = [
		{"label": _("Matter"), "fieldname": "matter", "fieldtype": "Link", "options": "Legal Matter", "width": 140},
		{"label": _("Title"), "fieldname": "title", "fieldtype": "Data", "width": 200},
	]
	if by_lawyer:
		columns.append({"label": _("Lawyer"), "fieldname": "lawyer", "fieldtype": "Data", "width": 160})
	columns += [
		{"label": _("Hours"), "fieldname": "hours", "fieldtype": "Float", "width": 90},
		{"label": _("Billed Fees"), "fieldname": "billed", "fieldtype": "Currency", "width": 120},
		{"label": _("Cost of Time"), "fieldname": "cost", "fieldtype": "Currency", "width": 120},
		{"label": _("Expenses"), "fieldname": "expenses", "fieldtype": "Currency", "width": 120},
		{"label": _("Margin"), "fieldname": "margin", "fieldtype": "Currency", "width": 120},
	]
	return columns, rows
