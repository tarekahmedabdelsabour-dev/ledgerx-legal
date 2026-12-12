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

# --------------------------------------------------------------------------- parties, matters, cases, hearings
PRACTICE_AREAS = "Civil\nCriminal\nCommercial\nFamily\nLabor\nAdministrative\nReal Estate\nCorporate\nArbitration\nOther"

DOCTYPES.append(dict(
	name="Legal Party", autoname="format:PTY-{#####}", title_field="party_name", icon="fa fa-user",
	search_fields="party_name,national_id,commercial_register,phone", perms="practice",
	fields=[
		S("Party"),
		F("party_name", "Data", "Party Name", reqd=1, in_list_view=1),
		F("party_type", "Select", "Party Type", reqd=1, in_list_view=1, in_standard_filter=1, default="Client",
			options="Client\nOpponent\nRelated\nWitness"),
		F("is_company", "Check", "Company"),
		C(),
		F("national_id", "Data", "National ID"),
		F("commercial_register", "Data", "Commercial Register"),
		F("whatsapp_opt_in", "Check", "Client Agreed to Receive WhatsApp Messages",
			description="Tick only after the client agreed. Automatic messages are never sent without it."),
		F("customer", "Link", "Customer", options="Customer", read_only=1, no_copy=1,
			description="Created automatically for clients so invoices and payments go through accounting."),
		S("Contact"),
		F("phone", "Data", "Phone", options="Phone"),
		F("email", "Data", "Email", options="Email"),
		C(),
		F("address", "Small Text", "Address"),
		F("notes", "Small Text", "Notes"),
	],
))

DOCTYPES.append(dict(
	name="Legal Matter Team", istable=True,
	fields=[
		F("user", "Link", "User", options="User", reqd=1, in_list_view=1),
		F("team_role", "Select", "Role", in_list_view=1, default="Member", options="Lead\nMember"),
		F("employee", "Link", "Employee", options="Employee", read_only=1, in_list_view=1,
			description="Found automatically from the user, so HR and time sheets match the team."),
	],
))

DOCTYPES.append(dict(
	name="Legal Related Record", istable=True,
	fields=[
		F("link_doctype", "Link", "Document Type", options="DocType", reqd=1, in_list_view=1),
		F("link_name", "Dynamic Link", "Record", options="link_doctype", reqd=1, in_list_view=1),
		F("note", "Data", "Note", in_list_view=1),
	],
))

DOCTYPES.append(dict(
	name="Legal Matter", autoname="format:MAT-{YYYY}-{#####}", title_field="title", icon="fa fa-briefcase",
	search_fields="title,client,practice_area,status", perms="practice",
	fields=[
		S("Matter"),
		F("title", "Data", "Title", reqd=1, in_list_view=1),
		F("client", "Link", "Client", options="Legal Party", reqd=1, in_list_view=1, in_standard_filter=1),
		F("practice_area", "Select", "Practice Area", in_list_view=1, in_standard_filter=1, options=PRACTICE_AREAS),
		C(),
		F("status", "Select", "Status", default="Open", reqd=1, in_list_view=1, in_standard_filter=1, options="Open\nOn hold\nClosed"),
		F("opened_on", "Date", "Opened On", default="Today"),
		F("jurisdiction", "Link", "Jurisdiction", options="Legal Jurisdiction",
			description="Leave empty to use the default jurisdiction."),
		S("Team"),
		F("team", "Table", "Team", options="Legal Matter Team",
			description="Only these users, the creator and Legal Admin can open this matter."),
		S("Related Records"),
		F("related_records", "Table", "Related Records", options="Legal Related Record",
			description="Link anything from another LedgerX module to this matter: a property, a vehicle, a contract, an invoice."),
		S("Description"),
		F("description", "Text Editor", "Description"),
	],
))

