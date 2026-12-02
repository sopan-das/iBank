"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api, dateTime, money } from "@/lib/api";
import { useUser } from "@/lib/auth";
import { Badge, Card, Table, Td, useAccounts } from "@/components/ui";
import { Page, Tx } from "@/lib/types";

const shortcuts = [
  { href: "/deposit", label: "Add money", detail: "Deposit to an account", mark: "+" },
  { href: "/transfer", label: "Make a transfer", detail: "Move money securely", mark: "↗" },
  { href: "/statement", label: "View statement", detail: "See your activity", mark: "≡" },
];

export default function Dashboard() {
  const user = useUser();
  const { accounts } = useAccounts();
  const [recent, setRecent] = useState<Tx[]>([]);
  const [stats, setStats] = useState<Record<string, unknown> | null>(null);

  useEffect(() => {
    api<Page<Tx>>("/transactions?page_size=6").then((p) => setRecent(p.items)).catch(() => {});
    if (user.role === "admin") api<Record<string, unknown>>("/admin/stats").then(setStats).catch(() => {});
  }, [user.role]);

  const total = accounts.reduce((sum, account) => sum + Number(account.balance), 0);
  const firstName = user.email.split("@")[0].split(/[._-]/)[0];

  return (
    <>
      <section className="relative overflow-hidden rounded-[26px] bg-[#102c2a] px-6 py-7 text-white shadow-[0_20px_55px_rgba(16,44,42,0.13)] sm:px-9 sm:py-9">
        <div aria-hidden="true" className="absolute -right-20 -top-40 h-96 w-96 rounded-full border border-white/10" />
        <div aria-hidden="true" className="absolute -right-5 -top-24 h-72 w-72 rounded-full border border-white/10" />
        <div aria-hidden="true" className="absolute bottom-[-150px] right-20 h-72 w-72 rounded-full bg-emerald-500/15 blur-3xl" />
        <div className="relative flex flex-col justify-between gap-8 sm:flex-row sm:items-end">
          <div>
            <p className="text-sm font-medium text-emerald-200">Your financial space</p>
            <h1 className="mt-2 text-3xl font-semibold tracking-tight sm:text-4xl">Welcome back, {firstName}</h1>
            <p className="mt-2 max-w-md text-sm leading-relaxed text-slate-300">A little more clarity. A lot more control. Here’s the latest on your money.</p>
          </div>
          <div className="min-w-[220px] rounded-2xl border border-white/10 bg-white/[0.07] p-4 backdrop-blur-sm">
            <p className="text-xs font-medium text-slate-300">{user.role === "customer" ? "Total balance" : "Balance across accounts"}</p>
            <p className="mt-1 text-[29px] font-semibold tracking-tight">{money(total)}</p>
            <p className="mt-2 text-xs text-emerald-200">{accounts.length} {accounts.length === 1 ? "account" : "accounts"} connected</p>
          </div>
        </div>
        <div className="relative mt-8 flex flex-wrap gap-2.5">
          <Link href="/transfer" className="rounded-xl bg-emerald-400 px-4 py-2.5 text-sm font-semibold text-emerald-950 transition hover:bg-emerald-300">Make a transfer <span aria-hidden="true" className="ml-1">↗</span></Link>
          <Link href="/accounts" className="rounded-xl border border-white/15 bg-white/5 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-white/10">View accounts</Link>
        </div>
      </section>

      {stats && (
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          {Object.entries(stats).map(([key, value]) => (
            <Card key={key}>
              <p className="eyebrow">{key.replaceAll("_", " ")}</p>
              <p className="mt-2 text-2xl font-semibold tracking-tight text-slate-900">{typeof value === "string" ? money(value) : String(value)}</p>
            </Card>
          ))}
        </div>
      )}

      <section>
        <div className="mb-4 flex items-end justify-between gap-3">
          <div>
            <p className="eyebrow">At a glance</p>
            <h2 className="mt-1 text-lg font-semibold tracking-tight text-slate-900">Your accounts</h2>
          </div>
          <Link href="/accounts" className="text-xs font-semibold text-emerald-800 transition hover:text-emerald-600">All accounts <span aria-hidden="true">→</span></Link>
        </div>
        {accounts.length === 0 ? (
          <div className="surface-card flex flex-col items-start gap-3 p-6 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <p className="font-semibold text-slate-900">Your banking starts here</p>
              <p className="mt-1 text-sm text-slate-500">Open an account to see your balance and manage your money.</p>
            </div>
            <Link href="/accounts" className="rounded-xl bg-emerald-700 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-emerald-800">Open an account</Link>
          </div>
        ) : (
          <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
            {accounts.slice(0, 6).map((account) => (
              <article key={account.id} className="surface-card group p-5 transition duration-200 hover:-translate-y-0.5 hover:shadow-[0_14px_38px_rgba(15,23,42,0.08)]">
                <div className="flex items-start justify-between gap-3">
                  <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-50 text-emerald-800">
                    <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" className="h-5 w-5"><path d="M3 9.5 12 4l9 5.5H3ZM5.5 11v7m4.3-7v7m4.4-7v7m4.3-7v7M4 20h16" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" /></svg>
                  </span>
                  <Badge text={account.status} />
                </div>
                <p className="mt-5 text-xs font-medium capitalize text-slate-500">{account.account_type} account</p>
                <p className="mt-1 text-2xl font-semibold tracking-tight text-slate-900">{money(account.balance)}</p>
                <p className="mt-3 truncate font-mono text-xs tracking-wide text-slate-400">{account.account_number}</p>
              </article>
            ))}
          </div>
        )}
      </section>

      <div className="grid gap-6 xl:grid-cols-[minmax(0,1.55fr)_minmax(260px,0.8fr)]">
        <Card title="Recent activity">
          {recent.length ? (
            <Table head={["Date", "Reference", "Type", "Amount", "Balance"]}>
              {recent.map((transaction) => (
                <tr key={transaction.id}>
                  <Td>{dateTime(transaction.created_at)}</Td>
                  <Td><span className="font-mono text-xs">{transaction.reference}</span></Td>
                  <Td><span className="capitalize">{transaction.transaction_type}</span></Td>
                  <Td className={`font-semibold ${transaction.direction === "credit" ? "text-emerald-700" : "text-slate-700"}`}>{transaction.direction === "credit" ? "+" : "−"}{money(transaction.amount)}</Td>
                  <Td>{money(transaction.balance_after)}</Td>
                </tr>
              ))}
            </Table>
          ) : <p className="py-4 text-sm text-slate-500">Your recent transactions will appear here.</p>}
        </Card>
        <Card title="Quick access">
          <div className="space-y-2">
            {shortcuts.map((shortcut) => (
              <Link key={shortcut.href} href={shortcut.href} className="group flex items-center gap-3 rounded-xl p-3 transition hover:bg-slate-50">
                <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-slate-100 text-lg font-semibold text-slate-700 transition group-hover:bg-emerald-50 group-hover:text-emerald-800">{shortcut.mark}</span>
                <span className="min-w-0 flex-1">
                  <span className="block text-sm font-semibold text-slate-800">{shortcut.label}</span>
                  <span className="mt-0.5 block text-xs text-slate-400">{shortcut.detail}</span>
                </span>
                <span aria-hidden="true" className="text-slate-300 transition group-hover:translate-x-0.5 group-hover:text-emerald-700">→</span>
              </Link>
            ))}
          </div>
          <div className="mt-4 rounded-xl bg-emerald-50/80 p-4">
            <p className="text-xs font-semibold text-emerald-900">Your finances, on your terms</p>
            <p className="mt-1 text-xs leading-relaxed text-emerald-800/75">Keep track of balances, activity, and statements from one simple workspace.</p>
          </div>
        </Card>
      </div>
    </>
  );
}
