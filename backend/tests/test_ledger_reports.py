import pytest
from sqlalchemy import select

from app.models.transaction import Transaction
from tests.conftest import IS_POSTGRES


def bal(client, headers, acc_id):
    return float(client.get(f"/api/v1/accounts/{acc_id}", headers=headers).json()["balance"])


def test_books_reconcile_after_activity(client, admin_headers, make_customer, make_account):
    h, cid = make_customer()
    _, cid2 = make_customer()
    a, b = make_account(cid, funds="300"), make_account(cid2, funds="50")
    client.post("/api/v1/transfers", json={"from_account_number": a["account_number"], "to_account_number": b["account_number"], "amount": "75"}, headers=h)
    client.post("/api/v1/withdrawals", json={"account_number": b["account_number"], "amount": "20"}, headers=admin_headers)
    r = client.get("/api/v1/admin/reconcile", headers=admin_headers).json()
    assert r["ok"] is True


def test_reversal_of_deposit(client, admin_headers, make_customer, make_account):
    _, cid = make_customer()
    acc = make_account(cid)
    tx = client.post("/api/v1/deposits", json={"account_number": acc["account_number"], "amount": "100"}, headers=admin_headers).json()
    r = client.post(f"/api/v1/transactions/{tx['id']}/reverse", json={"reason": "entered by mistake"}, headers=admin_headers)
    assert r.status_code == 201 and r.json()[0]["transaction_type"] == "reversal"
    assert bal(client, admin_headers, acc["id"]) == 0
    # cannot reverse twice, and the original is still in the history
    assert client.post(f"/api/v1/transactions/{tx['id']}/reverse", json={"reason": "again please"}, headers=admin_headers).status_code == 400
    assert client.get(f"/api/v1/transactions/{tx['id']}", headers=admin_headers).status_code == 200
    assert client.get("/api/v1/admin/reconcile", headers=admin_headers).json()["ok"] is True


def test_reversal_of_transfer_restores_both(client, admin_headers, make_customer, make_account):
    h, cid = make_customer()
    _, cid2 = make_customer()
    a, b = make_account(cid, funds="100"), make_account(cid2)
    client.post("/api/v1/transfers", json={"from_account_number": a["account_number"], "to_account_number": b["account_number"], "amount": "40"}, headers=h)
    out = [t for t in client.get("/api/v1/transactions", headers=admin_headers).json()["items"] if t["transaction_type"] == "transfer_out"][0]
    assert client.post(f"/api/v1/transactions/{out['id']}/reverse", json={"reason": "wrong receiver"}, headers=admin_headers).status_code == 201
    assert bal(client, admin_headers, a["id"]) == 100 and bal(client, admin_headers, b["id"]) == 0


def test_reversal_blocked_if_money_already_spent(client, admin_headers, make_customer, make_account):
    _, cid = make_customer()
    acc = make_account(cid)
    tx = client.post("/api/v1/deposits", json={"account_number": acc["account_number"], "amount": "100"}, headers=admin_headers).json()
    client.post("/api/v1/withdrawals", json={"account_number": acc["account_number"], "amount": "90"}, headers=admin_headers)
    r = client.post(f"/api/v1/transactions/{tx['id']}/reverse", json={"reason": "mistake"}, headers=admin_headers)
    assert r.status_code == 400 and bal(client, admin_headers, acc["id"]) == 10


def test_customer_cannot_reverse(client, make_customer, make_account):
    h, cid = make_customer()
    acc = make_account(cid, funds="10")
    assert client.post("/api/v1/transactions/1/reverse", json={"reason": "please"}, headers=h).status_code == 403


def test_financial_records_are_immutable(session_factory, client, admin_headers, make_customer, make_account):
    _, cid = make_customer()
    make_account(cid, funds="10")
    with session_factory() as db:
        tx = db.scalar(select(Transaction))
        tx.amount = 999
        with pytest.raises(ValueError):
            db.commit()
        db.rollback()
        with pytest.raises(ValueError):
            db.delete(tx)
            db.commit()


def test_statement_json_and_pdf(client, make_customer, make_account):
    h, cid = make_customer()
    acc = make_account(cid, funds="200")
    client.post("/api/v1/withdrawals", json={"account_number": acc["account_number"], "amount": "50"}, headers=h)
    s = client.get(f"/api/v1/accounts/{acc['id']}/statement", headers=h).json()
    assert float(s["opening_balance"]) == 0 and float(s["total_credits"]) == 200
    assert float(s["total_debits"]) == 50 and float(s["closing_balance"]) == 150 and len(s["items"]) == 2
    pdf = client.get(f"/api/v1/accounts/{acc['id']}/statement?format=pdf", headers=h)
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")


