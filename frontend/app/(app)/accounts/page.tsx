"use client";
import { FormEvent, useEffect, useState } from "react";
import { api, money } from "@/lib/api";
import { useUser } from "@/lib/auth";
import { Badge, Button, Card, Field, inputCls, Message, Table, Td, useAccounts } from "@/components/ui";
import { Customer, isStaff, Page } from "@/lib/types";

export default function AccountsPage() {
  const user = useUser();
  const staff = isStaff(user);
  const { accounts, reload } = useAccounts();
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [customerId, setCustomerId] = useState("");
  const [type, setType] = useState("savings");
  const [error, setError] = useState("");
  const [ok, setOk] = useState("");

  useEffect(() => {
    if (staff) api<Page<Customer>>("/customers?page_size=100").then((p) => setCustomers(p.items)).catch(() => {});
  }, [staff]);

  async function open(e: FormEvent) {
    e.preventDefault();
    setError(""); setOk("");
    try {
      const a = await api("/accounts", { method: "POST", json: { account_type: type, customer_id: staff ? Number(customerId) : null } });
      setOk(`Account ${a.account_number} opened`); reload();
    } catch (err: any) { setError(err.message); }
  }

  async function setStatus(id: number, status: string) {
    setError("");
    try { await api(`/accounts/${id}/status`, { method: "PATCH", json: { status } }); reload(); }
    catch (err: any) { setError(err.message); }
  }

  return (
    <>
      <h1 className="text-2xl font-bold text-blue-900">Accounts</h1>
      <Card title="Open a new account">
        <form onSubmit={open} className="grid gap-3 sm:grid-cols-4">
          {staff && (
            <Field label="Customer">
              <select className={inputCls} value={customerId} onChange={(e) => setCustomerId(e.target.value)} required>
                <option value="">Select...</option>
                {customers.map((c) => <option key={c.id} value={c.id}>{c.full_name} (#{c.id})</option>)}
              </select>
            </Field>
          )}
          <Field label="Type">
            <select className={inputCls} value={type} onChange={(e) => setType(e.target.value)}><option>savings</option><option>current</option></select>
          </Field>
          <div className="flex items-end"><Button type="submit">Open account</Button></div>
        </form>
      </Card>
      <Message error={error} ok={ok} />
      <Card>
        <Table head={["Account number", "Customer", "Type", "Balance", "Status", ...(staff ? ["Change status"] : [])]}>
          {accounts.map((a) => (
            <tr key={a.id}>
              <Td>{a.account_number}</Td><Td>#{a.customer_id}</Td><Td>{a.account_type}</Td><Td>{money(a.balance)}</Td><Td><Badge text={a.status} /></Td>
              {staff && (
                <Td>
                  <select className="rounded border px-2 py-1 text-xs" value={a.status} onChange={(e) => setStatus(a.id, e.target.value)}>
                    <option>active</option><option>inactive</option><option>frozen</option><option>blocked</option>
                  </select>
                </Td>
              )}
            </tr>
          ))}
        </Table>
      </Card>
    </>
  );
}
