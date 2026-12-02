def bal(client, headers, acc_id):
    return float(client.get(f"/api/v1/accounts/{acc_id}", headers=headers).json()["balance"])


def test_transfer_success(client, admin_headers, make_customer, make_account):
    h, cid = make_customer()
    _, cid2 = make_customer()
    a, b = make_account(cid, funds="500"), make_account(cid2)
    r = client.post("/api/v1/transfers", json={"from_account_number": a["account_number"],
                                               "to_account_number": b["account_number"], "amount": "120.25"}, headers=h)
    assert r.status_code == 201 and float(r.json()["sender_balance_after"]) == 379.75
    assert bal(client, admin_headers, a["id"]) == 379.75 and bal(client, admin_headers, b["id"]) == 120.25
    # both sides have a history record
    types = {t["transaction_type"] for t in client.get("/api/v1/transactions", headers=admin_headers).json()["items"]}
    assert {"transfer_out", "transfer_in"} <= types


def test_transfer_insufficient_changes_nothing(client, admin_headers, make_customer, make_account):
    h, cid = make_customer()
    _, cid2 = make_customer()
    a, b = make_account(cid, funds="50"), make_account(cid2, funds="10")
    r = client.post("/api/v1/transfers", json={"from_account_number": a["account_number"],
                                               "to_account_number": b["account_number"], "amount": "50.01"}, headers=h)
    assert r.status_code == 400
    assert bal(client, admin_headers, a["id"]) == 50 and bal(client, admin_headers, b["id"]) == 10


def test_transfer_validation(client, make_customer, make_account):
    h, cid = make_customer()
    a = make_account(cid, funds="50")
    n = a["account_number"]
    assert client.post("/api/v1/transfers", json={"from_account_number": n, "to_account_number": n, "amount": "5"}, headers=h).status_code == 400
    assert client.post("/api/v1/transfers", json={"from_account_number": n, "to_account_number": "999999999999", "amount": "5"}, headers=h).status_code == 404


def test_cannot_transfer_to_blocked_account(client, admin_headers, make_customer, make_account):
    h, cid = make_customer()
    _, cid2 = make_customer()
    a, b = make_account(cid, funds="50"), make_account(cid2)
    client.patch(f"/api/v1/accounts/{b['id']}/status", json={"status": "blocked"}, headers=admin_headers)
    r = client.post("/api/v1/transfers", json={"from_account_number": a["account_number"],
                                               "to_account_number": b["account_number"], "amount": "5"}, headers=h)
    assert r.status_code == 400 and bal(client, admin_headers, a["id"]) == 50


def test_cannot_transfer_from_someone_elses_account(client, make_customer, make_account):
    _, cid = make_customer()
    h2, cid2 = make_customer()
    a, b = make_account(cid, funds="50"), make_account(cid2)
    r = client.post("/api/v1/transfers", json={"from_account_number": a["account_number"],
                                               "to_account_number": b["account_number"], "amount": "5"}, headers=h2)
    assert r.status_code == 403


def test_duplicate_transfer_request_runs_once(client, admin_headers, make_customer, make_account):
    h, cid = make_customer()
    _, cid2 = make_customer()
    a, b = make_account(cid, funds="100"), make_account(cid2)
    body = {"from_account_number": a["account_number"], "to_account_number": b["account_number"], "amount": "30"}
    hh = {**h, "Idempotency-Key": "transfer-1"}
    r1, r2 = client.post("/api/v1/transfers", json=body, headers=hh), client.post("/api/v1/transfers", json=body, headers=hh)
    assert r1.json()["reference"] == r2.json()["reference"]
    assert bal(client, admin_headers, a["id"]) == 70 and bal(client, admin_headers, b["id"]) == 30
