# LedgerX Legal

Law-practice management for LedgerX, for any office from one lawyer to a large firm.

## What is in version 0.2.0 (phase 1)
- Parties (clients, opponents, related, witnesses); a client gets an ERPNext Customer automatically.
- Matters with a team; a Matter holds several Court Cases; each case has Hearings and Deadlines.
- Per-matter access: Legal Admin and System Manager see everything; others see matters they own or are a team member of.
- Deadline engine: rules per jurisdiction (Gregorian or Hijri, days/months/years, weekend and holiday roll, judicial
  recess). The result always shows its working. Egypt is the default jurisdiction.
- **Review gate:** the Egyptian rules are drafts marked "Not reviewed". A deadline from a not-reviewed rule can be
  proposed but not confirmed until a user with the `Legal Rules Reviewer` role marks the rule "Reviewed".
- Time (ERPNext Timesheet with a Legal Matter column), fee agreements, expenses, and one-click draft Sales Invoice
  from unbilled time and billable expenses; Matter Profitability report (per matter or per lawyer).
- Client trust accounts: one liability account per client under "Client Trust Funds", optional bank account, deposits,
  withdrawals and transfers to fees posted as Journal Entries; a withdrawal above the balance is rejected and a
  posted transaction can never be changed or posted twice.
- Access log (who opened which matter, case, party, trust record) and a JSON export of a whole matter.
- Hijri date shown beside the Gregorian date on hearings and deadlines. Arabic translation included.

## WhatsApp (0.2.0)
Legal Settings > WhatsApp Mode: **Click-to-chat** (default; a button opens WhatsApp with a ready message and you press
send) or **Cloud API** (sends by itself; needs a Meta WhatsApp Business account, an approved template with one text
parameter, the phone number ID and an access token). Automatic messages go only to clients marked as having agreed
(Legal Party > WhatsApp opt-in). The optional day-before-hearing reminder is off by default.

## Najiz and the tax authority
No connection. Court Case has manual Najiz Reference / Link fields and Sales Invoice a manual Tax Authority Reference.

## Not included (on purpose)
No Najiz or tax-authority connection (manual fields only), no AI legal advice, no conflict-of-interest
check yet (phase 2), no invoice button for fixed/retainer/success-fee agreements yet.

## Install
```
bench get-app <repo-url>   # the folder under apps/ must be named ledgerx_legal
bench --site SITE install-app ledgerx_legal
bench --site SITE migrate
bench --site SITE execute ledgerx_legal.install.load_demo   # optional demo data
```

## Tests
`python3 -m pytest ledgerx_legal/tests -q` (pure Python; needs `hijridate`).
Design and plan: `docs/superpowers/` in the `ledgerx` repository.
