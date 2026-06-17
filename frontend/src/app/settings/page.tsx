import { AppShell } from "@/components/shell";
import { Badge, Card, SectionLabel } from "@/components/ui";
import { getReviewCategories } from "@/lib/api";
import { CategoryManager } from "./category-manager";

export default async function SettingsPage() {
  const categories = await getReviewCategories();

  return (
    <AppShell title="系统设置" subtitle="管理评论分类体系，并为队列筛选提供统一口径。">
      <div className="grid gap-6 xl:grid-cols-[0.85fr_1.15fr]">
        <Card>
          <div className="p-6">
            <SectionLabel>新增分类</SectionLabel>
            <div className="mt-5 space-y-4">
              <p className="text-sm leading-7 text-muted-foreground">
                这里的分类会同步到队列筛选和分类建议的候选项中。
              </p>
              <div className="rounded-3xl border border-border bg-background p-4">
                <Badge tone="accent">实时联动</Badge>
                <p className="mt-3 text-sm leading-7 text-muted-foreground">
                  保存后会直接调用后端分类接口，刷新设置页后即可看到最新结果。
                </p>
              </div>
            </div>
          </div>
        </Card>

        <Card>
          <div className="p-6">
            <SectionLabel>分类管理</SectionLabel>
            <div className="mt-5">
              <CategoryManager initialCategories={categories} />
            </div>
          </div>
        </Card>
      </div>
    </AppShell>
  );
}
