from ledgerx_legal import __version__ as app_version  # noqa: F401

app_name = "ledgerx_legal"
app_title = "LedgerX Legal"
app_publisher = "LedgerX"
app_description = "Law practice management for LedgerX: matters, hearings, deadlines, time, fees and client trust accounts"
app_email = "hello@ledgerx.local"
app_license = "mit"

required_apps = ["erpnext", "hrms"]

# Tile on the desk home screen / apps screen
add_to_apps_screen = [
	{
		"name": "ledgerx_legal",
		"logo": "/assets/ledgerx/images/apps/legal.svg",
		"title": "Legal Practice",
		"route": "/desk/legal-practice",
		"has_permission": "ledgerx_legal.install.check_app_permission",
	}
]

after_install = "ledgerx_legal.install.after_install"
after_migrate = "ledgerx_legal.install.after_migrate"

permission_query_conditions = {
	"Legal Matter": "ledgerx_legal.utils.scope.cond_legal_matter",
	"Court Case": "ledgerx_legal.utils.scope.cond_court_case",
	"Legal Hearing": "ledgerx_legal.utils.scope.cond_legal_hearing",
	"Legal Expense": "ledgerx_legal.utils.scope.cond_legal_expense",
	"Legal Fee Agreement": "ledgerx_legal.utils.scope.cond_legal_fee_agreement",
	"Legal Deadline": "ledgerx_legal.utils.scope.cond_legal_deadline",
	"Legal Case File": "ledgerx_legal.utils.scope.cond_legal_case_file",
	"Legal Case Document": "ledgerx_legal.utils.scope.cond_legal_case_document",
}

has_permission = {
	"Legal Matter": "ledgerx_legal.utils.scope.has_permission",
	"Court Case": "ledgerx_legal.utils.scope.has_permission",
	"Legal Hearing": "ledgerx_legal.utils.scope.has_permission",
	"Legal Expense": "ledgerx_legal.utils.scope.has_permission",
	"Legal Fee Agreement": "ledgerx_legal.utils.scope.has_permission",
	"Legal Deadline": "ledgerx_legal.utils.scope.has_permission",
	"Legal Case File": "ledgerx_legal.utils.scope.has_permission",
	"Legal Case Document": "ledgerx_legal.utils.scope.has_permission",
}

scheduler_events = {"daily": ["ledgerx_legal.tasks.daily"]}
app_include_icons = ["/assets/ledgerx_legal/icons/module-icons.svg"]

doc_events = {"Journal Entry": {"before_cancel": "ledgerx_legal.utils.trust_accounts.block_cancel_of_trust_entry"}}
