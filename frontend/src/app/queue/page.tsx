import type { ReactNode } from "react";
import Link from "next/link";
import { AppShell } from "@/components/shell";
import { Badge, Card, SectionLabel } from "@/components/ui";
import { getDashboardSummary, getReviewCategories, getReviewRecords } from "@/lib/api";

const statusFilters = ["全部", "待处理", "已处理"] as const;
const priorityFilters = ["全部", "P0", "P1", "P2", "P3"] as const;
const pageSizeOptions = [10, 20, 50] as const;

type SearchParams = Record<string, string | string[] | undefined>;

export default async function QueuePage({ searchParams }: { searchParams?: SearchParams }) {
  const category = readParam(searchParams, "category") ?? "全部";
  const status = readParam(searchParams, "status") ?? "全部";
  const priority = readParam(searchParams, "priority") ?? "全部";
  const query = readParam(searchParams, "query") ?? "";
  const page = Math.max(Number(readParam(searchParams, "page") ?? "1") || 1, 1);
  const pageSize = Number(readParam(searchParams, "pageSize") ?? "20") || 20;

  const [summary, records, categories] = await Promise.all([
    getDashboardSummary(),
    getReviewRecords({
      category,
      status,
      priority,
      query,
      page: String(page),
      pageSize: String(pageSize),
    }),
    getReviewCategories(),
  ]);

  const totalPages = Math.max(Math.ceil(records.total / pageSize), 1);
  const currentPage = Math.min(page, totalPages);

  return (
    <AppShell
      title="待处理队列"
      subtitle="按分类、状态、优先级和关键词筛选待处理反馈，卡片主文案优先展示 AI 摘要。"
    >
      <div className="grid gap-6 xl:grid-cols-[300px_minmax(0,1fr)]">
        <Card>
          <div className="p-6">
            <SectionLabel>筛选条件</SectionLabel>
            <FilterBlock
              title="系统分类"
              items={["全部", ...categories.map((item) => item.name)]}
              activeLabel={category}
              searchParams={searchParams}
              queryKey="category"
            />
            <FilterBlock title="处理状态" items={statusFilters} activeLabel={status} searchParams={searchParams} queryKey="status" />
            <FilterBlock title="优先级" items={priorityFilters} activeLabel={priority} searchParams={searchParams} queryKey="priority" />
            <SearchBlock searchParams={searchParams} value={query} />

            <div className="mt-6 rounded-3xl border border-border bg-background p-4">
              <div className="text-xs uppercase tracking-[0.15em] text-muted-foreground">队列概览</div>
              <div className="mt-3 grid grid-cols-2 gap-3">
                <StatBox label="待处理" value={String(summary.pending_count)} />
                <StatBox label="已处理" value={String(summary.processed_count)} />
              </div>
            </div>
          </div>
        </Card>

        <Card>
          <div className="p-6">
            <div className="flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
              <div>
                <SectionLabel>任务列表</SectionLabel>
                <p className="mt-3 text-sm leading-7 text-muted-foreground">
                  当前共 {records.total} 条记录，支持分页浏览。列表主文案优先展示 AI 摘要，原始正文请进入详情页查看。
                </p>
              </div>
              <div className="flex flex-wrap gap-2 text-sm text-muted-foreground">
                <Badge tone="accent">实时筛选</Badge>
                <Badge>共 {records.total} 条</Badge>
                <Badge>第 {currentPage} / {totalPages} 页</Badge>
              </div>
            </div>

            <div className="mt-6 space-y-4">
              {records.items.map((ticket) => (
                <Link
                  key={ticket.id}
                  href={`/queue/${ticket.id}`}
                  className="block rounded-3xl border border-border bg-white p-5 transition hover:-translate-y-0.5 hover:shadow-sm"
                >
                  <div className="flex flex-col gap-4 xl:flex-row xl:items-start xl:justify-between">
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <h3 className="truncate text-base font-semibold text-foreground">{ticket.summary || ticket.title}</h3>
                        <Badge tone={priorityTone(ticket.priority)}>{ticket.priority}</Badge>
                        <Badge>{ticket.displayStatus}</Badge>
                        <Badge>{ticket.sourceLabel}</Badge>
                        <Badge tone={summarySourceTone(ticket.summarySource)}>{ticket.summarySource || "unknown"}</Badge>
                      </div>

                      <p className="mt-3 line-clamp-2 text-sm leading-7 text-muted-foreground">{ticket.content}</p>

                      <div className="mt-4 grid gap-3 text-sm md:grid-cols-2">
                        <MetaPill label="系统分类" value={ticket.category} />
                        <MetaPill label="摘要更新时间" value={ticket.updatedAt} />
                      </div>
                    </div>
                  </div>
                </Link>
              ))}
              {records.items.length === 0 ? <div className="rounded-2xl border border-dashed border-border p-6 text-sm text-muted-foreground">没有匹配的记录</div> : null}
            </div>

            <div className="mt-8 flex flex-wrap items-center justify-between gap-4 border-t border-border pt-5">
              <div className="flex flex-wrap items-center gap-2 text-sm">
                <PageLink href={buildPageHref(searchParams, currentPage - 1, pageSize)} disabled={currentPage <= 1}>
                  上一页
                </PageLink>
                {buildPageWindow(currentPage, totalPages).map((value) =>
                  value === "..." ? (
                    <span key={`${value}-${Math.random()}`} className="px-2 text-muted-foreground">
                      ...
                    </span>
                  ) : (
                    <PageLink key={value} href={buildPageHref(searchParams, value, pageSize)} active={value === currentPage}>
                      {value}
                    </PageLink>
                  ),
                )}
                <PageLink href={buildPageHref(searchParams, currentPage + 1, pageSize)} disabled={currentPage >= totalPages}>
                  下一页
                </PageLink>
              </div>

              <div className="flex items-center gap-2 text-sm text-muted-foreground">
                <span>每页</span>
                {pageSizeOptions.map((size) => (
                  <Link
                    key={size}
                    href={buildPageHref(searchParams, 1, size)}
                    className={`rounded-full px-3 py-1.5 transition ${
                      size === pageSize ? "bg-accent text-white shadow-accent" : "border border-border bg-white text-foreground"
                    }`}
                  >
                    {size}
                  </Link>
                ))}
              </div>
            </div>
          </div>
        </Card>
      </div>
    </AppShell>
  );
}

