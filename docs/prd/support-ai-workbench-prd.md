# PRD: Support AI Workbench

## 1. 文档信息

- 产品名称：Support AI Workbench
- 文档类型：PRD
- 当前版本：V0.4
- 状态：开发中
- 目标形态：Web 应用

## 2. 产品概述

Support AI Workbench 是一套面向应用商店评论、客服工单和用户反馈的 AI 辅助审核运营工作台。系统的目标不是替代人工，而是把高频、重复、低价值的文本阅读和初步判断交给 AI 与规则引擎完成，再由人工在详情页做最终确认、回复和结论收口。

当前版本已经具备一条完整的数据闭环：
- 导入文本或 CSV 文件
- 后端清洗并识别噪声、无意义内容
- AI 生成中文摘要、分类建议、处理建议
- 列表页按 AI 结果展示任务
- 详情页展示 AI 结果、原始内容、建议回复和处理记录
- 人工回复后写入处理状态与历史记录

## 3. 目标与非目标

### 3.1 目标

- 降低人工逐条阅读评论的成本
- 统一评论分类、摘要和回复口径
- 让人工只处理需要判断边界的样本和最终确认
- 让每条任务都可追溯 AI 来源、兜底来源和人工处理历史

### 3.2 非目标

- 不做复杂审批流
- 不做多级权限体系
- 不做深度 BI 分析平台
- 不做完整知识库自动问答系统

## 4. 产品定位

本产品定位为“AI 辅助分类与审核运营台”。

系统负责：
- 清洗与规范化输入数据
- 识别无意义文本、闲聊、噪声内容
- 为每条记录生成中文摘要
- 为每条记录生成分类建议、优先级和回复建议
- 记录人工回复和处理轨迹

人工负责：
- 确认 AI 分类和建议回复
- 修改建议回复
- 标记已处理
- 回溯操作历史

## 5. 用户角色

- 一线客服或支持工程师：查看待处理任务，快速确认并回复
- 客服主管或质检负责人：查看任务分布、分类结果、待处理和已处理情况
- 产品或运营人员：查看高频主题和用户反馈趋势

## 6. 当前技术栈

### 6.1 前端

- Next.js
- React
- TypeScript
- Node.js 生态

### 6.2 后端

- FastAPI：HTTP API 与接口路由
- Uvicorn：ASGI 启动与开发服务
- SQLAlchemy 2.x：ORM 与数据库访问
- Pydantic / Pydantic Settings：入参校验与配置管理
- psycopg2-binary：PostgreSQL 驱动
- python-multipart：文件上传

### 6.3 AI 能力

- OpenAI Python SDK
- 兼容模式接入 DashScope / 通义千问兼容接口
- 默认模型：`qwen-plus`
- 默认温度：`0.1`
- 请求超时：`30s`

### 6.4 存储与部署

- PostgreSQL 作为主数据存储
- CSV 作为批量导入载体
- Docker Compose 启动数据库

## 7. 核心数据链路

当前实现的核心不是页面，而是数据处理链路。产品的所有页面和接口都应该围绕这条链路展开。

### 7.1 导入链路

1. 用户上传 CSV 或文本文件
2. 后端读取文件并识别编码
3. 后端判断是否存在表头
4. 如果存在表头，则按字段名读取
5. 如果不存在表头，则按列位读取
6. 第一列作为 `userId`
7. 第二列优先作为 `content`
8. 第三列优先作为 `score`
9. 每次导入生成独立的 `task_id`
10. 每条记录的主键带上批次前缀，避免覆盖历史数据

### 7.2 清洗链路

在进入 AI 分析前，后端先做基础文本清洗：
- 去除零宽字符
- 统一空白字符
- 去除 URL
- 去除重复字符
- 识别过短文本
- 识别纯符号文本
- 识别明显噪声内容

清洗逻辑当前由 `review_cleaner.py` 实现，核心输出包括：
- `cleaned_content`
- `content_length`
- `is_noise`
- `noise_reason`

### 7.3 AI 分析链路

