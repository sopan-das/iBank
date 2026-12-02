"use client";
import { useCallback, useEffect, useState } from "react";
import { api, dateTime, download, money } from "@/lib/api";
import { useUser } from "@/lib/auth";
import { Card, inputCls, Message, Pager, Table, Td, useAccounts } from "@/components/ui";
import { Page, Tx } from "@/lib/types";

export default function TransactionsPage() {
  const user = useUser();
  const { accounts } = useAccounts();
  const [data, setData] = useState<Page<Tx>>({ items: [], total: 0, page: 1, page_size: 15 });
  const [f, setF] = useState({ account_id: "", type: "", date_from: "", date_to: "", q: "" });
  const [page, setPage] = useState(1);
  const [error, setError] = useState("");

  const load = useCallback(() => {
    const q = new URLSearchParams({ page: String(page), page_size: "15" });
    Object.entries(f).forEach(([k, v]) => v && q.set(k, v));
    api<Page<Tx>>(`/transactions?${q}`).then(setData).catch((e) => setError(e.message));
  }, [f, page]);

  useEffect(() => { load(); }, [load]);
  const set = (k: string) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => { setF({ ...f, [k]: e.target.value }); setPage(1); };

  async function reverse(id: number) {
    const reason = prompt("Reason for reversal?");
    if (!reason) return;
    setError("");
    try { await api(`/transactions/${id}/reverse`, { method: "POST", json: { reason } }); load(); }
    catch (err: any) { setError(err.message); }
  }

  return (
    <>
      <h1 className="text-2xl font-bold text-blue-900">Transaction history</h1>
      <Card>
        <div className="mb-3 grid gap-2 sm:grid-cols-5">
          <select className={inputCls} value={f.account_id} onChange={set("account_id")}>
            <option value="">All accounts</option>
            {accounts.map((a) => <option key={a.id} value={a.id}>{a.account_number}</option>)}
          </select>
          <select className={inputCls} value={f.type} onChange={set("type")}>
            <option value="">All types</option>
            {["deposit", "withdrawal", "transfer_in", "transfer_out", "fee", "reversal"].map((t) => <option key={t}>{t}</option>)}
          </select>
          <input type="date" className={inputCls} value={f.date_from} onChange={set("date_from")} />
          <input type="date" className={inputCls} value={f.date_to} onChange={set("date_to")} />
          <input className={inputCls} placeholder="Search reference / note" value={f.q} onChange={set("q")} />
        </div>
        <Message error={error} />
        <Table head={["Date", "Reference", "Type", "Note", "Amount", "Balance", ""]}>
          {data.items.map((t) => (
            <tr key={t.id}>
              <Td>{dateTime(t.created_at)}</Td><Td className="font-mono text-xs">{t.reference}</Td><Td>{t.transaction_type}</Td><Td>{t.description ?? ""}</Td>
              <Td className={t.direction === "credit" ? "text-green-700" : "text-red-700"}>{t.direction === "credit" ? "+" : "-"}{money(t.amount)}</Td>
              <Td>{money(t.balance_after)}</Td>
              <Td>
                <button className="text-blue-700 underline" onClick={() => download(`/transactions/${t.id}/receipt`, `receipt-${t.reference}.pdf`).catch((e) => setError(e.message))}>Receipt</button>
                {user.role === "admin" && t.transaction_type !== "reversal" && <button className="ml-3 text-red-700 underline" onClick={() => reverse(t.id)}>Reverse</button>}
              </Td>
            </tr>
          ))}
        </Table>
        <Pager page={page} total={data.total} pageSize={15} onChange={setPage} />
      </Card>
    </>
  );
}
