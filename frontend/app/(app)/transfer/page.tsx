"use client";
import { FormEvent, useState } from "react";
import { api, money } from "@/lib/api";
import { Button, Card, Field, inputCls, Message, useAccounts } from "@/components/ui";

export default function TransferPage() {
  const { accounts, reload } = useAccounts();
  const [form, setForm] = useState({ from_account_number: "", to_account_number: "", amount: "", description: "" });
  const [key, setKey] = useState(() => crypto.randomUUID());
  const [error, setError] = useState("");
  const [ok, setOk] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setError(""); setOk(""); setBusy(true);
    try {
      const r = await api("/transfers", { method: "POST", json: { ...form, description: form.description || null }, idempotencyKey: key });
      setOk(`Transfer complete. Reference ${r.reference}. Your new balance: ${money(r.sender_balance_after)}`);
      setForm({ ...form, to_account_number: "", amount: "", description: "" });
      setKey(crypto.randomUUID());
      reload();
    } catch (err: any) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="max-w-lg space-y-4">
      <h1 className="text-2xl font-bold text-blue-900">Fund transfer</h1>
      <Card>
        <form onSubmit={submit} className="space-y-3">
          <Field label="From account">
            <select className={inputCls} value={form.from_account_number} onChange={(e) => setForm({ ...form, from_account_number: e.target.value })} required>
              <option value="">Select...</option>
              {accounts.map((a) => <option key={a.id} value={a.account_number}>{a.account_number} ({money(a.balance)})</option>)}
            </select>
          </Field>
          <Field label="To account number"><input className={inputCls} value={form.to_account_number} onChange={(e) => setForm({ ...form, to_account_number: e.target.value })} required /></Field>
          <Field label="Amount"><input className={inputCls} inputMode="decimal" placeholder="0.00" value={form.amount} onChange={(e) => setForm({ ...form, amount: e.target.value })} required /></Field>
          <Field label="Note (optional)"><input className={inputCls} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} /></Field>
          <Message error={error} ok={ok} />
          <Button type="submit" disabled={busy}>{busy ? "Sending..." : "Send money"}</Button>
        </form>
      </Card>
    </div>
  );
}
