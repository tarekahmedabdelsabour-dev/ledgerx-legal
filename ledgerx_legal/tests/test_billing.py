import ast
import os

import pytest

from ledgerx_legal.engine.billing import price_hours

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_price_hours_rounds_to_two_places():
	assert price_hours([(1.5, 200.0), (0.25, 333.33)]) == 383.33


def test_matter_with_no_billable_rows_raises():
	with pytest.raises(ValueError):
		price_hours([])


def test_negative_or_zero_hours_rejected():
	for bad in ([(0, 100.0)], [(-1, 100.0)], [(1, -5.0)]):
		with pytest.raises(ValueError):
			price_hours(bad)


def test_invoice_matter_time_is_post_checked_and_locked():
	tree = ast.parse(open(os.path.join(PKG, "api.py"), encoding="utf-8").read())
	fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "invoice_matter_time")
	assert "POST" in ast.unparse(fn.decorator_list[0])
	body = ast.unparse(fn)
	assert "need_status" in body and ("check_permission" in body or "has_permission" in body)
	assert "price_hours" in body