DOCTYPES.append(dict(
	name="Court Case", autoname="format:CASE-{YYYY}-{#####}", title_field="case_number", icon="fa fa-gavel",
	search_fields="case_number,court,matter", perms="practice",
	fields=[
		S("Case"),
		F("matter", "Link", "Matter", options="Legal Matter", reqd=1, in_list_view=1, in_standard_filter=1, set_only_once=1),
		F("level", "Select", "Level", reqd=1, in_list_view=1, default="First instance", options="First instance\nAppeal\nCassation"),
		F("status", "Select", "Status", reqd=1, in_list_view=1, default="Open", options="Open\nJudgment issued\nAppealed\nClosed"),
		C(),
		F("court", "Data", "Court", reqd=1, in_list_view=1),
		F("circuit", "Data", "Circuit"),
		F("case_number", "Data", "Case Number", reqd=1, in_list_view=1),
		F("case_year", "Int", "Case Year"),
		S("Najiz and Official Records"),
		F("najiz_reference", "Data", "Najiz Reference", description="Entered by hand. LedgerX does not connect to Najiz."),
		F("najiz_link", "Data", "Najiz Link", options="URL"),
		S("Judgment"),
		F("judgment_date", "Date", "Judgment Date",
			description="Appeal and cassation periods count from this date. Deadlines are proposed from it."),
	],
))

DOCTYPES.append(dict(
	name="Legal Hearing", autoname="format:HRG-{YYYY}-{#####}", title_field="court_case", icon="fa fa-calendar",
	search_fields="court_case,matter,hearing_date", perms="practice",
	fields=[
		S("Hearing"),
		F("court_case", "Link", "Court Case", options="Court Case", reqd=1, in_list_view=1),
		F("matter", "Link", "Matter", options="Legal Matter", fetch_from="court_case.matter", read_only=1, in_standard_filter=1),
		C(),
		F("hearing_date", "Date", "Hearing Date", reqd=1, in_list_view=1),
		F("hearing_time", "Time", "Hearing Time"),
		S("Outcome"),
		F("result", "Small Text", "Result"),
		F("next_hearing_date", "Date", "Next Hearing Date"),
		F("reminder_sent_on", "Date", "WhatsApp Reminder Sent On", read_only=1, no_copy=1),
	],
))

DOCTYPES.append(dict(
	name="Legal Deadline", autoname="format:DL-{YYYY}-{#####}", title_field="court_case", icon="fa fa-clock-o",
	search_fields="court_case,matter,rule,status", perms="practice",
	fields=[
		S("Deadline"),
		F("court_case", "Link", "Court Case", options="Court Case", reqd=1, in_list_view=1),
		F("matter", "Link", "Matter", options="Legal Matter", fetch_from="court_case.matter", read_only=1, in_standard_filter=1),
		F("rule", "Link", "Rule", options="Legal Deadline Rule", reqd=1, in_list_view=1),
		F("rule_review_status", "Data", "Rule Review Status", fetch_from="rule.review_status", read_only=1, in_list_view=1),
		C(),
		F("start_date", "Date", "Start Date", reqd=1, description="The judgment or notification date the period counts from."),
		F("due_date", "Date", "Due Date", read_only=1, in_list_view=1, no_copy=1),
		F("status", "Select", "Status", read_only=1, in_list_view=1, in_standard_filter=1, default="Proposed",
			options="Proposed\nConfirmed\nMissed\nDone", no_copy=1),
		S("How this date was reached"),
		F("explanation", "Long Text", "Explanation", read_only=1, no_copy=1),
		S("Confirmation"),
		F("confirmed_by", "Link", "Confirmed By", options="User", read_only=1, no_copy=1),
		C(),
		F("confirmed_on", "Date", "Confirmed On", read_only=1, no_copy=1),
	],
))

# --------------------------------------------------------------------------- case file (one per court case)
DOCTYPES.append(dict(
	name="Legal Case File", title_field="court_case", icon="fa fa-folder-open",
	search_fields="court_case,matter,case_type", perms="practice",
	fields=[
		S("Case File"),
		F("court_case", "Link", "Court Case", options="Court Case", reqd=1, unique=1, set_only_once=1, in_list_view=1),
		F("matter", "Link", "Matter", options="Legal Matter", fetch_from="court_case.matter", read_only=1, in_standard_filter=1),
		C(),
		F("case_type", "Select", "Case Type", options=PRACTICE_AREAS, reqd=1, set_only_once=1, in_list_view=1, in_standard_filter=1,
			description="Sets the file number series (for example CIV-2026-00001 for Civil). It cannot be changed later."),
		F("status", "Select", "Status", default="Open", in_list_view=1, options="Open\nArchived"),
		S("Notes"),
		F("notes", "Small Text", "Notes"),
		F("last_doc_no", "Int", "Last Document Number", read_only=1, no_copy=1, default="0", hidden=1),
	],
))