清洗后的文本进入 AI 分类服务，返回结构化结果：
- 中文摘要 `summary`
- 分类 `category`
- 优先级 `priority`
- 情绪 `sentiment`
- 建议回复 `reply_suggestion`
- 解释原因 `reason`
- 附加信息 `extra_data`

当前约束：
- `summary` 必须是中文概述，不能逐字抄原文
- `summary` 不应写成“反馈了什么问题”这类分析句式
- `reply_suggestion` 为空时，后端会按分类自动补一条中文回复
- AI 失败时，进入规则兜底

### 7.4 规则兜底链路

当模型不可用、返回异常或内容不符合要求时，系统使用规则引擎兜底：
- 关键词匹配分类
- 按 score 推断情绪和优先级
- 按分类生成中文摘要
- 按分类生成基础回复建议
- 标记 `summary_source = fallback_error` 或 `heuristic`

规则实现当前位于 `review_rules.py`，主要匹配方向包括：
- 技术故障与 Bug
- 广告与商业化体验
- 产品功能与用户体验
- 本地化与区域内容
- 无意义 / 闲聊

### 7.5 入库链路

每条处理结果会写入数据库，保存：
- 原始内容
- 清洗后内容
- AI 摘要
- 分类
- 优先级
- 情绪
- 建议回复
- 人工回复草稿
- 处理状态
- 处理记录
- AI 结果来源

## 8. 数据模型

### 8.1 评论记录 `app_review_records`

建议保留字段：
- `review_id`
- `source`
- `source_label`
- `user_name`
- `user_id`
- `user_level`
- `created_at`
- `updated_at`
- `display_status`
- `title`
- `content`
- `raw_content`
- `cleaned_content`
- `score`
- `summary`
- `category`
- `priority`
- `sentiment`
- `status`
- `suggestion`
- `reply_suggestion`
- `reply_draft`
- `needs_human_review`
- `reason`
- `extra_data`

### 8.2 导入任务 `import_tasks`

建议保留字段：
- `task_id`
- `filename`
- `status`
- `progress`
- `total_rows`
- `processed_rows`
- `failed_rows`
- `message`
- `result_total`
- `raw_payload`

### 8.3 处理记录 `review_processing_records`

建议保留字段：
- `id`
- `review_id`
- `action`
- `operator`
- `note`
- `reply_content`
- `from_status`
- `to_status`
- `created_at`

### 8.4 分类表 `review_categories`

建议保留字段：
- `name`
- `description`
- `enabled`
- `created_at`
- `updated_at`

## 9. AI 与规则实现说明

### 9.1 AI 服务接入方式

当前后端通过 OpenAI Python SDK 调用兼容模式接口，底层指向 DashScope 兼容地址。

实现要点：
- 使用 `OpenAI(...)` 客户端
- `base_url` 由 `DASHSCOPE_BASE_URL` 或 `DASHSCOPE_WORKSPACE_ID` 推导
- `max_retries=0`，失败后直接走兜底
- 使用 `stream=False` 获取完整 JSON
- `temperature=0.1` 保持输出稳定

### 9.2 Prompt 设计原则

系统提示词强调：
- 只输出合法 JSON
- 摘要必须是中文概述
- 分类必须从允许列表中选择
- 情绪必须使用固定枚举
- 无意义内容要归为“无意义/闲聊”
- 不要输出 Markdown

### 9.3 结果修正逻辑

模型返回后，后端会做二次修正：
- 分类不合法时改为默认分类
- 摘要为空或与原文过于相似时，改用截断内容或规则摘要
- 回复建议为空时，用分类规则补齐
- 任意异常都进入规则兜底

### 9.4 噪声识别策略

当前噪声识别不依赖模型，优先在清洗阶段完成，降低 AI 调用成本。

典型判定包括：
- 内容为空
- 内容过短
- 纯符号
- 重复字符过多
- 文本中几乎全是数字
- 低语义密度短英文

### 9.5 分类规则

当前类别体系至少包括：
- 技术故障与 Bug
- 广告与商业化体验
- 产品功能与用户体验
- 本地化与区域内容
- 无意义 / 闲聊

## 10. 页面功能

### 10.1 首页

- 展示系统概览
- 展示待处理数量、已处理数量和高优先级数量
- 展示分类分布和任务入口

