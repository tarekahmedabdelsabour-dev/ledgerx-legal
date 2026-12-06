import frappe

MODULE = "Legal Practice"
ROLES = ("Legal Admin", "Legal Lawyer", "Legal Staff", "Legal Accountant", "Legal Rules Reviewer")


def check_app_permission():
	if frappe.session.user == "Administrator":
		return True
	return bool(set(frappe.get_roles()) & (set(ROLES) | {"System Manager"}))


def ensure_modules():
	if not frappe.db.exists("Module Def", MODULE):
		frappe.get_doc({"doctype": "Module Def", "module_name": MODULE, "app_name": "ledgerx_legal"}).insert(
			ignore_permissions=True
		)


def ensure_roles():
	for role in ROLES:
		if not frappe.db.exists("Role", role):
			frappe.get_doc({"doctype": "Role", "role_name": role, "desk_access": 1}).insert(ignore_permissions=True)


def _run(fn):
	"""One failing step must never abort install/migrate: log it and continue."""
	try:
		fn()
		frappe.db.commit()
	except Exception:
		frappe.db.rollback()
		frappe.log_error(title=f"ledgerx_legal install step failed: {fn.__name__}")


def after_install():
	_run(ensure_modules)
	_run(ensure_roles)
	frappe.clear_cache()


def after_migrate():
	_run(ensure_modules)
	_run(ensure_roles)
	frappe.clear_cache()
