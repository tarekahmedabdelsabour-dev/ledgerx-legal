"""Per-matter access. Legal Admin and System Manager see every matter; everyone else sees matters where
they are on the team or are the owner (so a solo lawyer who created a matter always keeps it).

The SQL builders are pure (user and roles are passed in) so they can be tested without a site.
"""

SEE_ALL = {"Legal Admin", "System Manager"}
SCOPED = {"Legal Matter": "name", "Court Case": "matter", "Legal Hearing": "matter", "Legal Deadline": "matter",
          "Legal Fee Agreement": "matter", "Legal Expense": "matter",
          "Legal Case File": "matter", "Legal Case Document": "matter"}


def _escape(value):
	return "'" + str(value).replace("\\", "\\\\").replace("'", "\\'") + "'"


def sees_all(user, roles):
	return user == "Administrator" or bool(SEE_ALL & set(roles or ()))


def visible_matters_sql(user, roles=(), escape=_escape):
	"""SQL condition on `tabLegal Matter`; empty string means no limit."""
	if sees_all(user, roles):
		return ""
	u = escape(user)
	return (
		f"(`tabLegal Matter`.`owner` = {u} or `tabLegal Matter`.`name` in "
		f"(select `parent` from `tabLegal Matter Team` where `parenttype` = 'Legal Matter' and `user` = {u}))"
	)


def condition_for(doctype, user, roles=(), escape=_escape):
	if sees_all(user, roles):
		return ""
	col = SCOPED[doctype]
	u = escape(user)
	inner = (
		f"select `name` from `tabLegal Matter` where `owner` = {u} or `name` in "
		f"(select `parent` from `tabLegal Matter Team` where `parenttype` = 'Legal Matter' and `user` = {u})"
	)
	return f"`tab{doctype}`.`{col}` in ({inner})"


# ---- Frappe hooks (thin wrappers) ----
def _make_conditions(doctype):
	def fn(user=None):
		import frappe

		user = user or frappe.session.user
		return condition_for(doctype, user, frappe.get_roles(user), frappe.db.escape)
	fn.__name__ = "cond_" + doctype.lower().replace(" ", "_")
	return fn


cond_legal_matter = _make_conditions("Legal Matter")
cond_court_case = _make_conditions("Court Case")
cond_legal_hearing = _make_conditions("Legal Hearing")
cond_legal_deadline = _make_conditions("Legal Deadline")
cond_legal_fee_agreement = _make_conditions("Legal Fee Agreement")
cond_legal_expense = _make_conditions("Legal Expense")
cond_legal_case_file = _make_conditions("Legal Case File")
cond_legal_case_document = _make_conditions("Legal Case Document")


def matter_allowed(matter, user, roles):
	import frappe

	if sees_all(user, roles):
		return True
	if not matter:
		return True
	if frappe.db.get_value("Legal Matter", matter, "owner") == user:
		return True
	return bool(frappe.db.exists("Legal Matter Team", {"parent": matter, "parenttype": "Legal Matter", "user": user}))


def matters_of(doc, get_value):
	"""Every matter a document touches: the one stored in the database (resolved through its Court Case when it has
	one) AND the one in the copy the client sent, so a forged `matter` cannot move a record out of its scope."""
	found = set()
	if doc.doctype == "Legal Matter":
		return {doc.name} if doc.get("name") else set()
	case = doc.get("court_case")
	if case:
		found.add(get_value("Court Case", case, "matter"))
	case_file = doc.get("case_file")
	if case_file:
		found.add(get_value("Legal Case File", case_file, "matter"))
	if doc.get("name") and not doc.get("__islocal"):
		stored = get_value(doc.doctype, doc.name, "matter")
		found.add(stored)
	if doc.get("matter"):
		found.add(doc.get("matter"))
	found.discard(None)
	return found


def has_permission(doc, user=None, permission_type=None, **kwargs):
	import frappe

	user = user or frappe.session.user
	if doc.doctype == "Legal Matter" and doc.is_new():
		return True  # creating: the creator becomes Lead in validate
	roles = frappe.get_roles(user)
	if sees_all(user, roles):
		return True
	matters = matters_of(doc, frappe.db.get_value)
	return all(matter_allowed(m, user, roles) for m in matters)
