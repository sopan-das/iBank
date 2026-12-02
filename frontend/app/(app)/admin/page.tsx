"use client";
import { FormEvent, useCallback, useEffect, useState } from "react";
import { api, dateTime, download, money } from "@/lib/api";
import { useUser } from "@/lib/auth";
import { Button, Card, Field, inputCls, Message, Table, Td } from "@/components/ui";

export default function AdminPage() {
  const user = useUser();
  const [employees, setEmployees] = useState<any[]>([]);
  const [logs, setLogs] = useState<any[]>([]);
  const [summary, setSummary] = useState<any>(null);
  const [period, setPeriod] = useState("daily");
  const [recon, setRecon] = useState<any>(null);
  const [form, setForm] = useState({ full_name: "", email: "", password: "", position: "Teller" });
  const [error, setError] = useState("");
  const [ok, setOk] = useState("");

  const load = useCallback(() => {
    api("/admin/employees").then(setEmployees).catch((e) => setError(e.message));
    api("/admin/audit-logs?page_size=30").then((p) => setLogs(p.items)).catch(() => {});
  }, []);
  useEffect(() => { if (user.role === "admin") load(); }, [load, user.role]);
  useEffect(() => { api(`/reports/summary?period=${period}`).then(setSummary).catch(() => {}); }, [period]);

  async function addEmployee(e: FormEvent) {
    e.preventDefault();
    setError(""); setOk("");
    try { await api("/admin/employees", { method: "POST", json: form }); setOk("Employee created"); setForm({ ...form, full_name: "", email: "", password: "" }); load(); }
    catch (err: any) { setError(err.message); }
  }

  if (user.role !== "admin") return <p>Admins only.</p>;

  return (
    <>
      <h1 className="text-2xl font-bold text-blue-900">Administration</h1>
      <Message error={error} ok={ok} />
      <Card title="Transaction summary">
        <div className="mb-3 flex flex-wrap items-center gap-3">
          <select className={inputCls + " max-w-[160px]"} value={period} onChange={(e) => setPeriod(e.target.value)}><option>daily</option><option>weekly</option><option>monthly</option></select>
          <Button onClick={() => download("/reports/transactions.csv", "transactions.csv").catch((e) => setError(e.message))} className="bg-slate-700 hover:bg-slate-800">Export CSV</Button>
        </div>
        <Table head={["Type", "Count", "Total"]}>
          {summary?.rows.map((r: any) => <tr key={r.type}><Td>{r.type}</Td><Td>{r.count}</Td><Td>{money(r.total)}</Td></tr>)}
        </Table>
      </Card>
      <Card title="Ledger check">
        <Button onClick={() => api("/admin/reconcile").then(setRecon).catch((e) => setError(e.message))}>Run reconciliation</Button>
        {recon && <p className={`mt-3 text-sm ${recon.ok ? "text-green-700" : "text-red-700"}`}>{recon.ok ? "All balances match the ledger. All entries balance." : JSON.stringify(recon)}</p>}
      </Card>
      <Card title="Employees">
        <form onSubmit={addEmployee} className="mb-4 grid gap-3 sm:grid-cols-5">
          <Field label="Name"><input className={inputCls} value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} required /></Field>
          <Field label="Email"><input type="email" className={inputCls} value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} required /></Field>
          <Field label="Password"><input type="password" className={inputCls} value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} required minLength={8} /></Field>
          <Field label="Position"><input className={inputCls} value={form.position} onChange={(e) => setForm({ ...form, position: e.target.value })} required /></Field>
          <div className="flex items-end"><Button type="submit">Add</Button></div>
        </form>
        <Table head={["ID", "Name", "Position", "Created"]}>
          {employees.map((e) => <tr key={e.id}><Td>{e.id}</Td><Td>{e.full_name}</Td><Td>{e.position}</Td><Td>{dateTime(e.created_at)}</Td></tr>)}
        </Table>
      </Card>
      <Card title="Audit log (latest 30)">
        <Table head={["Time", "User", "Action", "Details"]}>
          {logs.map((l) => <tr key={l.id}><Td>{dateTime(l.created_at)}</Td><Td>{l.user_id ?? "-"}</Td><Td>{l.action}</Td><Td>{l.details}</Td></tr>)}
        </Table>
      </Card>
    </>
  );
}
