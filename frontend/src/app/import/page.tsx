import { AppShell } from "@/components/shell";
import { Card, SectionLabel } from "@/components/ui";
import { ImportWorkspace } from "./workspace";

export default function ImportPage() {
  return (
    <AppShell title="导入文本" subtitle="支持 CSV 文件上传，上传后显示处理进度，并在完成后展示处理结果列表。">
      <div className="grid gap-6 lg:grid-cols-[1fr_0.9fr]">
        <Card>
          <div className="p-6">
            <SectionLabel>Upload</SectionLabel>
            <ImportWorkspace />
          </div>
        </Card>
        <Card>
          <div className="p-6">
            <SectionLabel>Processing</SectionLabel>
            <div className="mt-5 space-y-4 text-sm leading-7 text-muted-foreground">
              <p>1. 解析 CSV 文件中的 reviewId、content 和 score。</p>
              <p>2. 逐条调用后端 AI 流程进行清洗、分类和建议生成。</p>
              <p>3. 前端通过 SSE 实时显示导入进度。</p>
              <p>4. 处理完成后自动刷新结果列表。</p>
            </div>
          </div>
        </Card>
      </div>
    </AppShell>
  );
}
