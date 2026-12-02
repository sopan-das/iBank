"use client";
import { useState } from "react";
import { api, dateTime, download, money } from "@/lib/api";
import { Button, Card, Field, inputCls, Message, Table, Td, useAccounts } from "@/components/ui";
import { Tx } from "@/lib/types";

export default function StatementPage() {
  const { accounts } = useAccounts();
  const [accountId, setAccountId] = useState("");
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [s, setS] = useState<any>(null);
  const [error, setError] = useState("");

  const query = () => { const q = new URLSearchParams(); if (from) q.set("date_from", from); if (to) q.set("date_to", to); return q; };

  async function show() {
    setError("");
    try { setS(await api(`/accounts/${accountId}/statement?${query()}`)); } catch (e: any) { setError(e.message); }
  }
  async function pdf() {
    const q = query(); q.set("format", "pdf");
    try { await download(`/accounts/${accountId}/statement?${q}`, "statement.pdf"); } catch (e: any) { setError(e.message); }
  }

  return (
    <>
      <h1 className="text-2xl font-bold text-blue-900">Account statement</h1>
      <Card>
        <div className="grid gap-3 sm:grid-cols-5">
          <Field label="Account">
            <select className={inputCls} value={accountId} onChange={(e) => setAccountId(e.target.value)}>
              <option value="">Select...</option>
              {accounts.map((a) => <option key={a.id} value={a.id}>{a.account_number}</option>)}
            </select>
          </Field>
          <Field label="From"><input type="date" className={inputCls} value={from} onChange={(e) => setFrom(e.target.value)} /></Field>
          <Field label="To"><input type="date" className={inputCls} value={to} onChange={(e) => setTo(e.target.value)} /></Field>
          <div className="flex items-end gap-2"><Button onClick={show} disabled={!accountId}>Show</Button><Button onClick={pdf} disabled={!accountId} className="bg-slate-700 hover:bg-slate-800">PDF</Button></div>
        </div>
      </Card>
      <Message error={error} />
      {s && (
        <Card title={`${s.account_number} · ${s.customer_name}`}>
          <p className="mb-3 text-sm">Opening {money(s.opening_balance)} · Credits {money(s.total_credits)} · Debits {money(s.total_debits)} · <b>Closing {money(s.closing_balance)}</b></p>
          <Table head={["Date", "Reference", "Type", "Note", "In/Out", "Amount", "Balance"]}>
            {s.items.map((t: Tx) => (
              <tr key={t.id}><Td>{dateTime(t.created_at)}</Td><Td className="font-mono text-xs">{t.reference}</Td><Td>{t.transaction_type}</Td><Td>{t.description ?? ""}</Td><Td>{t.direction}</Td><Td>{money(t.amount)}</Td><Td>{money(t.balance_after)}</Td></tr>
            ))}
          </Table>
        </Card>
      )}
    </>
  );
}
