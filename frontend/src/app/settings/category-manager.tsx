"use client";

import { useMemo, useState, useTransition } from "react";
import { useRouter } from "next/navigation";
import { API_BASE_URL, CategoryItem } from "@/lib/api";
import { Badge } from "@/components/ui";

export function CategoryManager({ initialCategories }: { initialCategories: CategoryItem[] }) {
  const router = useRouter();
  const [categories, setCategories] = useState(initialCategories);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [pending, startTransition] = useTransition();

  const sorted = useMemo(() => categories.slice(), [categories]);

  async function refreshCategories() {
    const response = await fetch(`${API_BASE_URL}/reviews/categories`, { cache: "no-store" });
    const nextCategories = (await response.json()) as CategoryItem[];
    setCategories(nextCategories);
    router.refresh();
  }

  async function handleCreate() {
    if (!name.trim()) return;
    await fetch(`${API_BASE_URL}/reviews/categories`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name: name.trim(), description: description.trim() }),
    });
    setName("");
    setDescription("");
    await refreshCategories();
  }

  async function handleSave(item: CategoryItem, nextDescription: string) {
    await fetch(`${API_BASE_URL}/reviews/categories/${encodeURIComponent(item.name)}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ description: nextDescription }),
    });
    await refreshCategories();
  }

  async function handleDelete(item: CategoryItem) {
    await fetch(`${API_BASE_URL}/reviews/categories/${encodeURIComponent(item.name)}`, {
      method: "DELETE",
    });
    await refreshCategories();
  }

  return (
    <div className="space-y-4">
      <div className="space-y-3 rounded-3xl border border-border bg-white p-4">
        <InputField label="分类名称" value={name} onChange={setName} placeholder="例如：技术故障与Bug" />
        <InputField label="分类说明" value={description} onChange={setDescription} placeholder="描述该分类包含哪些问题" textarea />
        <button
          onClick={() => startTransition(() => void handleCreate())}
          className="w-full rounded-xl bg-gradient-to-r from-accent to-accent-secondary px-4 py-3 text-sm font-medium text-white shadow-accent disabled:opacity-60"
          disabled={pending}
        >
          {pending ? "保存中..." : "创建分类"}
        </button>
      </div>

      <div className="space-y-4">
        {sorted.map((category) => (
          <EditableCategoryCard
            key={category.name}
            item={category}
            onSave={(nextDescription) => startTransition(() => void handleSave(category, nextDescription))}
            onDelete={() => startTransition(() => void handleDelete(category))}
          />
        ))}
      </div>
    </div>
  );
}

function EditableCategoryCard({
  item,
  onSave,
  onDelete,
}: {
  item: CategoryItem;
  onSave: (nextDescription: string) => void;
  onDelete: () => void;
}) {
  const [description, setDescription] = useState(item.description);

  return (
    <div className="rounded-3xl border border-border bg-background p-4">
      <div className="flex items-start justify-between gap-4">
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2">
            <div className="font-medium text-foreground">{item.name}</div>
            <Badge tone="accent">启用</Badge>
          </div>
          <textarea
            value={description}
            onChange={(event) => setDescription(event.target.value)}
            className="mt-3 min-h-24 w-full rounded-2xl border border-border bg-white p-3 text-sm leading-7 outline-none focus:border-accent focus:ring-2 focus:ring-accent/20"
          />
        </div>
        <div className="flex shrink-0 flex-col gap-2">
          <button
            onClick={() => onSave(description)}
            className="rounded-xl border border-border bg-white px-3 py-2 text-xs font-medium text-foreground"
          >
            保存
          </button>
          <button
            onClick={onDelete}
            className="rounded-xl border border-border bg-white px-3 py-2 text-xs font-medium text-foreground"
          >
            删除
          </button>
        </div>
      </div>
    </div>
  );
}

function InputField({
  label,
  value,
  onChange,
  placeholder,
  textarea = false,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  placeholder: string;
  textarea?: boolean;
}) {
  return (
    <div>
      <div className="mb-2 text-sm font-medium text-foreground">{label}</div>
      {textarea ? (
        <textarea
          value={value}
          onChange={(event) => onChange(event.target.value)}
          placeholder={placeholder}
          className="min-h-24 w-full rounded-2xl border border-border bg-white px-4 py-3 text-sm outline-none transition focus:border-accent focus:ring-2 focus:ring-accent/20"
        />
      ) : (
        <input
          value={value}
          onChange={(event) => onChange(event.target.value)}
          placeholder={placeholder}
          className="w-full rounded-2xl border border-border bg-white px-4 py-3 text-sm outline-none transition focus:border-accent focus:ring-2 focus:ring-accent/20"
        />
      )}
    </div>
  );
}
