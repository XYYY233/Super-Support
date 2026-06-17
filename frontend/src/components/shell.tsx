import Link from "next/link";
import type { ReactNode } from "react";
import { Badge, Button } from "@/components/ui";

const navItems = [
  { href: "/", label: "首页" },
  { href: "/import", label: "导入" },
  { href: "/queue", label: "我的任务" },
  { href: "/settings", label: "设置" }
];

export function AppShell({
  children,
  title,
  subtitle
}: {
  children: ReactNode;
  title: string;
  subtitle: string;
}) {
  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-20 border-b border-border bg-background/90 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-4">
          <div>
            <div className="flex items-center gap-3">
              <div className="h-10 w-10 rounded-2xl bg-gradient-to-br from-accent to-accent-secondary shadow-accent" />
              <div>
                <div className="font-display text-xl text-foreground">SupportSupport Workbench</div>
                
              </div>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <Badge tone="accent">OpenAI SDK</Badge>
            <Button href="/import">开始导入</Button>
          </div>
        </div>
        <nav className="mx-auto flex max-w-7xl gap-2 px-6 pb-4">
          {navItems.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className="rounded-full px-4 py-2 text-sm text-muted-foreground transition hover:bg-muted hover:text-foreground"
            >
              {item.label}
            </Link>
          ))}
        </nav>
      </header>
      <main className="mx-auto max-w-7xl px-6 py-10">
        <section className="mb-8 flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
          <div className="max-w-3xl">
            <h1 className="font-display text-4xl leading-tight text-foreground md:text-5xl">{title}</h1>
            <p className="mt-3 text-base leading-7 text-muted-foreground">{subtitle}</p>
          </div>
        </section>
        {children}
      </main>
    </div>
  );
}

function StatMini({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-2xl border border-border bg-card p-4 shadow-sm">
      <div className="text-xs uppercase tracking-[0.15em] text-muted-foreground">{label}</div>
      <div className="mt-1 text-2xl font-semibold text-foreground">{value}</div>
    </div>
  );
}
