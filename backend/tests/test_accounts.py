def test_open_account_and_unique_numbers(client, make_customer, make_account):
    _, cid = make_customer()
    a, b = make_account(cid), make_account(cid, account_type="current")
    assert a["account_number"] != b["account_number"]
    assert len(a["account_number"]) == 12 and a["balance"] in ("0.00", "0")


def test_customer_opens_own_account(client, make_customer):
    headers, cid = make_customer()
    r = client.post("/api/v1/accounts", json={"account_type": "savings"}, headers=headers)
    assert r.status_code == 201 and r.json()["customer_id"] == cid


def test_invalid_type_and_missing_customer(client, admin_headers):
    assert client.post("/api/v1/accounts", json={"customer_id": 1, "account_type": "gold"}, headers=admin_headers).status_code == 422
    assert client.post("/api/v1/accounts", json={"customer_id": 999, "account_type": "savings"}, headers=admin_headers).status_code == 404


def test_customer_cannot_see_other_account(client, make_customer, make_account):
    h1, c1 = make_customer()
    h2, c2 = make_customer()
    acc = make_account(c1)
    assert client.get(f"/api/v1/accounts/{acc['id']}", headers=h1).status_code == 200
    assert client.get(f"/api/v1/accounts/{acc['id']}", headers=h2).status_code == 404
    assert client.get("/api/v1/accounts", headers=h2).json()["total"] == 0


def test_status_change_by_staff_only(client, admin_headers, make_customer, make_account):
    headers, cid = make_customer()
    acc = make_account(cid)
    assert client.patch(f"/api/v1/accounts/{acc['id']}/status", json={"status": "frozen"}, headers=headers).status_code == 403
    r = client.patch(f"/api/v1/accounts/{acc['id']}/status", json={"status": "frozen"}, headers=admin_headers)
    assert r.json()["status"] == "frozen"


def test_blocked_customer_cannot_open_account(client, admin_headers, make_customer):
    _, cid = make_customer()
    client.patch(f"/api/v1/customers/{cid}", json={"status": "blocked"}, headers=admin_headers)
    r = client.post("/api/v1/accounts", json={"customer_id": cid, "account_type": "savings"}, headers=admin_headers)
    assert r.status_code == 400
