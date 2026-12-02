def bal(client, headers, acc_id):
    return client.get(f"/api/v1/accounts/{acc_id}", headers=headers).json()["balance"]


def test_deposit_success(client, admin_headers, make_customer, make_account):
    _, cid = make_customer()
    acc = make_account(cid)
    r = client.post("/api/v1/deposits", json={"account_number": acc["account_number"], "amount": "250.50"}, headers=admin_headers)
    assert r.status_code == 201
    assert r.json()["transaction_type"] == "deposit" and float(r.json()["balance_after"]) == 250.50


def test_deposit_invalid_inputs(client, admin_headers, make_customer, make_account):
    _, cid = make_customer()
    acc = make_account(cid)
    n = acc["account_number"]
    for bad in ("0", "-5", "10.999", "abc"):
        assert client.post("/api/v1/deposits", json={"account_number": n, "amount": bad}, headers=admin_headers).status_code == 422
    assert client.post("/api/v1/deposits", json={"account_number": "999999999999", "amount": "5"}, headers=admin_headers).status_code == 404


def test_deposit_to_inactive_account_fails(client, admin_headers, make_customer, make_account):
    _, cid = make_customer()
    acc = make_account(cid)
    client.patch(f"/api/v1/accounts/{acc['id']}/status", json={"status": "blocked"}, headers=admin_headers)
    r = client.post("/api/v1/deposits", json={"account_number": acc["account_number"], "amount": "5"}, headers=admin_headers)
    assert r.status_code == 400


def test_customer_cannot_deposit_to_other_account(client, make_customer, make_account):
    h1, c1 = make_customer()
    h2, _ = make_customer()
    acc = make_account(c1)
    assert client.post("/api/v1/deposits", json={"account_number": acc["account_number"], "amount": "5"}, headers=h2).status_code == 404


def test_deposit_idempotency_replay(client, admin_headers, make_customer, make_account):
    _, cid = make_customer()
    acc = make_account(cid)
    body = {"account_number": acc["account_number"], "amount": "100"}
    h = {**admin_headers, "Idempotency-Key": "abc-123"}
    first = client.post("/api/v1/deposits", json=body, headers=h).json()
    second = client.post("/api/v1/deposits", json=body, headers=h).json()
    assert first["reference"] == second["reference"]
    assert float(bal(client, admin_headers, acc["id"])) == 100  # money added only once


def test_withdraw_success_and_insufficient(client, make_customer, make_account):
    h, cid = make_customer()
    acc = make_account(cid, funds="100")
    n = acc["account_number"]
    assert client.post("/api/v1/withdrawals", json={"account_number": n, "amount": "40"}, headers=h).status_code == 201
    assert float(bal(client, h, acc["id"])) == 60
    r = client.post("/api/v1/withdrawals", json={"account_number": n, "amount": "60.01"}, headers=h)
    assert r.status_code == 400 and "Insufficient" in r.json()["detail"]
    assert float(bal(client, h, acc["id"])) == 60  # unchanged after failure


def test_withdraw_exact_balance(client, make_customer, make_account):
    h, cid = make_customer()
    acc = make_account(cid, funds="10.10")
    assert client.post("/api/v1/withdrawals", json={"account_number": acc["account_number"], "amount": "10.10"}, headers=h).status_code == 201
    assert float(bal(client, h, acc["id"])) == 0


def test_withdrawal_limits(client, make_customer, make_account):
    h, cid = make_customer()
    acc = make_account(cid, funds="1000000")
    n = acc["account_number"]
    assert client.post("/api/v1/withdrawals", json={"account_number": n, "amount": "50000.01"}, headers=h).status_code == 400
    assert client.post("/api/v1/withdrawals", json={"account_number": n, "amount": "50000"}, headers=h).status_code == 201
    assert client.post("/api/v1/withdrawals", json={"account_number": n, "amount": "50000"}, headers=h).status_code == 201
    r = client.post("/api/v1/withdrawals", json={"account_number": n, "amount": "1"}, headers=h)
    assert r.status_code == 400 and "Daily" in r.json()["detail"]


def test_frozen_account_cannot_withdraw(client, admin_headers, make_customer, make_account):
    h, cid = make_customer()
    acc = make_account(cid, funds="100")
    client.patch(f"/api/v1/accounts/{acc['id']}/status", json={"status": "frozen"}, headers=admin_headers)
    assert client.post("/api/v1/withdrawals", json={"account_number": acc["account_number"], "amount": "5"}, headers=h).status_code == 400


def test_withdraw_requires_login(client):
    assert client.post("/api/v1/withdrawals", json={"account_number": "123456789012", "amount": "5"}).status_code == 401
