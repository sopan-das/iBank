"use client";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { FormEvent, useState } from "react";
import { api, login } from "@/lib/api";
import { Brand, BrandMark } from "@/components/Brand";
import { Button, Field, inputCls, Message } from "@/components/ui";

export default function LoginPage() {
  const router = useRouter();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [form, setForm] = useState({ full_name: "", email: "", password: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const set = (k: string) => (e: React.ChangeEvent<HTMLInputElement>) => setForm({ ...form, [k]: e.target.value });

  async function submit(e: FormEvent) {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      if (mode === "register") await api("/auth/register", { method: "POST", json: form });
      await login(form.email, form.password);
      router.push("/dashboard");
    } catch (err: any) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="min-h-screen lg:grid lg:grid-cols-[1.05fr_0.95fr]">
      <section className="flex min-h-screen flex-col px-5 py-6 sm:px-10 lg:px-14 xl:px-20">
        <Link href="/login" aria-label="iBank home" className="w-fit"><Brand /></Link>
        <div className="mx-auto flex w-full max-w-[410px] flex-1 flex-col justify-center py-12">
          <div className="mb-8">
            <p className="eyebrow">Welcome to iBank</p>
            <h1 className="mt-2 text-3xl font-bold tracking-tight text-slate-950">{mode === "login" ? "Good to see you again." : "Start banking smarter."}</h1>
            <p className="mt-2 text-sm leading-relaxed text-slate-500">{mode === "login" ? "Sign in to your account and pick up right where you left off." : "Create your customer account to get started."}</p>
          </div>
          <div className="surface-card p-6 sm:p-8">
            <form onSubmit={submit} className="space-y-5">
              {mode === "register" && <Field label="Full name"><input autoComplete="name" className={inputCls} value={form.full_name} onChange={set("full_name")} placeholder="Your full name" required minLength={2} /></Field>}
              <Field label="Email address"><input type="email" autoComplete="email" className={inputCls} value={form.email} onChange={set("email")} placeholder="you@example.com" required /></Field>
              <Field label="Password"><input type="password" autoComplete={mode === "login" ? "current-password" : "new-password"} className={inputCls} value={form.password} onChange={set("password")} placeholder="At least 8 characters" required minLength={8} /></Field>
              <Message error={error} />
              <Button type="submit" disabled={busy} className="w-full py-3">{busy ? "Please wait..." : mode === "login" ? "Sign in securely" : "Create account"} <span aria-hidden="true" className="ml-1">→</span></Button>
            </form>
            <p className="mt-6 border-t border-slate-100 pt-5 text-center text-sm text-slate-500">
              {mode === "login" ? "New to iBank?" : "Already have an account?"}{" "}
              <button onClick={() => { setError(""); setMode(mode === "login" ? "register" : "login"); }} className="font-semibold text-emerald-800 transition hover:text-emerald-600">
                {mode === "login" ? "Create an account" : "Sign in"}
              </button>
            </p>
          </div>
          <p className="mt-6 text-center text-xs text-slate-400">Educational project. Not for real money.</p>
        </div>
      </section>
      <aside className="relative hidden min-h-screen overflow-hidden bg-[#102c2a] px-12 py-14 text-white lg:flex lg:flex-col lg:justify-between xl:px-16">
        <div aria-hidden="true" className="absolute -right-36 -top-32 h-[580px] w-[580px] rounded-full border border-white/[0.08]" />
        <div aria-hidden="true" className="absolute -right-12 -top-8 h-[410px] w-[410px] rounded-full border border-white/[0.08]" />
        <div aria-hidden="true" className="absolute bottom-[-80px] left-[-90px] h-[440px] w-[440px] rounded-full bg-emerald-500/15 blur-3xl" />
        <div className="relative">
          <div className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/5 px-3 py-1.5 text-[11px] font-medium text-emerald-100">
            <span className="h-1.5 w-1.5 rounded-full bg-emerald-300" /> A fresh perspective on your money
          </div>
          <h2 className="mt-8 max-w-lg text-4xl font-semibold leading-[1.13] tracking-tight xl:text-[52px]">Money management that feels <span className="text-emerald-300">a little more human.</span></h2>
          <p className="mt-5 max-w-md text-sm leading-7 text-slate-300">Everything you need to stay on top of your accounts, move money, and keep your finances in focus.</p>
        </div>
        <div className="relative my-12 flex flex-1 items-center justify-center">
          <div aria-hidden="true" className="absolute h-[330px] w-[330px] rounded-full bg-emerald-400/10 blur-2xl" />
          <div className="relative w-full max-w-[390px] rounded-[26px] border border-white/15 bg-white/[0.08] p-6 shadow-2xl backdrop-blur-xl">
            <div className="flex items-center justify-between">
              <BrandMark className="h-10 w-10" />
              <span className="rounded-full border border-emerald-200/20 bg-emerald-200/10 px-3 py-1 text-[10px] font-semibold uppercase tracking-wider text-emerald-100">Your overview</span>
            </div>
            <div className="mt-8 rounded-2xl border border-white/10 bg-[#0a201f]/50 p-5">
              <p className="text-xs text-slate-300">A clearer view of your accounts</p>
              <div className="mt-5 flex items-end gap-2">
                <span className="h-10 flex-1 rounded-t-md bg-emerald-300/25" />
                <span className="h-16 flex-1 rounded-t-md bg-emerald-300/35" />
                <span className="h-12 flex-1 rounded-t-md bg-emerald-300/25" />
                <span className="h-24 flex-1 rounded-t-md bg-emerald-300/80" />
                <span className="h-20 flex-1 rounded-t-md bg-emerald-300/45" />
                <span className="h-28 flex-1 rounded-t-md bg-emerald-300/70" />
                <span className="h-[72px] flex-1 rounded-t-md bg-emerald-300/40" />
              </div>
              <div className="mt-3 flex justify-between text-[9px] font-medium text-slate-500"><span>Simple</span><span>Secure</span><span>In control</span></div>
            </div>
            <div className="mt-4 grid grid-cols-2 gap-3">
              <div className="rounded-xl border border-white/10 bg-white/[0.05] p-3">
                <span className="text-[10px] text-slate-400">Accounts</span>
                <span className="mt-1 block text-sm font-semibold">All in one place</span>
              </div>
              <div className="rounded-xl border border-white/10 bg-white/[0.05] p-3">
                <span className="text-[10px] text-slate-400">Transactions</span>
                <span className="mt-1 block text-sm font-semibold">Easy to follow</span>
              </div>
            </div>
          </div>
        </div>
        <p className="relative text-xs text-slate-400">Thoughtful digital banking, designed around you.</p>
      </aside>
    </main>
  );
}
