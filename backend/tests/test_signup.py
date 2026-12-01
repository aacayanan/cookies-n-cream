"""Tests for the retired /api/signup endpoint (DEC-003).

Open signup was replaced by the invitation flow; the route stays so stale
clients get a clean 410 rather than a 404, and no database work happens.
"""


def test_signup_returns_410(client, fake_db):
    response = client.post(
        "/api/signup",
        json={
            "full_name": "Jane Doe",
            "email": "jane@example.com",
            "password": "super-secret-1",
        },
    )

    assert response.status_code == 410
    body = response.get_json()
    assert "invitation" in body["error"].lower()

    # Retirement must be airtight: no user or profile is ever created.
    assert fake_db["transaction_executes"] == []
    assert fake_db["query_calls"] == []


def test_signup_returns_410_regardless_of_payload(client):
    for payload in ([], "str", {}, None):
        response = client.post("/api/signup", json=payload)

        assert response.status_code == 410
