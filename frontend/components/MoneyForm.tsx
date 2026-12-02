"use client";
import { FormEvent, useState } from "react";
import { api, money } from "@/lib/api";
import { Button, Card, Field, inputCls, Message, useAccounts } from "@/components/ui";
import { Tx } from "@/lib/types";

// One form used by both the Deposit and the Withdrawal pages.
export default function MoneyForm({ kind }: { kind: "deposit" | "withdrawal" }) {
  const { accounts, reload } = useAccounts();
  const [form, setForm] = useState({ account_number: "", amount: "", description: "" });
  const [key, setKey] = useState(() => crypto.randomUUID()); // idempotency key: protects against double clicks
  const [error, setError] = useState("");
  const [ok, setOk] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setError(""); setOk(""); setBusy(true);
    try {
      const tx = await api<Tx>(`/${kind}s`, { method: "POST", json: { ...form, description: form.description || null }, idempotencyKey: key });
      setOk(`Done. Reference ${tx.reference}. New balance: ${money(tx.balance_after)}`);
      setForm({ ...form, amount: "", description: "" });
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
      <h1 className="text-2xl font-bold text-blue-900 capitalize">{kind}</h1>
      <Card>
        <form onSubmit={submit} className="space-y-3">
          <Field label="Account number">
            <input list="accounts" className={inputCls} value={form.account_number} onChange={(e) => setForm({ ...form, account_number: e.target.value })} required />
            <datalist id="accounts">{accounts.map((a) => <option key={a.id} value={a.account_number}>{`Balance ${money(a.balance)}`}</option>)}</datalist>
          </Field>
          <Field label="Amount"><input className={inputCls} inputMode="decimal" placeholder="0.00" value={form.amount} onChange={(e) => setForm({ ...form, amount: e.target.value })} required /></Field>
          <Field label="Note (optional)"><input className={inputCls} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} /></Field>
          <Message error={error} ok={ok} />
          <Button type="submit" disabled={busy}>{busy ? "Working..." : kind === "deposit" ? "Deposit" : "Withdraw"}</Button>
        </form>
      </Card>
    </div>
  );
}
