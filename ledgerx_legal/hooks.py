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