function readParam(searchParams: SearchParams | undefined, key: string) {
  const value = searchParams?.[key];
  return Array.isArray(value) ? value[0] : value;
}

function FilterBlock({
  title,
  items,
  activeLabel,
  searchParams,
  queryKey,
}: {
  title: string;
  items: readonly string[];
  activeLabel: string;
  searchParams?: SearchParams;
  queryKey: string;
}) {
  return (
    <div className="mt-6">
      <div className="text-xs uppercase tracking-[0.15em] text-muted-foreground">{title}</div>
      <div className="mt-3 flex flex-wrap gap-2">
        {items.map((item) => (
          <Link
            key={item}
            href={buildFilterHref(searchParams, queryKey, item)}
            className={`rounded-full px-3 py-2 text-sm transition ${
              item === activeLabel ? "bg-accent text-white shadow-accent" : "border border-border bg-white text-foreground"
            }`}
          >
            {item}
          </Link>
        ))}
      </div>
    </div>
  );
}

function SearchBlock({ searchParams, value }: { searchParams?: SearchParams; value: string }) {
  return (
    <form className="mt-6" action="/queue">
      <div className="text-xs uppercase tracking-[0.15em] text-muted-foreground">关键词搜索</div>
      <div className="mt-3 flex gap-2">
        <input
          name="query"
          defaultValue={value}
          placeholder="标题、内容、用户名"
          className="min-w-0 flex-1 rounded-2xl border border-border bg-white px-4 py-2 text-sm outline-none transition focus:border-accent focus:ring-2 focus:ring-accent/20"
        />
        {searchParams?.category ? <input type="hidden" name="category" value={readParam(searchParams, "category")} /> : null}
        {searchParams?.status ? <input type="hidden" name="status" value={readParam(searchParams, "status")} /> : null}
        {searchParams?.priority ? <input type="hidden" name="priority" value={readParam(searchParams, "priority")} /> : null}
        {searchParams?.pageSize ? <input type="hidden" name="pageSize" value={readParam(searchParams, "pageSize")} /> : null}
        <button className="rounded-2xl bg-gradient-to-r from-accent to-accent-secondary px-4 py-2 text-sm font-medium text-white shadow-accent">
          搜索
        </button>
      </div>
    </form>
  );
}

