"use client";
import { ReactNode, useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { Account, Page } from "@/lib/types";

export function Card({ title, children }: { title?: string; children: ReactNode }) {
  return (
    <section className="surface-card p-5 sm:p-6">
      {title && <h2 className="mb-4 text-base font-semibold tracking-tight text-slate-900">{title}</h2>}
      {children}
    </section>
  );
}

export const inputCls = "w-full rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-sm text-slate-800 shadow-sm transition placeholder:text-slate-400 focus:border-emerald-500 focus:outline-none focus:ring-4 focus:ring-emerald-500/10";

export function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <label className="block text-sm">
      <span className="mb-1 block font-medium text-slate-600">{label}</span>
      {children}
    </label>
  );
}

export function Button({ children, ...props }: React.ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button {...props} className={`rounded-xl bg-emerald-700 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-emerald-800 focus:outline-none focus:ring-4 focus:ring-emerald-500/20 disabled:cursor-not-allowed disabled:opacity-50 ${props.className ?? ""}`}>
      {children}
    </button>
  );
}

export function Message({ error, ok }: { error?: string; ok?: string }) {
  if (error) return <p role="alert" className="rounded-xl border border-red-100 bg-red-50 px-3.5 py-3 text-sm text-red-700">{error}</p>;
  if (ok) return <p role="status" className="rounded-xl border border-emerald-100 bg-emerald-50 px-3.5 py-3 text-sm text-emerald-800">{ok}</p>;
  return null;
}

export function Table({ head, children }: { head: string[]; children: ReactNode }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left text-sm">
        <thead className="border-b border-slate-100 bg-slate-50/80 text-[11px] uppercase tracking-wider text-slate-500">
          <tr>{head.map((h) => <th key={h} className="whitespace-nowrap px-4 py-3 font-semibold">{h}</th>)}</tr>
        </thead>
        <tbody className="divide-y divide-slate-100 [&>tr]:transition-colors [&>tr:hover]:bg-slate-50/80">{children}</tbody>
      </table>
    </div>
  );
}

export const Td = ({ children, className = "" }: { children: ReactNode; className?: string }) => (
  <td className={`whitespace-nowrap px-4 py-3.5 text-slate-600 ${className}`}>{children}</td>
);

export function Badge({ text }: { text: string }) {
  const color = text === "active" ? "bg-emerald-50 text-emerald-700 ring-emerald-600/10" : text === "frozen" || text === "inactive" ? "bg-amber-50 text-amber-700 ring-amber-600/10" : "bg-red-50 text-red-700 ring-red-600/10";
  return <span className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[11px] font-semibold capitalize ring-1 ring-inset ${color}`}><span className="h-1.5 w-1.5 rounded-full bg-current" />{text}</span>;
}

export function Pager({ page, total, pageSize, onChange }: { page: number; total: number; pageSize: number; onChange: (p: number) => void }) {
  const last = Math.max(1, Math.ceil(total / pageSize));
  return (
    <div className="mt-3 flex flex-wrap items-center gap-3 text-sm">
      <button disabled={page <= 1} onClick={() => onChange(page - 1)} className="rounded-lg border border-slate-200 px-3 py-1.5 font-medium text-slate-600 disabled:opacity-40">Prev</button>
      <span className="text-slate-500">Page {page} of {last} ({total} items)</span>
      <button disabled={page >= last} onClick={() => onChange(page + 1)} className="rounded-lg border border-slate-200 px-3 py-1.5 font-medium text-slate-600 disabled:opacity-40">Next</button>
    </div>
  );
}

// Loads the accounts the current user may see (own accounts for customers, all for staff)
export function useAccounts() {
  const [accounts, setAccounts] = useState<Account[]>([]);
  const reload = () => api<Page<Account>>("/accounts?page_size=100").then((p) => setAccounts(p.items)).catch(() => {});
  useEffect(() => { reload(); }, []);
  return { accounts, reload };
}
