def new_customer(client, headers, email="ali@example.com", name="Ali Khan"):
    return client.post("/api/v1/customers", json={"full_name": name, "email": email, "phone": "01700000000"},
                       headers=headers)


def test_create_and_get_customer(client, admin_headers):
    r = new_customer(client, admin_headers)
    assert r.status_code == 201
    cid = r.json()["id"]
    assert client.get(f"/api/v1/customers/{cid}", headers=admin_headers).json()["email"] == "ali@example.com"


def test_duplicate_email(client, admin_headers):
    new_customer(client, admin_headers)
    assert new_customer(client, admin_headers).status_code == 409


def test_invalid_email_and_missing_customer(client, admin_headers):
    assert new_customer(client, admin_headers, email="not-an-email").status_code == 422
    assert client.get("/api/v1/customers/9999", headers=admin_headers).status_code == 404


def test_search_filter_and_paging(client, admin_headers):
    new_customer(client, admin_headers, "a@example.com", "Alice")
    new_customer(client, admin_headers, "b@example.com", "Bob")
    r = client.get("/api/v1/customers?search=ali", headers=admin_headers).json()
    assert r["total"] == 1 and r["items"][0]["full_name"] == "Alice"
    r = client.get("/api/v1/customers?page_size=1", headers=admin_headers).json()
    assert len(r["items"]) == 1 and r["total"] == 2


def test_update_and_status(client, admin_headers):
    cid = new_customer(client, admin_headers).json()["id"]
    r = client.patch(f"/api/v1/customers/{cid}", json={"phone": "01800000000", "status": "blocked"}, headers=admin_headers)
    assert r.json()["phone"] == "01800000000" and r.json()["status"] == "blocked"
    assert client.get("/api/v1/customers?status=blocked", headers=admin_headers).json()["total"] == 1


def test_customer_sees_only_self(client, admin_headers, make_customer):
    headers, cid = make_customer()
    other = new_customer(client, admin_headers).json()["id"]
    assert client.get("/api/v1/customers/me", headers=headers).json()["id"] == cid
    assert client.get(f"/api/v1/customers/{other}", headers=headers).status_code == 404
    # customer cannot change their own status
    assert client.patch(f"/api/v1/customers/{cid}", json={"status": "inactive"}, headers=headers).status_code == 403
    assert client.patch(f"/api/v1/customers/{cid}", json={"phone": "123456"}, headers=headers).status_code == 200