DOCTYPES.append(dict(
	name="Legal Case Document", autoname="format:LDOC-{YYYY}-{#######}", title_field="title", icon="fa fa-file-image-o",
	search_fields="title,case_file,doc_type", perms="practice", image_field="file",
	fields=[
		S("Document"),
		F("case_file", "Link", "Case File", options="Legal Case File", reqd=1, in_list_view=1, in_standard_filter=1, set_only_once=1),
		F("matter", "Link", "Matter", options="Legal Matter", fetch_from="case_file.matter", read_only=1, in_standard_filter=1),
		F("doc_no", "Int", "Number in File", read_only=1, no_copy=1, in_list_view=1,
			description="Assigned automatically, in order, inside the case file. A number is never reused."),
		C(),
		F("title", "Data", "Title", reqd=1, in_list_view=1),
		F("doc_type", "Select", "Document Type", in_list_view=1, in_standard_filter=1, default="Other",
			options="Statement of claim\nPower of attorney\nMemorandum\nJudgment\nContract\nIdentity document\nEvidence\nCorrespondence\nMinutes\nOther"),
		F("doc_date", "Date", "Document Date"),
		S("File"),
		F("file", "Attach", "File", reqd=1, description="Image or PDF of the document."),
		F("notes", "Small Text", "Notes"),
	],
))

# --------------------------------------------------------------------------- fees and expenses
DOCTYPES.append(dict(
	name="Legal Fee Agreement", autoname="format:FEE-{YYYY}-{#####}", title_field="matter", icon="fa fa-handshake-o",
	search_fields="matter,fee_type,status", perms="practice",
	fields=[
		S("Agreement"),
		F("matter", "Link", "Matter", options="Legal Matter", reqd=1, in_list_view=1, in_standard_filter=1),
		F("fee_type", "Select", "Fee Type", reqd=1, in_list_view=1, default="Hourly", options="Hourly\nFixed\nRetainer\nSuccess fee"),
		F("status", "Select", "Status", default="Active", options="Active\nEnded", in_list_view=1),
		C(),
		F("rate", "Currency", "Hourly Rate", depends_on="eval:doc.fee_type=='Hourly'", mandatory_depends_on="eval:doc.fee_type=='Hourly'"),
		F("amount", "Currency", "Amount", depends_on="eval:doc.fee_type!='Hourly'"),
		F("currency", "Link", "Currency", options="Currency"),
		S("Terms"),
		F("terms", "Small Text", "Terms"),
	],
))

DOCTYPES.append(dict(
	name="Legal Expense", autoname="format:LEX-{YYYY}-{#####}", title_field="description", icon="fa fa-money",
	search_fields="matter,description", perms="practice",
	fields=[
		S("Expense"),
		F("matter", "Link", "Matter", options="Legal Matter", reqd=1, in_list_view=1, in_standard_filter=1),
		F("expense_date", "Date", "Date", reqd=1, default="Today", in_list_view=1),
		F("description", "Data", "Description", reqd=1, in_list_view=1),
		C(),
		F("amount", "Currency", "Amount", reqd=1, in_list_view=1),
		F("billable", "Check", "Billable", default=1, in_list_view=1),
		F("invoiced", "Check", "Invoiced", read_only=1, no_copy=1, in_list_view=1),
		F("sales_invoice", "Link", "Sales Invoice", options="Sales Invoice", read_only=1, no_copy=1),
		S("Receipt"),
		F("receipt", "Attach", "Receipt"),
	],
))

# --------------------------------------------------------------------------- client trust accounts
DOCTYPES.append(dict(
	name="Legal Trust Account", autoname="format:TRU-{#####}", title_field="client", icon="fa fa-lock",
	search_fields="client,company", perms="trust",
	fields=[
		S("Trust Account"),
		F("client", "Link", "Client", options="Legal Party", reqd=1, in_list_view=1, in_standard_filter=1),
		F("company", "Link", "Company", options="Company", reqd=1, in_list_view=1),
		C(),
		F("balance", "Currency", "Balance", read_only=1, in_list_view=1, no_copy=1,
			description="Deposits less withdrawals and transfers to fees. Recalculated from posted transactions every time."),
		S("Accounting"),
		F("account", "Link", "Client Trust Account (Liability)", options="Account", read_only=1, no_copy=1,
			description="Created for this client under Client Trust Funds. Client money never mixes with the firm's."),
		C(),
		F("bank_account", "Link", "Bank Account (optional)", options="Account",
			description="The bank account that holds this client's money. Leave empty to use the company's default bank or cash account."),
	],
))

