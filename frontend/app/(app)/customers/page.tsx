"use client";
import { FormEvent, useCallback, useEffect, useState } from "react";
import { api, dateTime } from "@/lib/api";
import { useUser } from "@/lib/auth";
import { Badge, Button, Card, Field, inputCls, Message, Pager, Table, Td } from "@/components/ui";
import { Customer, isStaff, Page } from "@/lib/types";

export default function CustomersPage() {
  const user = useUser();
  const [data, setData] = useState<Page<Customer>>({ items: [], total: 0, page: 1, page_size: 10 });
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);
  const [form, setForm] = useState({ full_name: "", email: "", phone: "" });
  const [error, setError] = useState("");
  const [ok, setOk] = useState("");

  const load = useCallback(() => {
    const q = new URLSearchParams({ page: String(page), page_size: "10" });
    if (search) q.set("search", search);
    if (status) q.set("status", status);
    api<Page<Customer>>(`/customers?${q}`).then(setData).catch((e) => setError(e.message));
  }, [page, search, status]);

  useEffect(() => { if (isStaff(user)) load(); }, [load, user]);

  async function create(e: FormEvent) {
    e.preventDefault();
    setError(""); setOk("");
    try {
      await api("/customers", { method: "POST", json: { ...form, phone: form.phone || null } });
      setOk("Customer created"); setForm({ full_name: "", email: "", phone: "" }); load();
    } catch (err: any) { setError(err.message); }
  }

  async function changeStatus(id: number, newStatus: string) {
    setError("");
    try { await api(`/customers/${id}`, { method: "PATCH", json: { status: newStatus } }); load(); }
    catch (err: any) { setError(err.message); }
  }

  if (!isStaff(user)) return <p>Only staff can manage customers.</p>;

  return (
    <>
      <h1 className="text-2xl font-bold text-blue-900">Customers</h1>
      <Card title="New customer">
        <form onSubmit={create} className="grid gap-3 sm:grid-cols-4">
          <Field label="Full name"><input className={inputCls} value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} required /></Field>
          <Field label="Email"><input type="email" className={inputCls} value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} required /></Field>
          <Field label="Phone"><input className={inputCls} value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} /></Field>
          <div className="flex items-end"><Button type="submit">Create</Button></div>
        </form>
      </Card>
      <Message error={error} ok={ok} />
      <Card>
        <div className="mb-3 grid gap-3 sm:flex">
          <input className={inputCls + " min-w-0 sm:max-w-xs"} placeholder="Search name, email, phone" value={search} onChange={(e) => { setSearch(e.target.value); setPage(1); }} />
          <select className={inputCls + " min-w-0 sm:max-w-[160px]"} value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }}>
            <option value="">All statuses</option><option>active</option><option>inactive</option><option>blocked</option>
          </select>
        </div>
        <Table head={["ID", "Name", "Email", "Phone", "Status", "Created", "Change status"]}>
          {data.items.map((c) => (
            <tr key={c.id}>
              <Td>{c.id}</Td><Td>{c.full_name}</Td><Td>{c.email}</Td><Td>{c.phone ?? "-"}</Td><Td><Badge text={c.status} /></Td><Td>{dateTime(c.created_at)}</Td>
              <Td>
                <select className="rounded border px-2 py-1 text-xs" value={c.status} onChange={(e) => changeStatus(c.id, e.target.value)}>
                  <option>active</option><option>inactive</option><option>blocked</option>
                </select>
              </Td>
            </tr>
          ))}
        </Table>
        <Pager page={page} total={data.total} pageSize={10} onChange={setPage} />
      </Card>
    </>
  );
}
