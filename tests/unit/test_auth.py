from backend.auth.security import Employee


def test_owner_identity_is_stable():

    employee = Employee(
        user_id="employee-a",
        department="engineering"
    )

    assert employee.owner_id == "employee-a:engineering"


def test_owner_identity_isolates_users():

    a = Employee(
        user_id="employee-a",
        department="engineering"
    )

    b = Employee(
        user_id="employee-b",
        department="engineering"
    )

    assert a.owner_id != b.owner_id


def test_owner_identity_isolates_departments():

    a = Employee(
        user_id="employee-a",
        department="engineering"
    )

    b = Employee(
        user_id="employee-a",
        department="hr"
    )

    assert a.owner_id != b.owner_id