def test_receipt_pdf_and_access(client, make_customer, make_account):
    h1, c1 = make_customer()
    h2, _ = make_customer()
    acc = make_account(c1, funds="20")
    tx_id = client.get("/api/v1/transactions", headers=h1).json()["items"][0]["id"]
    assert client.get(f"/api/v1/transactions/{tx_id}/receipt", headers=h1).content.startswith(b"%PDF")
    assert client.get(f"/api/v1/transactions/{tx_id}/receipt", headers=h2).status_code == 404


def test_transaction_filters(client, admin_headers, make_customer, make_account):
    _, cid = make_customer()
    acc = make_account(cid, funds="100")
    client.post("/api/v1/withdrawals", json={"account_number": acc["account_number"], "amount": "10", "description": "rent payment"}, headers=admin_headers)
    base = "/api/v1/transactions"
    assert client.get(f"{base}?type=withdrawal", headers=admin_headers).json()["total"] == 1
    assert client.get(f"{base}?q=rent", headers=admin_headers).json()["total"] == 1
    assert client.get(f"{base}?account_id={acc['id']}&date_from=2000-01-01", headers=admin_headers).json()["total"] == 2
    assert client.get(f"{base}?date_to=2000-01-01", headers=admin_headers).json()["total"] == 0


def test_fee_invoice_flow(client, admin_headers, make_customer, make_account):
    h, cid = make_customer()
    acc = make_account(cid, funds="100")
    r = client.post("/api/v1/invoices", json={"account_number": acc["account_number"], "description": "Monthly service charge", "amount": "5.50"}, headers=admin_headers)
    assert r.status_code == 201
    assert bal(client, admin_headers, acc["id"]) == 94.5
    assert client.get("/api/v1/invoices", headers=h).json()["total"] == 1
    assert client.get(f"/api/v1/invoices/{r.json()['id']}/pdf", headers=h).content.startswith(b"%PDF")
    assert client.post("/api/v1/invoices", json={"account_number": acc["account_number"], "description": "fee", "amount": "1"}, headers=h).status_code == 403
    assert client.get("/api/v1/admin/reconcile", headers=admin_headers).json()["ok"] is True


def test_summary_csv_and_stats(client, admin_headers, make_customer, make_account):
    _, cid = make_customer()
    make_account(cid, funds="100")
    s = client.get("/api/v1/reports/summary?period=weekly", headers=admin_headers).json()
    assert s["rows"][0]["type"] == "deposit" and s["rows"][0]["count"] == 1
    csv = client.get("/api/v1/reports/transactions.csv", headers=admin_headers)
    assert csv.status_code == 200 and "reference" in csv.text and "deposit" in csv.text
    assert client.get("/api/v1/admin/stats", headers=admin_headers).json()["accounts"] == 1


def test_employee_management(client, admin_headers):
    r = client.post("/api/v1/admin/employees", json={"full_name": "Teller One", "email": "teller@ibank.com", "password": "Password123", "position": "Teller"}, headers=admin_headers)
    assert r.status_code == 201
    emp = client.post("/api/v1/auth/login", data={"username": "teller@ibank.com", "password": "Password123"}).json()
    emp_headers = {"Authorization": f"Bearer {emp['access_token']}"}
    assert client.get("/api/v1/customers", headers=emp_headers).status_code == 200      # staff can list customers
    assert client.get("/api/v1/admin/audit-logs", headers=emp_headers).status_code == 403  # but not admin pages


@pytest.mark.skipif(not IS_POSTGRES, reason="Row locking needs a real PostgreSQL database (set TEST_DATABASE_URL)")
def test_concurrent_withdrawals_never_overdraw(client, make_customer, make_account):
    """20 requests at the same moment try to withdraw 10 each from a balance of 100."""
    from concurrent.futures import ThreadPoolExecutor
    h, cid = make_customer()
    acc = make_account(cid, funds="100")
    body = {"account_number": acc["account_number"], "amount": "10"}
    with ThreadPoolExecutor(max_workers=20) as pool:
        codes = list(pool.map(lambda _: client.post("/api/v1/withdrawals", json=body, headers=h).status_code, range(20)))
    assert codes.count(201) == 10 and codes.count(400) == 10
    assert float(client.get(f"/api/v1/accounts/{acc['id']}", headers=h).json()["balance"]) == 0
