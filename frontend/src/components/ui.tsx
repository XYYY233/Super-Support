import Link from "next/link";
import type { ReactNode } from "react";

export function Badge({
  children,
  tone = "default"
}: {
  children: ReactNode;
  tone?: "default" | "accent" | "danger" | "success";
}) {
  const styles =
    tone === "accent"
      ? "border-accent/30 bg-accent/5 text-accent"
      : tone === "danger"
        ? "border-red-200 bg-red-50 text-red-600"
        : tone === "success"
          ? "border-emerald-200 bg-emerald-50 text-emerald-700"
          : "border-slate-200 bg-white text-slate-600";

  return (
    <span className={`inline-flex items-center gap-2 rounded-full border px-3 py-1 text-xs font-medium ${styles}`}>
      <span className="h-2 w-2 rounded-full bg-current opacity-80" />
      {children}
    </span>
  );
}

export function SectionLabel({ children }: { children: ReactNode }) {
  return (
    <div className="inline-flex items-center gap-3 rounded-full border border-accent/30 bg-accent/5 px-5 py-2">
      <span className="h-2 w-2 rounded-full bg-accent" />
      <span className="font-mono text-xs uppercase tracking-[0.18em] text-accent">{children}</span>
    </div>
  );
}

export function Card({ children }: { children: ReactNode }) {
  return <div className="rounded-2xl border border-border bg-card shadow-sm">{children}</div>;
}

export function Button({
  children,
  variant = "primary",
  href
}: {
  children: ReactNode;
  variant?: "primary" | "secondary";
  href?: string;
}) {
  const className =
    variant === "primary"
      ? "inline-flex items-center justify-center rounded-xl bg-gradient-to-r from-accent to-accent-secondary px-5 py-3 text-sm font-medium text-white shadow-accent transition hover:-translate-y-0.5 hover:shadow-accent-lg"
      : "inline-flex items-center justify-center rounded-xl border border-border bg-white px-5 py-3 text-sm font-medium text-foreground transition hover:border-accent/30 hover:bg-muted";

  if (href) {
    return <Link className={className} href={href}>{children}</Link>;
  }

  return <button className={className}>{children}</button>;
}
