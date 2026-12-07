"""Client trust money rules (pure). Amounts are compared in whole cents so float noise never blocks or allows a payment."""

DEPOSIT, WITHDRAWAL, FEE_TRANSFER = "Deposit", "Withdrawal", "Transfer to fees"


def _cents(x):
	return round(float(x) * 100)


def _positive(amount):
	if _cents(amount) <= 0:
		raise ValueError("The amount must be above zero")


def check_deposit(amount):
	_positive(amount)


def check_withdrawal(balance, amount):
	_positive(amount)
	if _cents(amount) > _cents(balance):
		raise ValueError("The withdrawal is more than the client's trust balance")


def check_fee_transfer(balance, amount, invoice_outstanding):
	check_withdrawal(balance, amount)
	if _cents(amount) > _cents(invoice_outstanding):
		raise ValueError("The transfer is more than the amount still due on the invoice")


def balance_of(rows):
	"""rows: [(kind, amount)] of POSTED transactions."""
	total = 0
	for kind, amount in rows:
		total += _cents(amount) if kind == DEPOSIT else -_cents(amount)
	return total / 100
