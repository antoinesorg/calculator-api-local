import math
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import SQLModel, Session, create_engine

import server


# --- Test database and client setup ---

test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)


def get_test_session() -> Iterator[Session]:
    """Yield a session bound to the test engine."""
    with Session(test_engine) as session:
        yield session


@pytest.fixture(name="client")
def client_fixture() -> Iterator[TestClient]:
    """Provide a TestClient with an isolated in-memory database."""
    # Ensure a clean schema for every test run
    SQLModel.metadata.drop_all(test_engine)
    SQLModel.metadata.create_all(test_engine)

    # Ensure the application uses the test engine (and not calculator.db)
    original_engine = server.engine
    server.engine = test_engine

    # Override the application's DB session dependency
    server.app.dependency_overrides[server.get_session] = get_test_session

    with TestClient(server.app) as test_client:
        try:
            yield test_client
        finally:
            server.app.dependency_overrides.pop(server.get_session, None)
            server.engine = original_engine


# --- Calculator endpoint tests (/add, /subtract, /multiply, /divide) ---


@pytest.mark.parametrize(
    "path, a, b, expected",
    [
        ("/add", 1, 2, 3),
        ("/subtract", 5, 2, 3),
        ("/multiply", 3, 4, 12),
        ("/divide", 8, 2, 4),
    ],
)
def test_calculator_endpoints_happy_path(
    client: TestClient, path: str, a: float, b: float, expected: float
) -> None:
    response = client.post(path, json={"a": a, "b": b})

    assert response.status_code == 200
    data = response.json()
    assert "result" in data
    # Use approx to avoid any floating point representation surprises
    assert data["result"] == pytest.approx(expected)


@pytest.mark.parametrize("path", ["/add", "/subtract", "/multiply", "/divide"])
def test_calculator_endpoints_reject_non_finite_operands(client: TestClient, path: str) -> None:
    non_finite_value = float("nan")
    assert not math.isfinite(non_finite_value)

    # httpx2 (used by Starlette's TestClient) rejects NaN payloads when encoding JSON
    # directly, so send a string that Pydantic will coerce to NaN instead.
    response = client.post(path, json={"a": "NaN", "b": 1.0})

    assert response.status_code == 400
    assert response.json() == {
        "detail": "Invalid operands: a and b must be finite numbers",
    }


def test_divide_by_zero_returns_400(client: TestClient) -> None:
    response = client.post("/divide", json={"a": 1.0, "b": 0.0})

    assert response.status_code == 400
    assert response.json() == {"detail": "Cannot divide by zero"}


# --- /calculations CRUD endpoint tests ---


@pytest.mark.parametrize(
    "operation, a, b, expected",
    [
        ("add", 1, 2, 3),
        ("sub", 5, 2, 3),
        ("mul", 3, 4, 12),
        ("div", 8, 2, 4),
    ],
)
def test_create_calculation_for_each_operation(
    client: TestClient, operation: str, a: float, b: float, expected: float
) -> None:
    response = client.post(
        "/calculations",
        json={
            "operation": operation,
            "a": a,
            "b": b,
        },
    )

    assert response.status_code == 201
    data = response.json()

    assert data["operation"] == operation
    assert data["a"] == pytest.approx(a)
    assert data["b"] == pytest.approx(b)
    assert data["result"] == pytest.approx(expected)
    assert isinstance(data["id"], int)
    assert "created_at" in data


def test_create_calculation_unknown_operation_returns_400(client: TestClient) -> None:
    response = client.post(
        "/calculations",
        json={
            "operation": "mod",
            "a": 5,
            "b": 2,
        },
    )

    assert response.status_code == 400
    detail = response.json()["detail"]
    assert "Unknown operation" in detail
    assert "mod" in detail


def test_create_calculation_rejects_non_finite_operands(client: TestClient) -> None:
    non_finite_value = float("inf")
    assert not math.isfinite(non_finite_value)

    response = client.post(
        "/calculations",
        json={
            "operation": "add",
            # As above, send a string that is coerced to an infinite float
            # instead of a raw NaN/inf value that JSON encoding would reject.
            "a": "inf",
            "b": 1.0,
        },
    )

    assert response.status_code == 400
    assert response.json() == {
        "detail": "Invalid operands: a and b must be finite numbers",
    }


def test_create_calculation_division_by_zero_returns_400(client: TestClient) -> None:
    response = client.post(
        "/calculations",
        json={
            "operation": "div",
            "a": 1.0,
            "b": 0.0,
        },
    )

    assert response.status_code == 400
    assert response.json() == {"detail": "Cannot divide by zero"}


def test_list_calculations_returns_created_calculation(client: TestClient) -> None:
    create_response = client.post(
        "/calculations",
        json={
            "operation": "add",
            "a": 1,
            "b": 2,
        },
    )
    assert create_response.status_code == 201
    created = create_response.json()

    list_response = client.get("/calculations")
    assert list_response.status_code == 200

    calculations = list_response.json()
    assert isinstance(calculations, list)
    assert len(calculations) == 1
    assert calculations[0]["id"] == created["id"]


def test_get_calculation_returns_existing_calculation(client: TestClient) -> None:
    create_response = client.post(
        "/calculations",
        json={
            "operation": "mul",
            "a": 3,
            "b": 4,
        },
    )
    assert create_response.status_code == 201
    created = create_response.json()

    get_response = client.get(f"/calculations/{created['id']}")
    assert get_response.status_code == 200
    fetched = get_response.json()

    assert fetched["id"] == created["id"]
    assert fetched["result"] == pytest.approx(created["result"])


def test_get_calculation_non_existent_returns_404(client: TestClient) -> None:
    response = client.get("/calculations/9999")

    assert response.status_code == 404
    assert response.json() == {"detail": "Calculation not found"}


def test_delete_calculation_existing_and_non_existing(client: TestClient) -> None:
    create_response = client.post(
        "/calculations",
        json={
            "operation": "sub",
            "a": 10,
            "b": 3,
        },
    )
    assert create_response.status_code == 201
    calculation_id = create_response.json()["id"]

    # Deleting an existing calculation should succeed
    delete_response = client.delete(f"/calculations/{calculation_id}")
    assert delete_response.status_code == 204

    # Deleting it again should return 404
    delete_again_response = client.delete(f"/calculations/{calculation_id}")
    assert delete_again_response.status_code == 404
    assert delete_again_response.json() == {"detail": "Calculation not found"}