DOCTYPES.append(dict(
	name="Legal Trust Transaction", autoname="format:TTX-{YYYY}-{#####}", title_field="trust_account", icon="fa fa-exchange",
	search_fields="trust_account,kind,status", perms="trust",
	fields=[
		S("Transaction"),
		F("trust_account", "Link", "Trust Account", options="Legal Trust Account", reqd=1, in_list_view=1, in_standard_filter=1),
		F("kind", "Select", "Kind", reqd=1, in_list_view=1, options="Deposit\nWithdrawal\nTransfer to fees"),
		F("amount", "Currency", "Amount", reqd=1, in_list_view=1),
		C(),
		F("posting_date", "Date", "Posting Date", reqd=1, default="Today"),
		F("status", "Select", "Status", read_only=1, default="Draft", options="Draft\nPosted", in_list_view=1,
			in_standard_filter=1, no_copy=1),
		F("invoice", "Link", "Sales Invoice", options="Sales Invoice", depends_on="eval:doc.kind=='Transfer to fees'",
			mandatory_depends_on="eval:doc.kind=='Transfer to fees'",
			description="The invoice this fee transfer pays. It cannot be more than the amount still due."),
		S("Details"),
		F("reason", "Small Text", "Reason", reqd=1),
		F("journal_entry", "Link", "Journal Entry", options="Journal Entry", read_only=1, no_copy=1),
	],
))

# --------------------------------------------------------------------------- access log
DOCTYPES.append(dict(
	name="Legal Access Log", autoname="hash", title_field="reference_name", icon="fa fa-eye", perms="log",
	search_fields="user,reference_doctype,reference_name",
	fields=[
		F("user", "Link", "User", options="User", read_only=1, in_list_view=1, in_standard_filter=1),
		F("reference_doctype", "Data", "Document Type", read_only=1, in_list_view=1, in_standard_filter=1),
		F("reference_name", "Data", "Document Name", read_only=1, in_list_view=1),
		F("action", "Select", "Action", read_only=1, in_list_view=1, options="Opened\nExported\nMessaged"),
		F("accessed_at", "Datetime", "Accessed At", read_only=1, in_list_view=1),
	],
))

# --------------------------------------------------------------------------- WhatsApp settings
DOCTYPES.append(dict(
	name="Legal Settings", single=True, icon="fa fa-cog", perms="settings",
	fields=[
		S("WhatsApp"),
		F("whatsapp_mode", "Select", "WhatsApp Mode", default="Click-to-chat", options="Off\nClick-to-chat\nCloud API",
			description="Click-to-chat opens WhatsApp with a ready message and you press send. Cloud API sends by itself and needs a Meta WhatsApp Business account."),
		F("default_country_code", "Data", "Default Country Code", default="20", description="Added to local numbers that start with 0. Egypt is 20."),
		S("Cloud API"),
		F("whatsapp_phone_number_id", "Data", "WhatsApp Phone Number ID", depends_on="eval:doc.whatsapp_mode=='Cloud API'"),
		F("whatsapp_access_token", "Password", "WhatsApp Access Token", depends_on="eval:doc.whatsapp_mode=='Cloud API'"),
		C(),
		F("whatsapp_template_name", "Data", "Approved Template Name", depends_on="eval:doc.whatsapp_mode=='Cloud API'",
			description="An approved message template with one text parameter in the body."),
		F("whatsapp_template_language", "Data", "Template Language", default="ar", depends_on="eval:doc.whatsapp_mode=='Cloud API'"),
		F("graph_api_version", "Data", "API Version", default="v21.0", depends_on="eval:doc.whatsapp_mode=='Cloud API'"),
		S("Automatic Reminders"),
		F("auto_remind_hearings", "Check", "Remind Clients the Day Before a Hearing", depends_on="eval:doc.whatsapp_mode=='Cloud API'",
			description="Sends one message the day before each hearing, only to clients who agreed to receive WhatsApp messages. Off by default."),
	],
))

EXTRA_STRINGS += ['Legal Matters On Hold', 'Legal Matters Opened per Month', 'Legal Matters by Practice Area', 'Legal Matters by Status', 'Legal Missed Deadlines', 'Legal Open Matters', 'Legal Proposed Deadlines']
