"use client";

import { useEffect, useState } from "react";
import {
  cancelImportTask,
  createImportEventSource,
  getImportTask,
  getReviewRecords,
  type ImportTask,
  type ReviewRecord,
  uploadReviewCsv,
} from "@/lib/api";

export function ImportWorkspace() {
  const [file, setFile] = useState<File | null>(null);
  const [task, setTask] = useState<ImportTask | null>(null);
  const [records, setRecords] = useState<ReviewRecord[]>([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [canceling, setCanceling] = useState(false);

  useEffect(() => {
    if (!task?.task_id) return;

    let alive = true;
    const source = createImportEventSource(task.task_id);

    const syncTask = async () => {
      try {
        const latest = await getImportTask(task.task_id);
        if (alive) setTask(latest);
        if (latest.status === "completed" || latest.status === "failed" || latest.status === "canceled") {
          if (alive) {
            source.close();
            void loadRecords();
          }
        }
      } catch {
        // Ignore polling hiccups; SSE may still recover.
      }
    };

    source.addEventListener("progress", (event) => {
      const payload = JSON.parse((event as MessageEvent).data) as ImportTask;
      if (!alive) return;
      setTask(payload);
      if (payload.status === "completed" || payload.status === "failed" || payload.status === "canceled") {
        source.close();
        void loadRecords();
      }
    });
    source.onerror = () => {
      if (alive) {
        void syncTask();
      }
    };

    const pollId = window.setInterval(syncTask, 1200);
    void syncTask();

    return () => {
      alive = false;
      source.close();
      window.clearInterval(pollId);
    };
  }, [task?.task_id]);

  async function loadRecords() {
    const response = await getReviewRecords({ limit: "100" });
    setRecords(response.items);
  }

  async function handleUpload() {
    if (!file) return;
    setError("");
    setLoading(true);
    setCanceling(false);
    try {
      const nextTask = await uploadReviewCsv(file);
      setTask(nextTask);
      await loadRecords();
    } catch (err) {
      setError(err instanceof Error ? err.message : "上传失败");
    } finally {
      setLoading(false);
    }
  }

  async function handleCancel() {
    if (!task?.task_id) return;
    setError("");
    setCanceling(true);
    try {
      const nextTask = await cancelImportTask(task.task_id);
      setTask(nextTask);
    } catch (err) {
      setError(err instanceof Error ? err.message : "中止失败");
    } finally {
      setCanceling(false);
    }
  }

  const isRunning = task?.status === "processing" || task?.status === "canceling";
  const canCancel = task ? ["pending", "processing", "canceling"].includes(task.status) : false;
  const statusLabel =
    task?.status === "canceled"
      ? "已中止"
      : task?.status === "canceling"
        ? "正在中止"
        : task?.status === "completed"
          ? "已完成"
          : task?.status === "failed"
            ? "已失败"
            : task?.status === "processing"
              ? "处理中"
              : "等待开始";

  const progressWidth = task
    ? Math.max(task.progress, task.status === "processing" && task.progress === 0 ? 6 : 0)
    : 0;

  return (
    <div className="mt-5 space-y-5">
      <div className="rounded-3xl border border-dashed border-border bg-muted/40 p-8 text-center">
        <div className="text-lg font-medium text-foreground">拖拽 CSV 文件到这里</div>
        <div className="mt-2 text-sm text-muted-foreground">支持 reviewId / content / score 三列结构</div>
        <input
          type="file"
          accept=".csv,text/csv"
          className="mt-6 w-full text-sm text-muted-foreground file:mr-4 file:rounded-xl file:border-0 file:bg-accent file:px-4 file:py-2 file:text-sm file:font-medium file:text-white hover:file:bg-accent/90"
          onChange={(event) => setFile(event.target.files?.[0] ?? null)}
        />
        <div className="mt-5 flex flex-wrap justify-center gap-3">
          <button
            onClick={handleUpload}
            disabled={!file || loading || isRunning}
            className="inline-flex rounded-xl bg-gradient-to-r from-accent to-accent-secondary px-5 py-3 text-sm font-medium text-white shadow-accent disabled:opacity-60"
          >
            {loading ? "上传中..." : "开始导入"}
          </button>
          <button
            onClick={handleCancel}
            disabled={!canCancel || canceling}
            className="inline-flex rounded-xl border border-red-200 bg-white px-5 py-3 text-sm font-medium text-red-600 disabled:opacity-60"
          >
            {canceling ? "中止中..." : "中止导入"}
          </button>
        </div>
      </div>

      {task ? (
        <div className="rounded-3xl border border-border bg-background p-5">
          <div className="flex items-center justify-between gap-4">
            <div>
              <div className="text-xs uppercase tracking-[0.15em] text-muted-foreground">任务进度</div>
              <div className="mt-2 text-sm text-foreground">
                {statusLabel} · {task.message}
              </div>
            </div>
            <div className="text-sm text-muted-foreground">
              {task.processed_rows}/{task.total_rows}
            </div>
          </div>
          <div className="mt-4 h-3 overflow-hidden rounded-full bg-slate-200">
            <div
              className={`h-full rounded-full bg-gradient-to-r from-accent to-accent-secondary transition-all ${
                task.progress === 0 && (task.status === "pending" || task.status === "processing") ? "animate-pulse" : ""
              }`}
              style={{ width: `${progressWidth}%` }}
            />
          </div>
          <div className="mt-3 text-xs text-muted-foreground">{task.progress.toFixed(2)}%</div>
          {task.status === "pending" ? <div className="mt-2 text-xs text-muted-foreground">文件已上传，正在排队解析。</div> : null}
          {task.status === "processing" && task.progress === 0 ? (
            <div className="mt-2 text-xs text-muted-foreground">首批数据处理中，请稍候。</div>
          ) : null}
          {task.cancel_requested ? <div className="mt-2 text-xs text-red-500">已请求中止，任务将尽快停止。</div> : null}
        </div>
      ) : null}

      {error ? <div className="rounded-2xl border border-red-200 bg-red-50 p-4 text-sm text-red-600">{error}</div> : null}

      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <div className="text-sm font-medium text-foreground">导入结果列表</div>
          <button onClick={loadRecords} className="rounded-xl border border-border bg-white px-4 py-2 text-sm text-foreground">
            刷新列表
          </button>
        </div>
        <div className="space-y-3">
          {records.map((item) => (
            <div key={item.id} className="rounded-2xl border border-border bg-white p-4">
              <div className="flex items-center justify-between gap-4">
                <div className="min-w-0">
                  <div className="font-medium text-foreground">{item.title}</div>
                  <div className="mt-2 text-sm leading-6 text-muted-foreground">{item.summary}</div>
                </div>
                <div className="text-right text-xs text-muted-foreground">
                  <div>{item.category}</div>
                  <div className="mt-1">{item.createdAt}</div>
                </div>
              </div>
            </div>
          ))}
          {records.length === 0 ? <div className="text-sm text-muted-foreground">暂无导入结果</div> : null}
        </div>
      </div>
    </div>
  );
}