### 10.2 导入页

- 支持上传 CSV
- 支持显示导入进度
- 支持查看导入任务结果
- 支持查看导入后的记录列表

### 10.3 任务列表页

- 支持按分类筛选
- 支持按状态筛选
- 支持按优先级筛选
- 支持关键词搜索
- 支持卡片式展示 AI 摘要
- 支持展示 AI 来源标签，便于排查是模型结果还是兜底结果

### 10.4 详情页

- 同时展示原始内容与 AI 处理结果
- 展示建议回复和可编辑回复
- 展示人工回复后的状态与历史记录
- 展示 AI 摘要来源标签

### 10.5 设置页

- 管理分类列表
- 支持分类新增、编辑、删除

## 11. API 概览

### 11.1 概览

- `GET /api/v1/reviews/summary`

### 11.2 列表

- `GET /api/v1/reviews/records`
- 支持 `category`
- 支持 `status`
- 支持 `priority`
- 支持 `query`
- 支持 `limit`

### 11.3 详情

- `GET /api/v1/reviews/records/{id}`
- `PATCH /api/v1/reviews/records/{id}`

### 11.4 回复

- `POST /api/v1/reviews/records/{id}/reply`

### 11.5 分类

- `GET /api/v1/reviews/categories`
- `POST /api/v1/reviews/categories`
- `PATCH /api/v1/reviews/categories/{name}`
- `DELETE /api/v1/reviews/categories/{name}`

### 11.6 导入

- `POST /api/v1/reviews/import`
- `GET /api/v1/reviews/import/{task_id}`
- `GET /api/v1/reviews/import/{task_id}/events`
- `POST /api/v1/reviews/import-text`

## 12. 数据处理细节

### 12.1 CSV 解析策略

后端会先判断是否存在表头：
- 如果存在表头，按列名读取
- 如果不存在表头，按列位回退读取
- 第一列默认映射到用户标识
- 第二列默认映射到内容
- 第三列默认映射到评分

这类策略适用于来源不统一的导入文件，避免因为列名差异导致导入失败。

### 12.2 评分与情绪映射

当前默认映射逻辑：
- `score <= 2`：负向
- `score == 3`：中性
- `score >= 4`：正向

优先级默认逻辑：
- 噪声内容：`P3`
- `score <= 1`：`P0`
- `score == 2`：`P1`
- `score == 3`：`P2`
- `score >= 4`：`P3`

### 12.3 摘要生成规则

摘要生成分三层：
1. 优先使用模型返回摘要
2. 若模型摘要异常，退回规则摘要
3. 若内容过短或为空，返回固定兜底文案

摘要要求：
- 必须中文
- 必须比原文更短
- 必须可直接给审核人员快速扫读

### 12.4 来源标记

为了便于排查，摘要来源会被写入 `extra_data.summary_source`：
- `ai`
- `heuristic`
- `fallback_error`

同时，模型异常信息会写入 `extra_data.openai_error`，便于定位调用失败原因。

### 12.5 批次隔离

每次导入都会生成独立 `task_id`，并把批次信息带入记录主键或外部标识，避免：
- 重复导入覆盖历史数据
- 多个导入文件互相污染
- 后续无法按批次回溯处理结果

## 13. 风险与对策

- AI 误判：保留人工最终确认
- AI 返回空结果：规则兜底并标记来源
- 导入字段不规范：支持无表头 CSV 和按位置映射
- 批次覆盖：通过批次前缀避免 ID 冲突
- 摘要过于原文：后端校验并重写为更短中文概述

## 14. 版本规划

### V0.4

- 增加技术方案与数据处理细节
- 明确当前技术栈
- 完善 AI 兜底与来源标记
- 完善详情页处理记录

### V0.5

- 更稳定的批量导入预览
- 更细的异常统计与导出
- 更丰富的趋势分析

## 15. 结论

当前版本的核心价值是：
- 用 AI 前置自动化“读、分、写摘要、写建议回复”
- 用人工保留最终判断和处理闭环
- 用来源标签和处理记录保证可追溯

这不是一个“全自动处理系统”，而是一个“AI 辅助的人机协作审核运营台”。
