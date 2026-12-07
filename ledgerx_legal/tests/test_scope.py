from ledgerx_legal.utils import scope


def test_admin_sees_all():
	assert scope.visible_matters_sql("a@x.com", ["Legal Admin"]) == ""
	assert scope.visible_matters_sql("Administrator", []) == ""
	assert scope.condition_for("Court Case", "a@x.com", ["System Manager"]) == ""


def test_member_condition_mentions_team_and_owner():
	sql = scope.visible_matters_sql("l@x.com", ["Legal Lawyer"])
	assert "`owner` = 'l@x.com'" in sql and "tabLegal Matter Team" in sql and "`user` = 'l@x.com'" in sql


def test_solo_creator_keeps_access():
	assert "`owner` = 'solo@x.com'" in scope.condition_for("Legal Hearing", "solo@x.com", ["Legal Lawyer"])


def test_user_is_escaped():
	sql = scope.visible_matters_sql("o'brien@x.com", ["Legal Lawyer"])
	assert "o\\'brien@x.com" in sql and "o'brien" not in sql.replace("o\\'brien", "")


def test_child_doctypes_filter_through_matter():
	assert scope.condition_for("Court Case", "l@x.com", []).startswith("`tabCourt Case`.`matter` in (")
