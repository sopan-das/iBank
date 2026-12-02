export function BrandMark({ className = "" }: { className?: string }) {
  return (
    <svg
      aria-hidden="true"
      className={className}
      viewBox="0 0 40 40"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
    >
      <rect width="40" height="40" rx="13" fill="url(#brand-gradient)" />
      <path d="m8 16.5 12-7 12 7v1.5H8v-1.5Z" fill="white" />
      <path d="M11.25 20h2.5v7h-2.5zM16.25 20h2.5v7h-2.5zM21.25 20h2.5v7h-2.5zM26.25 20h2.5v7h-2.5z" fill="white" />
      <path d="M9 29h22M8 32h24" stroke="white" strokeWidth="2" strokeLinecap="round" />
      <defs>
        <linearGradient id="brand-gradient" x1="5" y1="4" x2="37" y2="39" gradientUnits="userSpaceOnUse">
          <stop stopColor="#10B981" />
          <stop offset="1" stopColor="#065F46" />
        </linearGradient>
      </defs>
    </svg>
  );
}

export function Brand({ inverse = false }: { inverse?: boolean }) {
  return (
    <span className="inline-flex items-center gap-3">
      <BrandMark className="h-10 w-10 shrink-0" />
      <span className="flex flex-col leading-none">
        <span className={`text-[19px] font-bold tracking-tight ${inverse ? "text-white" : "text-slate-950"}`}>iBank</span>
        <span className={`mt-1 text-[9px] font-semibold uppercase tracking-[0.2em] ${inverse ? "text-emerald-100/70" : "text-slate-400"}`}>Banking, reimagined</span>
      </span>
    </span>
  );
}
