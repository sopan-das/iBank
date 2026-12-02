"use client";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { ReactNode, useEffect, useState } from "react";
import { api, clearToken, getToken } from "@/lib/api";
import { UserContext } from "@/lib/auth";
import { isStaff, User } from "@/lib/types";
import { Brand } from "@/components/Brand";

// This layout wraps every page after login. It checks the token and shows the menu.
export default function AppLayout({ children }: { children: ReactNode }) {
  const router = useRouter();
  const path = usePathname();
  const [user, setUser] = useState<User | null>(null);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  useEffect(() => {
    if (!getToken()) return router.replace("/login");
    api<User>("/auth/me").then(setUser).catch(() => { clearToken(); router.replace("/login"); });
  }, [router]);

  if (!user) return (
    <div className="flex min-h-screen items-center justify-center">
      <div className="flex items-center gap-3 rounded-2xl border border-slate-200 bg-white px-5 py-4 shadow-sm">
        <span className="h-2.5 w-2.5 animate-pulse rounded-full bg-emerald-500" />
        <p className="text-sm font-medium text-slate-500">Preparing your secure workspace...</p>
      </div>
    </div>
  );

  const links = [
    ["/dashboard", "Dashboard"], ["/accounts", "Accounts"], ["/deposit", "Deposit"], ["/withdraw", "Withdraw"],
    ["/transfer", "Transfer"], ["/transactions", "Transactions"], ["/statement", "Statement"], ["/invoices", "Invoices"],
    ...(isStaff(user) ? [["/customers", "Customers"]] : []),
    ...(user.role === "admin" ? [["/admin", "Admin"]] : []),
  ];

  async function logout() {
    await api("/auth/logout", { method: "POST" }).catch(() => {});
    clearToken();
    router.replace("/login");
  }

  const activeLink = (href: string) => path === href || path.startsWith(`${href}/`);

  return (
    <UserContext.Provider value={user}>
      <div className="min-h-screen lg:flex">
        <aside className="hidden w-[260px] shrink-0 flex-col border-r border-slate-200/80 bg-white px-5 py-7 lg:flex">
          <Link href="/dashboard" aria-label="iBank dashboard" className="mb-10 pl-1"><Brand /></Link>
          <p className="eyebrow mb-3 px-3">Workspace</p>
          <nav aria-label="Main navigation" className="flex-1 space-y-1">
            {links.map(([href, label]) => {
              const active = activeLink(href);
              return (
                <Link
                  key={href}
                  href={href}
                  className={`group flex items-center gap-3 rounded-xl px-3 py-2.5 text-[13px] font-medium transition ${
                    active ? "bg-emerald-50 text-emerald-800" : "text-slate-500 hover:bg-slate-50 hover:text-slate-900"
                  }`}
                >
                  <span className={`flex h-7 w-7 items-center justify-center rounded-lg text-[11px] font-bold ${
                    active ? "bg-emerald-700 text-white" : "bg-slate-100 text-slate-500 group-hover:bg-white"
                  }`}>{label.slice(0, 1)}</span>
                  {label}
                  {active && <span className="ml-auto h-1.5 w-1.5 rounded-full bg-emerald-600" />}
                </Link>
              );
            })}
          </nav>
          <div className="mt-8 rounded-2xl bg-slate-950 p-4 text-white">
            <p className="text-xs font-semibold">Your money, in sync.</p>
            <p className="mt-1 text-[11px] leading-relaxed text-slate-400">A clearer view of your finances starts here.</p>
            <div className="mt-4 flex items-center gap-2 text-[10px] font-medium text-emerald-300">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" /> Secure banking
            </div>
          </div>
          <div className="mt-6 border-t border-slate-100 pt-5">
            <div className="flex items-center gap-3 px-1">
              <span className="flex h-10 w-10 items-center justify-center rounded-full bg-emerald-100 text-sm font-bold uppercase text-emerald-800">{user.email.slice(0, 1)}</span>
              <span className="min-w-0 flex-1">
                <span className="block truncate text-xs font-semibold text-slate-800">{user.email}</span>
                <span className="mt-1 block text-[10px] capitalize text-slate-400">{user.role} account</span>
              </span>
            </div>
            <button onClick={logout} className="mt-4 w-full rounded-xl px-3 py-2 text-left text-xs font-semibold text-slate-500 transition hover:bg-slate-50 hover:text-slate-900">Sign out <span aria-hidden="true" className="float-right">↗</span></button>
          </div>
        </aside>

        <div className="min-w-0 flex-1">
          <header className="border-b border-slate-200/80 bg-white/90 backdrop-blur lg:hidden">
            <div className="flex items-center justify-between gap-3 px-4 py-3 sm:px-6">
              <Link href="/dashboard" aria-label="iBank dashboard"><Brand /></Link>
              <div className="flex items-center gap-2">
                <span aria-hidden="true" className="flex h-9 w-9 items-center justify-center rounded-full bg-emerald-100 text-xs font-bold uppercase text-emerald-800">{user.email.slice(0, 1)}</span>
                <button
                  type="button"
                  aria-expanded={mobileMenuOpen}
                  aria-controls="mobile-navigation"
                  aria-label={mobileMenuOpen ? "Close navigation" : "Open navigation"}
                  onClick={() => setMobileMenuOpen((open) => !open)}
                  className="flex h-10 w-10 items-center justify-center rounded-xl border border-slate-200 text-slate-700 transition hover:bg-slate-50"
                >
                  {mobileMenuOpen ? (
                    <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" className="h-5 w-5"><path d="m6 6 12 12M18 6 6 18" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" /></svg>
                  ) : (
                    <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" className="h-5 w-5"><path d="M4 7h16M4 12h16M4 17h16" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" /></svg>
                  )}
                </button>
              </div>
            </div>
            {mobileMenuOpen && (
              <div id="mobile-navigation" className="border-t border-slate-100 px-4 py-3 sm:px-6">
                <nav aria-label="Main navigation" className="grid grid-cols-2 gap-1.5">
                  {links.map(([href, label]) => (
                    <Link
                      key={href}
                      href={href}
                      onClick={() => setMobileMenuOpen(false)}
                      aria-current={activeLink(href) ? "page" : undefined}
                      className={`rounded-xl px-3 py-2.5 text-sm font-medium transition ${activeLink(href) ? "bg-emerald-50 text-emerald-800" : "text-slate-600 hover:bg-slate-50"}`}
                    >{label}</Link>
                  ))}
                </nav>
                <div className="mt-3 flex items-center justify-between border-t border-slate-100 pt-3">
                  <span className="min-w-0 truncate pr-3 text-xs text-slate-500">{user.email} · <span className="capitalize">{user.role}</span></span>
                  <button onClick={logout} className="shrink-0 rounded-lg px-3 py-2 text-xs font-semibold text-slate-600 transition hover:bg-slate-50 hover:text-slate-900">Sign out <span aria-hidden="true">↗</span></button>
                </div>
              </div>
            )}
          </header>
          <main className="mx-auto w-full max-w-[1440px] space-y-6 p-4 sm:p-7 lg:p-10">
            <div className="hidden items-center justify-between lg:flex">
              <div>
                <p className="eyebrow">Digital banking</p>
                <p className="mt-1 text-sm font-medium text-slate-500">A smarter view of your money</p>
              </div>
              <div className="flex items-center gap-2 rounded-full border border-emerald-100 bg-white px-3 py-1.5 text-xs font-medium text-slate-500 shadow-sm">
                <span className="h-2 w-2 rounded-full bg-emerald-500" /> Secure session
              </div>
            </div>
            <div className="animate-rise-in space-y-6">{children}</div>
          </main>
        </div>
      </div>
    </UserContext.Provider>
  );
}
