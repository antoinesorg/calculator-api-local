"""Tests for the uniform error contract: validation, HTTP, and unhandled errors."""

import pytest
from fastapi.testclient import TestClient

import server


def assert_uniform(body, code):
    assert set(body) == {"error"}
    assert set(body["error"]) == {"code", "message", "details"}
    assert body["error"]["code"] == code
    assert isinstance(body["error"]["message"], str)


# --- Validation (422) ---


@pytest.mark.parametrize("path", ["/add", "/subtract", "/multiply", "/divide"])
def test_missing_field_is_422_uniform(client, path):
    response = client.post(path, json={"a": 1})
    assert response.status_code == 422
    body = response.json()
    assert_uniform(body, "validation_error")
    assert body["error"]["details"][0]["loc"] == ["body", "b"]
    assert body["error"]["details"][0]["type"] == "missing"


@pytest.mark.parametrize("bad", ["NaN", "Infinity", "-Infinity"])
def test_non_finite_numbers_rejected(client, bad):
    response = client.post(
        "/add", content=f'{{"a": {bad}, "b": 1}}', headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 422
    assert_uniform(response.json(), "validation_error")


def test_non_finite_numbers_rejected_on_calculations(client):
    response = client.post(
        "/calculations",
        content='{"operation": "add", "a": NaN, "b": 1}',
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 422
    assert client.get("/calculations").json() == []


def test_extra_fields_forbidden(client):
    response = client.post("/add", json={"a": 1, "b": 2, "c": 3})
    assert response.status_code == 422
    body = response.json()
    assert_uniform(body, "validation_error")
    assert body["error"]["details"][0]["type"] == "extra_forbidden"


def test_extra_fields_forbidden_on_calculations(client):
    response = client.post("/calculations", json={"operation": "add", "a": 1, "b": 2, "x": 1})
    assert response.status_code == 422


def test_malformed_json_is_422_uniform(client):
    response = client.post(
        "/add", content="{not json", headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 422
    assert_uniform(response.json(), "validation_error")


def test_validation_details_are_json_safe_and_stripped(client):
    response = client.post("/calculations", json={"operation": "add", "a": "x", "b": 1})
    assert response.status_code == 422
    for detail in response.json()["error"]["details"]:
        assert set(detail) == {"loc", "msg", "type"}


def test_invalid_operation_with_other_errors_is_422(client):
    response = client.post("/calculations", json={"operation": "pow", "a": "x", "b": 1})
    assert response.status_code == 422
    assert_uniform(response.json(), "validation_error")


def test_invalid_path_param_is_422(client):
    response = client.get("/calculations/abc")
    assert response.status_code == 422
    assert_uniform(response.json(), "validation_error")


# --- Domain errors (400) ---


def test_unknown_operation_is_400(client):
    response = client.post("/calculations", json={"operation": "pow", "a": 2, "b": 3})
    assert response.status_code == 400
    assert_uniform(response.json(), "unknown_operation")


def test_non_string_operation_is_422(client):
    response = client.post("/calculations", json={"operation": 5, "a": 2, "b": 3})
    assert response.status_code == 422


def test_divide_by_zero_endpoint_is_400(client):
    response = client.post("/divide", json={"a": 1, "b": 0})
    assert response.status_code == 400
    assert_uniform(response.json(), "bad_request")


def test_divide_by_zero_calculation_is_400(client):
    response = client.post("/calculations", json={"operation": "div", "a": 1, "b": 0})
    assert response.status_code == 400
    assert_uniform(response.json(), "bad_request")


# --- HTTP errors (404 / 405) ---


def test_missing_calculation_is_404(client):
    response = client.get("/calculations/999")
    assert response.status_code == 404
    assert_uniform(response.json(), "not_found")


def test_delete_missing_calculation_is_404(client):
    response = client.delete("/calculations/999")
    assert response.status_code == 404
    assert_uniform(response.json(), "not_found")


def test_unknown_route_is_404_uniform(client):
    response = client.get("/nope")
    assert response.status_code == 404
    assert_uniform(response.json(), "not_found")


def test_wrong_method_is_405_uniform(client):
    response = client.get("/add")
    assert response.status_code == 405
    assert_uniform(response.json(), "method_not_allowed")


def test_unmapped_http_status_code(client):
    def teapot():
        raise server.HTTPException(status_code=418, detail="teapot")

    server.app.add_api_route("/_teapot", teapot)
    try:
        response = client.get("/_teapot")
    finally:
        server.app.router.routes.pop()
    assert response.status_code == 418
    assert_uniform(response.json(), "http_418")


# --- Unhandled errors (500) ---


def test_unhandled_exception_is_500_uniform(client, caplog):
    def boom():
        raise RuntimeError("secret internal detail")

    server.app.add_api_route("/_boom", boom)
    try:
        with TestClient(server.app, raise_server_exceptions=False) as raw_client:
            response = raw_client.get("/_boom")
    finally:
        server.app.router.routes.pop()
    assert response.status_code == 500
    body = response.json()
    assert_uniform(body, "internal_error")
    assert body["error"]["details"] is None
    assert "secret" not in response.text
    assert "secret internal detail" in caplog.text


def test_error_response_helper():
    response = server.error_response(400, "x", "msg", {"k": 1})
    assert response.status_code == 400
    assert response.body == b'{"error":{"code":"x","message":"msg","details":{"k":1}}}'


def test_non_string_operation_returns_422(client):
    for value in (123, None):
        response = client.post("/calculations", json={"operation": value, "a": 1, "b": 2})
        assert response.status_code == 422
        assert response.json()["error"]["code"] == "validation_error"


def test_literal_matches_operations():
    from typing import get_args

    from server import OPERATIONS, CalculationCreate

    ann = CalculationCreate.model_fields["operation"].annotation
    assert set(get_args(ann)) == set(OPERATIONS)


def test_overflowing_result_returns_400_and_is_not_stored(client):
    for path in ("/add", "/multiply"):
        response = client.post(path, json={"a": 1e308, "b": 1e308 if path == "/add" else 10})
        assert response.status_code == 400
    response = client.post("/calculations", json={"operation": "add", "a": 1e308, "b": 1e308})
    assert response.status_code == 400
    assert client.get("/calculations").status_code == 200
    assert client.get("/calculations").json() == []
