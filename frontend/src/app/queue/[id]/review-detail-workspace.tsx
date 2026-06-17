"use client";

import { useMemo, useState, useTransition } from "react";
import { AppShell } from "@/components/shell";
import { Badge, Card, SectionLabel } from "@/components/ui";
import { replyReviewRecord, type ReviewProcessingRecord, type ReviewRecord } from "@/lib/api";

export function ReviewDetailWorkspace({ initialTicket }: { initialTicket: ReviewRecord }) {
  const [ticket, setTicket] = useState(initialTicket);
  const [replyContent, setReplyContent] = useState(initialTicket.replyDraft || initialTicket.replySuggestion || "");
  const [error, setError] = useState<string | null>(null);
  const [isPending, startTransition] = useTransition();

  const processingRecords = useMemo(() => ticket.processingRecords ?? [], [ticket.processingRecords]);

  const handleSubmit = () => {
    setError(null);
    startTransition(async () => {
      try {
        const updated = await replyReviewRecord(ticket.id, { replyContent, operator: "人工处理" });
        setTicket(updated);
        setReplyContent(updated.replyDraft || replyContent);
      } catch (err) {
        setError(err instanceof Error ? err.message : "回复提交失败");
      }
    });
  };

  return (
    <AppShell title="反馈详情" subtitle="查看原始内容、AI 摘要、人工回复与处理记录。">
      <div className="grid gap-6 xl:grid-cols-[1.2fr_0.9fr]">
        <div className="space-y-6">
          <Card>
            <div className="p-6">
              <SectionLabel>AI 处理结果</SectionLabel>
              <div className="mt-5 space-y-5">
                <div className="rounded-3xl border border-border bg-background p-5">
                  <div className="text-xs uppercase tracking-[0.15em] text-muted-foreground">AI 摘要</div>
                  <p className="mt-3 text-sm leading-7 text-foreground">{ticket.summary}</p>
                </div>

                <div className="grid gap-4 md:grid-cols-2">
                  <InfoBox label="AI 分类建议" value={ticket.category} />
                  <InfoBox label="AI 处理优先级" value={ticket.priority} />
                  <InfoBox label="AI 情绪判断" value={ticket.sentiment} />
                </div>

                <div className="rounded-3xl border border-border bg-background p-5">
                  <div className="text-xs uppercase tracking-[0.15em] text-muted-foreground">AI 处理建议</div>
                  <p className="mt-3 text-sm leading-7 text-foreground">{ticket.suggestion}</p>
                </div>
              </div>
            </div>
          </Card>

          <Card>
            <div className="p-6">
              <SectionLabel>原始数据</SectionLabel>
              <div className="mt-5 grid gap-5">
                <div className="rounded-3xl border border-border bg-background p-5">
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge>{ticket.sourceLabel}</Badge>
                    <Badge tone={priorityTone(ticket.priority)}>{ticket.priority}</Badge>
                    <Badge tone={ticket.displayStatus === "待处理" ? "danger" : "success"}>{ticket.displayStatus}</Badge>
                    <Badge tone={summarySourceTone(ticket.summarySource)}>{ticket.summarySource || "unknown"}</Badge>
                  </div>
                  <p className="mt-3 text-sm leading-7 text-muted-foreground">{ticket.content}</p>
                </div>

                <div className="grid gap-4 md:grid-cols-2">
                  <InfoBox label="反馈用户" value={ticket.userName} />
                  <InfoBox label="反馈时间" value={ticket.createdAt} />
                </div>
              </div>
            </div>
          </Card>
        </div>

        <div className="space-y-6">
          <Card>
            <div className="p-6">
              <SectionLabel>人工回复</SectionLabel>
              <div className="mt-5 space-y-4">
                <div className="rounded-3xl border border-border bg-background p-5">
                  <div className="text-xs uppercase tracking-[0.15em] text-muted-foreground">建议回复</div>
                  <p className="mt-3 text-sm leading-7 text-foreground">{ticket.replySuggestion}</p>
                </div>
                <div className="rounded-3xl border border-border bg-white p-5">
                  <div className="text-xs uppercase tracking-[0.15em] text-muted-foreground">可编辑回复</div>
                  <textarea
                    value={replyContent}
                    onChange={(event) => setReplyContent(event.target.value)}
                    className="mt-3 min-h-40 w-full rounded-2xl border border-border bg-background p-4 text-sm leading-7 outline-none transition focus:border-accent focus:ring-2 focus:ring-accent/20"
                  />
                  {error ? <div className="mt-3 text-sm text-red-600">{error}</div> : null}
                  <div className="mt-4 flex gap-3">
                    <button
                      type="button"
                      onClick={handleSubmit}
                      disabled={isPending}
                      className="rounded-xl bg-gradient-to-r from-accent to-accent-secondary px-4 py-2 text-sm font-medium text-white shadow-accent disabled:opacity-60"
                    >
                      {isPending ? "提交中..." : "提交回复并标记已处理"}
                    </button>
                  </div>
                </div>
              </div>
            </div>
          </Card>

          <Card>
            <div className="p-6">
              <SectionLabel>处理记录</SectionLabel>
              <div className="mt-5 space-y-4">
                {processingRecords.length > 0 ? (
                  processingRecords.map((record) => <ProcessingRow key={record.id} record={record} />)
                ) : (
                  <div className="rounded-3xl border border-dashed border-border bg-background p-5 text-sm text-muted-foreground">
                    暂无处理记录
                  </div>
                )}
              </div>
            </div>
          </Card>
        </div>
      </div>
    </AppShell>
  );
}

function InfoBox({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-2xl border border-border bg-background p-4">
      <div className="text-xs uppercase tracking-[0.15em] text-muted-foreground">{label}</div>
      <div className="mt-2 text-sm text-foreground">{value}</div>
    </div>
  );
}

function ProcessingRow({ record }: { record: ReviewProcessingRecord }) {
  return (
    <div className="rounded-3xl border border-border bg-background p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="text-sm font-medium text-foreground">{record.operator}</div>
        <div className="text-xs uppercase tracking-[0.15em] text-muted-foreground">{record.createdAt}</div>
      </div>
      <div className="mt-3 text-sm text-foreground">
        状态：{record.fromStatus} → {record.toStatus}
      </div>
      <div className="mt-2 text-sm leading-7 text-muted-foreground">{record.note}</div>
      {record.replyContent ? <div className="mt-3 rounded-2xl bg-white p-3 text-sm leading-7 text-foreground">{record.replyContent}</div> : null}
    </div>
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