function MetaPill({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-2xl border border-border bg-background px-4 py-3">
      <div className="text-xs uppercase tracking-[0.15em] text-muted-foreground">{label}</div>
      <div className="mt-2 text-sm text-foreground">{value}</div>
    </div>
  );
}

function StatBox({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-2xl border border-border bg-card p-4 shadow-sm">
      <div className="text-xs uppercase tracking-[0.15em] text-muted-foreground">{label}</div>
      <div className="mt-2 text-2xl font-semibold text-foreground">{value}</div>
    </div>
  );
}

function PageLink({
  href,
  children,
  active = false,
  disabled = false,
}: {
  href: string;
  children: ReactNode;
  active?: boolean;
  disabled?: boolean;
}) {
  const className = `rounded-full px-3 py-2 transition ${
    active ? "bg-accent text-white shadow-accent" : "border border-border bg-white text-foreground"
  } ${disabled ? "pointer-events-none opacity-40" : ""}`;
  return disabled ? (
    <span className={className}>{children}</span>
  ) : (
    <Link href={href} className={className}>
      {children}
    </Link>
  );
}

function priorityTone(priority: string) {
  if (priority === "P0") return "danger";
  if (priority === "P1") return "accent";
  return "default";
}

function summarySourceTone(source: string) {
  if (source === "ai") return "success";
  if (source === "heuristic") return "accent";
  if (source === "fallback_error") return "danger";
  return "default";
}

function buildFilterHref(searchParams: SearchParams | undefined, key: string, value: string) {
  const params = new URLSearchParams();
  const current = searchParams ?? {};
  Object.entries(current).forEach(([paramKey, paramValue]) => {
    const resolved = Array.isArray(paramValue) ? paramValue[0] : paramValue;
    if (resolved && resolved !== "全部") {
      params.set(paramKey, resolved);
    }
  });

  params.delete("page");
  if (value === "全部") {
    params.delete(key);
  } else {
    params.set(key, value);
  }

  const qs = params.toString();
  return qs ? `/queue?${qs}` : "/queue";
}

function buildPageHref(searchParams: SearchParams | undefined, page: number, pageSize: number) {
  const params = new URLSearchParams();
  const current = searchParams ?? {};
  Object.entries(current).forEach(([paramKey, paramValue]) => {
    const resolved = Array.isArray(paramValue) ? paramValue[0] : paramValue;
    if (resolved && resolved !== "全部" && paramKey !== "page") {
      params.set(paramKey, resolved);
    }
  });
  params.set("page", String(page));
  params.set("pageSize", String(pageSize));
  return `/queue?${params.toString()}`;
}

function buildPageWindow(currentPage: number, totalPages: number): Array<number | "..."> {
  const result: Array<number | "..."> = [];
  const start = Math.max(1, currentPage - 2);
  const end = Math.min(totalPages, currentPage + 2);
  if (start > 1) {
    result.push(1);
    if (start > 2) result.push("...");
  }
  for (let page = start; page <= end; page += 1) {
    result.push(page);
  }
  if (end < totalPages) {
    if (end < totalPages - 1) result.push("...");
    result.push(totalPages);
  }
  return result;
}
