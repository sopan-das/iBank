"use client";
import { FormEvent, useCallback, useEffect, useState } from "react";
import { api, dateTime, download, money } from "@/lib/api";
import { useUser } from "@/lib/auth";
import { Badge, Button, Card, Field, inputCls, Message, Pager, Table, Td } from "@/components/ui";
import { isStaff, Page } from "@/lib/types";

interface Invoice { id: number; invoice_number: string; description: string; amount: string; status: string; created_at: string }

export default function InvoicesPage() {
  const user = useUser();
  const [data, setData] = useState<Page<Invoice>>({ items: [], total: 0, page: 1, page_size: 10 });
  const [page, setPage] = useState(1);
  const [form, setForm] = useState({ account_number: "", description: "", amount: "" });
  const [error, setError] = useState("");
  const [ok, setOk] = useState("");

  const load = useCallback(() => { api<Page<Invoice>>(`/invoices?page=${page}&page_size=10`).then(setData).catch((e) => setError(e.message)); }, [page]);
  useEffect(() => { load(); }, [load]);

  async function charge(e: FormEvent) {
    e.preventDefault();
    setError(""); setOk("");
    try { const i = await api("/invoices", { method: "POST", json: form }); setOk(`Invoice ${i.invoice_number} created`); setForm({ ...form, amount: "", description: "" }); load(); }
    catch (err: any) { setError(err.message); }
  }

  return (
    <>
      <h1 className="text-2xl font-bold text-blue-900">Invoices (fees and service charges)</h1>
      {isStaff(user) && (
        <Card title="Charge a service fee">
          <form onSubmit={charge} className="grid gap-3 sm:grid-cols-4">
            <Field label="Account number"><input className={inputCls} value={form.account_number} onChange={(e) => setForm({ ...form, account_number: e.target.value })} required /></Field>
            <Field label="Description"><input className={inputCls} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} required minLength={3} /></Field>
            <Field label="Amount"><input className={inputCls} inputMode="decimal" value={form.amount} onChange={(e) => setForm({ ...form, amount: e.target.value })} required /></Field>
            <div className="flex items-end"><Button type="submit">Charge</Button></div>
          </form>
        </Card>
      )}
      <Message error={error} ok={ok} />
      <Card>
        <Table head={["Invoice", "Date", "Description", "Amount", "Status", ""]}>
          {data.items.map((i) => (
            <tr key={i.id}>
              <Td>{i.invoice_number}</Td><Td>{dateTime(i.created_at)}</Td><Td>{i.description}</Td><Td>{money(i.amount)}</Td><Td><Badge text={i.status === "paid" ? "active" : "blocked"} /> {i.status}</Td>
              <Td><button className="text-blue-700 underline" onClick={() => download(`/invoices/${i.id}/pdf`, `${i.invoice_number}.pdf`).catch((e) => setError(e.message))}>PDF</button></Td>
            </tr>
          ))}
        </Table>
        <Pager page={page} total={data.total} pageSize={10} onChange={setPage} />
      </Card>
    </>
  );
}
