import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from database import metadata, get_db
from main import app


test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

metadata.create_all(test_engine)


def override_get_db():
    with test_engine.connect() as connection:
        yield connection


app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)


@pytest.fixture(autouse=True)
def clean_database():
    metadata.drop_all(test_engine)
    metadata.create_all(test_engine)

    yield


def create_admin():
    from database import users
    from security.authentication import hash_password

    with test_engine.begin() as connection:
        connection.execute(
            users.insert().values(
                f_name="Test",
                l_name="Admin",
                username="testadmin",
                password=hash_password("StrongPassword123"),
                role="ADMIN",
            )
        )


def login():
    response = client.post(
        "/auth/login",
        json={
            "username": "testadmin",
            "password": "StrongPassword123",
        },
    )

    assert response.status_code == 200

    return {
        "Authorization": (
            "Bearer " + response.json()["access_token"]
        )
    }


def test_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_login_and_current_user():
    create_admin()
    headers = login()

    response = client.get("/auth/me", headers=headers)

    assert response.status_code == 200
    assert response.json()["username"] == "testadmin"


def test_invalid_login():
    create_admin()

    response = client.post(
        "/auth/login",
        json={
            "username": "testadmin",
            "password": "wrong-password",
        },
    )

    assert response.status_code == 401


def test_admin_can_create_product():
    create_admin()
    headers = login()

    response = client.post(
        "/products",
        headers=headers,
        json={"id": 1, "name": "Cement"},
    )

    assert response.status_code == 201


def test_complete_weighment_workflow():
    create_admin()
    headers = login()

    product_response = client.post(
        "/products",
        headers=headers,
        json={"id": 1, "name": "Steel"},
    )
    assert product_response.status_code == 201

    supplier_response = client.post(
        "/suppliers",
        headers=headers,
        json={"id": "SUP001", "name": "ABC Suppliers"},
    )
    assert supplier_response.status_code == 201

    first_response = client.post(
        "/records/first-weight",
        headers=headers,
        json={
            "supplier_id": "SUP001",
            "product_id": 1,
            "tare_weight": 5000,
        },
    )

    assert first_response.status_code == 201

    ticket = first_response.json()["ticket_number"]

    second_response = client.put(
        f"/records/{ticket}/second-weight",
        headers=headers,
        json={"gross_weight": 12000},
    )

    assert second_response.status_code == 200
    assert second_response.json()["net_weight"] == 7000
    assert second_response.json()["status"] == "COMPLETED"


def test_operator_cannot_create_another_user():
    create_admin()

    from database import users
    from security.authentication import hash_password

    with test_engine.begin() as connection:
        connection.execute(
            users.insert().values(
                f_name="Test",
                l_name="Operator",
                username="operator",
                password=hash_password("OperatorPassword123"),
                role="OPERATOR",
            )
        )

    response = client.post(
        "/auth/login",
        json={
            "username": "operator",
            "password": "OperatorPassword123",
        },
    )

    headers = {
        "Authorization": (
            "Bearer " + response.json()["access_token"]
        )
    }

    result = client.post(
        "/users",
        headers=headers,
        json={
            "firstname": "Another",
            "lastname": "User",
            "username": "anotheruser",
            "password": "AnotherPassword123",
            "role": "OPERATOR",
        },
    )

    assert result.status_code == 403
