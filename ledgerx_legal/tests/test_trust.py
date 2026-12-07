import ast
import os

import pytest

from ledgerx_legal.engine.trust import balance_of, check_deposit, check_fee_transfer, check_withdrawal

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_withdrawal_over_balance_rejected():
	with pytest.raises(ValueError):
		check_withdrawal(100.0, 100.01)


def test_withdrawal_exact_balance_allowed():
	check_withdrawal(100.0, 100.0)
	check_withdrawal(0.1 + 0.2, 0.3)  # float noise must not block an exact withdrawal


@pytest.mark.parametrize("amount", [0, -5, 0.004])
def test_zero_and_negative_amounts_rejected(amount):
	for fn in (lambda a: check_withdrawal(100.0, a), check_deposit, lambda a: check_fee_transfer(100.0, a, 100.0)):
		with pytest.raises(ValueError):
			fn(amount)


def test_fee_transfer_over_invoice_rejected():
	with pytest.raises(ValueError):
		check_fee_transfer(500.0, 300.0, 250.0)
	check_fee_transfer(500.0, 250.0, 250.0)


def test_fee_transfer_over_balance_rejected():
	with pytest.raises(ValueError):
		check_fee_transfer(100.0, 150.0, 500.0)


def test_balance_is_deposits_minus_withdrawals_and_transfers():
	rows = [("Deposit", 1000.0), ("Withdrawal", 200.0), ("Transfer to fees", 300.5)]
	assert balance_of(rows) == 499.5


def _api():
	tree = ast.parse(open(os.path.join(PKG, "api.py"), encoding="utf-8").read())
	return next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "post_trust_transaction")


def test_post_is_post_checked_and_locked():
	fn = _api()
	assert "POST" in ast.unparse(fn.decorator_list[0])
	body = ast.unparse(fn)
	assert "check_permission" in body and "only_for" in body


def test_posting_twice_is_impossible():
	body = ast.unparse(_api())
	assert "need_status" in body and "'Draft'" in body or '"Draft"' in body
	assert "for_update" in body  # balance is re-read after locking the trust account
