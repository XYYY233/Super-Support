import Link from "next/link";
import { AppShell } from "@/components/shell";
import { Badge, Button, Card, SectionLabel } from "@/components/ui";
import { getDashboardSummary, getReviewRecords } from "@/lib/api";

export default async function DashboardPage() {
  const [summary, records] = await Promise.all([
    getDashboardSummary(),
    getReviewRecords({ limit: "5" }),
  ]);

  return (
    <AppShell
      title="AI 辅助分类与审核工作台"
      subtitle="系统先完成清洗、分类、摘要和建议生成，人工在工作台里做最终拍板。"
    >
      <div className="grid gap-6 xl:grid-cols-[1.25fr_0.75fr]">
        <Card>
          <div className="p-6">
            <SectionLabel>Overview</SectionLabel>
            <div className="mt-5 grid gap-4 md:grid-cols-3">
              <Metric title="待处理" value={String(summary.pending_count)} hint="待人工审核的反馈" />
              <Metric title="高优先级" value={String(summary.high_priority_count)} hint="P0 / P1 需要优先处理" />
              <Metric title="已处理" value={String(summary.processed_count)} hint="已经确认或回填的反馈" />
            </div>

            <div className="mt-6 rounded-3xl bg-gradient-to-br from-foreground to-slate-800 p-6 text-white">
              <div className="flex items-center justify-between gap-4">
                <div>
                  <div className="text-sm text-white/70">工作台定位</div>
                  <div className="mt-2 text-2xl font-semibold">客服工单与用户评论的 AI 辅助处理台</div>
                </div>
                <Badge tone="accent">Live</Badge>
              </div>
              <p className="mt-4 max-w-2xl text-sm leading-7 text-white/75">
                面向高噪声文本场景，系统先做分类、摘要、建议和去重辅助，人工最后确认回复与处理结果。
              </p>
              <div className="mt-6 flex flex-wrap gap-3">
                <Button href="/queue">进入待处理队列</Button>
                <Button variant="secondary" href="/settings">
                  管理分类
                </Button>
              </div>
            </div>
          </div>
        </Card>

        <Card>
          <div className="p-6">
            <SectionLabel>核心价值</SectionLabel>
            <div className="mt-5 space-y-4">
              <ValueCard
                title="系统先整理"
                description="统一完成清洗、摘要、分类和建议生成，降低人工逐条阅读成本。"
              />
              <ValueCard
                title="人工最后拍板"
                description="审核人可以修改分类、优先级和回复建议，再确认最终处理结果。"
              />
              <ValueCard
                title="结果可回流"
                description="人工修正会沉淀为后续分类规则和处理建议的参考数据。"
              />
            </div>
          </div>
        </Card>
      </div>

      <div className="mt-6 grid gap-6 xl:grid-cols-[0.9fr_1.1fr]">
        <Card>
          <div className="p-6">
            <SectionLabel>Workflow</SectionLabel>
            <ol className="mt-5 space-y-4">
              {[
                "导入工单或评论数据",
                "系统生成摘要、分类和处理建议",
                "人工审核、修改并确认",
                "结果回流用于后续优化",
              ].map((item, index) => (
                <li key={item} className="flex items-start gap-4">
                  <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-accent to-accent-secondary text-sm font-semibold text-white shadow-accent">
                    {index + 1}
                  </div>
                  <div className="pt-1 text-sm leading-6 text-foreground">{item}</div>
                </li>
              ))}
            </ol>
          </div>
        </Card>

        <Card>
          <div className="p-6">
            <SectionLabel>Queue Preview</SectionLabel>
            <div className="mt-5 space-y-4">
              {records.items.map((ticket) => (
                <Link
                  key={ticket.id}
                  href={`/queue/${ticket.id}`}
                  className="block rounded-2xl border border-border bg-white p-4 transition hover:-translate-y-0.5 hover:shadow-sm"
                >
                  <div className="flex items-start justify-between gap-4">
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-medium text-foreground">{ticket.title}</span>
                        <Badge tone={priorityTone(ticket.priority)}>{ticket.priority}</Badge>
                      </div>
                      <div className="mt-2 text-sm leading-6 text-muted-foreground">{ticket.summary}</div>
                    </div>
                    <div className="text-right text-xs text-muted-foreground">
                      <div>{ticket.sourceLabel}</div>
                      <div className="mt-1">{ticket.createdAt}</div>
                    </div>
                  </div>
                </Link>
              ))}
            </div>
          </div>
        </Card>
      </div>
    </AppShell>
  );
}

function Metric({ title, value, hint }: { title: string; value: string; hint: string }) {
  return (
    <div className="rounded-2xl border border-border bg-background p-5">
      <div className="text-sm text-muted-foreground">{title}</div>
      <div className="mt-2 text-3xl font-semibold text-foreground">{value}</div>
      <div className="mt-2 text-xs text-muted-foreground">{hint}</div>
    </div>
  );
}

function ValueCard({ title, description }: { title: string; description: string }) {
  return (
    <div className="rounded-2xl border border-border bg-background p-4">
      <div className="text-sm font-medium text-foreground">{title}</div>
      <p className="mt-2 text-sm leading-7 text-muted-foreground">{description}</p>
    </div>
  );
}

function priorityTone(priority: string) {
  if (priority === "P0") return "danger";
  if (priority === "P1") return "accent";
  return "default";
}
