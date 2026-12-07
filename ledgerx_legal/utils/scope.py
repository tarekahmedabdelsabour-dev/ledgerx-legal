"""Per-matter access. Legal Admin and System Manager see every matter; everyone else sees matters where
they are on the team or are the owner (so a solo lawyer who created a matter always keeps it).

The SQL builders are pure (user and roles are passed in) so they can be tested without a site.
"""

SEE_ALL = {"Legal Admin", "System Manager"}
SCOPED = {"Legal Matter": "name", "Court Case": "matter", "Legal Hearing": "matter", "Legal Deadline": "matter"}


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


def matter_allowed(matter, user, roles):
	import frappe

	if sees_all(user, roles):
		return True
	if not matter:
		return True
	if frappe.db.get_value("Legal Matter", matter, "owner") == user:
		return True
	return bool(frappe.db.exists("Legal Matter Team", {"parent": matter, "parenttype": "Legal Matter", "user": user}))


def has_permission(doc, user=None, permission_type=None, **kwargs):
	import frappe

	user = user or frappe.session.user
	matter = doc.name if doc.doctype == "Legal Matter" else doc.get("matter")
	if doc.doctype == "Legal Matter" and doc.is_new():
		return True  # creating: the creator becomes Lead in validate
	return matter_allowed(matter, user, frappe.get_roles(user))
