export const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api/v1";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    cache: "no-store",
  });

  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `Request failed: ${response.status}`);
  }

  return response.json() as Promise<T>;
}

export type DashboardSummary = {
  total: number;
  pending_count: number;
  processed_count: number;
  high_priority_count: number;
  category_counts: Record<string, number>;
  status_counts: Record<string, number>;
  priority_counts: Record<string, number>;
  recent_trend: Array<{ date: string; pending: number; processed: number }>;
};

export type ReviewProcessingRecord = {
  id: number;
  reviewId: string;
  action: string;
  operator: string;
  note: string;
  replyContent: string;
  fromStatus: string;
  toStatus: string;
  createdAt: string;
};

export type ReviewRecord = {
  id: string;
  source: string;
  sourceLabel: string;
  userName: string;
  userId: string;
  userLevel: string;
  createdAt: string;
  updatedAt: string;
  displayStatus: string;
  title: string;
  content: string;
  rawContent: string;
  cleanedContent: string;
  summary: string;
  category: string;
  priority: "P0" | "P1" | "P2" | "P3";
  sentiment: string;
  status: string;
  suggestion: string;
  replySuggestion: string;
  needsHumanReview: boolean;
  replyDraft: string;
  summarySource: string;
  processingRecords?: ReviewProcessingRecord[];
};

export type ReviewRecordListResponse = {
  items: ReviewRecord[];
  total: number;
};

export type CategoryItem = {
  name: string;
  description: string;
};

export type ImportTask = {
  task_id: string;
  filename: string;
  status: "pending" | "processing" | "completed" | "failed" | "canceling" | "canceled";
  progress: number;
  total_rows: number;
  processed_rows: number;
  failed_rows: number;
  message: string;
  cancel_requested: boolean;
};

export async function getDashboardSummary() {
  return request<DashboardSummary>("/reviews/summary");
}

export async function getReviewRecords(params: Record<string, string | undefined>) {
  const query = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value && value !== "全部") {
      query.set(key, value);
    }
  });
  const suffix = query.toString() ? `?${query.toString()}` : "";
  return request<ReviewRecordListResponse>(`/reviews/records${suffix}`);
}

export async function getReviewRecord(id: string) {
  return request<ReviewRecord>(`/reviews/records/${id}`);
}

export async function patchReviewRecord(id: string, body: Partial<ReviewRecord>) {
  return request<ReviewRecord>(`/reviews/records/${id}`, {
    method: "PATCH",
    body: JSON.stringify(body),
  });
}

export async function replyReviewRecord(id: string, payload: { replyContent: string; operator?: string }) {
  return request<ReviewRecord>(`/reviews/records/${id}/reply`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function getReviewCategories() {
  return request<CategoryItem[]>("/reviews/categories");
}

export async function createReviewCategory(payload: CategoryItem) {
  return request<CategoryItem[]>("/reviews/categories", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function updateReviewCategory(name: string, payload: { description: string }) {
  return request<CategoryItem[]>(`/reviews/categories/${encodeURIComponent(name)}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export async function deleteReviewCategory(name: string) {
  return request<CategoryItem[]>(`/reviews/categories/${encodeURIComponent(name)}`, {
    method: "DELETE",
  });
}

export async function uploadReviewCsv(file: File) {
  const formData = new FormData();
  formData.append("file", file);

  const response = await fetch(`${API_BASE_URL}/reviews/import`, {
    method: "POST",
    body: formData,
    cache: "no-store",
  });

  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `Request failed: ${response.status}`);
  }

  return response.json() as Promise<ImportTask>;
}

export async function getImportTask(taskId: string) {
  return request<ImportTask>(`/reviews/import/${taskId}`);
}

export function createImportEventSource(taskId: string) {
  return new EventSource(`${API_BASE_URL}/reviews/import/${taskId}/events`);
}

export async function cancelImportTask(taskId: string) {
  return request<ImportTask>(`/reviews/import/${taskId}/cancel`, {
    method: "POST",
  });
}
