def test_register_and_login(client):
    r = client.post("/api/v1/auth/register", json={"full_name": "Das", "email": "das@example.com", "password": "Password123"})
    assert r.status_code == 201 and r.json()["role"] == "customer"
    r = client.post("/api/v1/auth/login", data={"username": "das@example.com", "password": "Password123"})
    assert r.status_code == 200 and "access_token" in r.json()


def test_duplicate_registration(client):
    body = {"full_name": "Das", "email": "das@example.com", "password": "Password123"}
    client.post("/api/v1/auth/register", json=body)
    assert client.post("/api/v1/auth/register", json=body).status_code == 409


def test_short_password_rejected(client):
    r = client.post("/api/v1/auth/register", json={"full_name": "Das", "email": "a@example.com", "password": "123"})
    assert r.status_code == 422


def test_wrong_password(client, make_customer):
    client.post("/api/v1/auth/register", json={"full_name": "Das", "email": "das@example.com", "password": "Password123"})
    r = client.post("/api/v1/auth/login", data={"username": "das@example.com", "password": "wrong-password"})
    assert r.status_code == 401


def test_no_token_is_401(client):
    assert client.get("/api/v1/accounts").status_code == 401
    assert client.get("/api/v1/auth/me", headers={"Authorization": "Bearer garbage"}).status_code == 401


def test_logout_revokes_token(client, make_customer):
    headers, _ = make_customer()
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 200
    assert client.post("/api/v1/auth/logout", headers=headers).status_code == 204
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401


def test_customer_cannot_use_admin_endpoints(client, make_customer):
    headers, _ = make_customer()
    assert client.get("/api/v1/admin/stats", headers=headers).status_code == 403
    assert client.get("/api/v1/customers", headers=headers).status_code == 403


def test_login_events_are_audited(client, admin_headers):
    client.post("/api/v1/auth/login", data={"username": "admin@ibank.com", "password": "bad-password"})
    logs = client.get("/api/v1/admin/audit-logs", headers=admin_headers).json()["items"]
    actions = [l["action"] for l in logs]
    assert "login_failed" in actions and "login_success" in actions


def test_deactivated_user_cannot_login(client, admin_headers, make_customer):
    headers, _ = make_customer()
    me = client.get("/api/v1/auth/me", headers=headers).json()
    client.patch(f"/api/v1/admin/users/{me['id']}/active", json={"is_active": False}, headers=admin_headers)
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401
