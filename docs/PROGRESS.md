# 项目进展记录

更新时间：2026-05-26

## 当前项目定位

项目名称：西邮手册：高校新生 RAG 智能问答与导办系统

项目目标：面向西安邮电大学新生入学、学籍、校园网、VPN、资源平台、图书馆等场景，构建一个可追溯、可评测、可演示的 RAG 问答与流程导办系统，用于 AI 应用开发实习项目展示。

## 当前技术栈

- Backend：Python、FastAPI
- Frontend：Vue3、TypeScript、Vite
- LLM：DeepSeek OpenAI-compatible API
- Embedding：阿里云百炼 `text-embedding-v4`
- Vector DB：Chroma local persistent mode
- Retrieval：Dense Retrieval、BM25、领域关键词召回、RRF 融合
- Rerank：Lightweight Rerank、Cross-Encoder Rerank
- Agent Integration：LangChain Adapter、MCP Server
- Document Processing：HTML、Markdown、PDF、DOCX、XLSX
- Multimodal：PDF 图片提取、VLM 图片描述、`image_refs` metadata
- Freshness：`crawled_at`、`content_hash`、`ttl_days`、fresh/stale/unknown 状态
- Test：pytest

## 已完成能力

### 1. MVP 闭环

- 已完成官方资料采集、文本清洗、语料构建、chunk 切分、Embedding、Chroma 入库、RAG 检索与问答。
- 后端服务可通过 FastAPI 启动。
- 前端可用于问答、导办、知识库管理、评测和 Freshness Skill 展示。

### 2. 数据源与知识库

当前知识库覆盖：

- 本科新生入学指南
- 继续教育新生入学须知
- 硕士研究生新生入学指南
- 本科生学籍管理办法
- 学籍身份信息修改或变更管理办法
- 校园网用户守则
- 校园网 VPN 使用说明
- 资源聚合平台操作指南
- 图书馆新生活动通知

当前构建结果：

```text
documents: 32
corpus_items: 45
chunks: 229
corpus_size: 约 8.3 万字
```

### 3. 检索链路

当前 RAG 检索链路：

```text
用户问题
  -> Chroma Dense Retrieval
  -> BM25 稀疏检索
  -> 领域关键词召回
  -> RRF 融合
  -> Lightweight Rerank
  -> Cross-Encoder Rerank
  -> Freshness 标注
  -> DeepSeek 生成答案
  -> 返回答案、引用来源、rerank 信息、freshness 状态
```

已增加容错：如果 Chroma 本地索引读取异常，系统会自动降级到 BM25 + 关键词召回，避免问答链路整体失败。

### 4. 结构感知切分

已将原始字符级切分升级为结构感知切分。

切分器支持识别：

- `一、二、三`
- `第 X 章 / 第 X 条`
- `（一）（二）`
- `1. / 1、`
- 报到、缴费、校园网、VPN、学籍、注意事项等业务标题

每个 chunk 会保留：

```text
section_title
section_path
section_index
section_chunk_index
chunk_type
```

短小相邻小节会合并，长段落使用滑窗兜底。

### 5. Cross-Encoder Rerank

已接入阿里云百炼 `qwen3-rerank`，用于对 RRF 融合后的候选 chunk 进行精排。

如果 rerank API 不可用，系统会回退到 lightweight rerank 结果。

### 6. LangChain Adapter

已新增 LangChain 适配层：

```text
backend/app/rag/langchain_adapter.py
```

能力：

- `get_relevant_documents()` 返回 `langchain_core.documents.Document`
- `invoke()` 返回 `answer / documents / citations / used_llm`

定位：核心 RAG 链路保持自研，LangChain 用作 Agent/Chain 生态适配层。

### 7. 多模态文档处理

已新增 PDF 多模态处理：

```text
backend/app/document/multimodal.py
```

能力：

- 使用 PyMuPDF 提取 PDF 内嵌图片
- 调用 VLM 生成中文图片描述
- 将图片描述追加进附件正文，使其可以被文本检索召回
- 通过 `image_refs` 与 chunk metadata 关联

注意：如果要让当前知识库真正包含最新图片描述，需要在配置 `VLM_API_KEY` 后重新执行爬取和入库。

### 8. Freshness Skill

已完成 MVP 级别 Freshness Skill。

记录字段：

```text
crawled_at
content_hash
ttl_days
```

状态：

```text
fresh
stale
unknown
```

接口：

```text
POST /api/admin/check-freshness
POST /api/admin/refresh-sources
```

脚本：

```text
scripts/check_freshness.py
```

当前检查结果：

```text
total: 29
fresh: 29
stale: 0
unknown: 0
```

### 9. MCP Server

已实现 MCP Server：

```text
backend/app/mcp_server.py
```

当前 MCP tools：

```text
xiyou_search
xiyou_answer
xiyou_guide
xiyou_knowledge_stats
xiyou_eval_summary
```

### 10. 自动化评测

已构建问答评测集：

```text
data/eval/questions.jsonl
```

覆盖问题类型：

- 本科新生报到
- 继续教育新生入学
- 研究生入学
- 学籍管理
- 校园网
- VPN
- 资源聚合平台
- 图书馆

当前评测集规模：

```text
eval_questions: 30
source_hit_rate: 80.00%
keyword_hit_rate: 86.67%
```

### 11. 前端

前端框架：Vue3，不是 React。

已支持：

- 问答界面
- 引用来源展示
- Freshness 状态展示
- 知识库统计
- 导办事项
- 后台任务按钮
- 自动评测结果展示

当前前端地址：

```text
http://127.0.0.1:5174
```

注意：本机 `5173` 端口可能被另一个项目占用，当前项目主要查看 `5174`。

## 当前运行与验证状态

后端：

```text
http://127.0.0.1:8000
GET /health -> ok
```

前端：

```text
http://127.0.0.1:5174
```

最近一次验证结果：

```text
pytest: 18 passed
frontend build: passed
backend health: ok
indexed chunks: 229
```

## 常用命令

安装依赖：

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

重新采集：

```powershell
.\.venv\Scripts\python.exe scripts\crawl_xupt_sources.py
```

重新构建语料：

```powershell
.\.venv\Scripts\python.exe scripts\build_rag_corpus.py
```

重新入库：

```powershell
.\.venv\Scripts\python.exe scripts\index_chunks_to_chroma.py
```

检查 Freshness：

```powershell
.\.venv\Scripts\python.exe scripts\check_freshness.py
```

运行评测：

```powershell
.\.venv\Scripts\python.exe scripts\eval_rag.py
```

运行测试：

```powershell
.\.venv\Scripts\pytest.exe -q
```

启动后端：

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

启动前端：

```powershell
cd frontend
npm run dev
```

前端构建：

```powershell
cd frontend
npm run build
```

## 当前简历推荐表述

推荐项目名称：

```text
西邮手册：高校新生知识库 RAG 问答与导办系统
```

推荐描述：

```text
面向高校新生入学、学籍、校园网、VPN、资源平台等高频咨询场景，设计并实现一套可追溯 RAG 智能问答与流程导办系统。系统支持官方网页与附件数据采集、Markdown/PDF/DOCX/XLSX 文档摄取、结构感知切分、混合检索、Cross-Encoder 重排序、DeepSeek 问答生成、MCP 工具调用、查询链路 tracing、Freshness Skill 与自动化评测，并提供 Vue3 前端用于问答、导办和知识库管理。
```

重点亮点：

- 结构感知切分，而不是简单字符切分
- BM25 + Dense + RRF + Cross-Encoder rerank
- Freshness Skill 保证资料新鲜度可见
- 多模态 PDF 图片描述入库
- MCP tools 支持外部 Agent 接入
- pytest 与评测集形成质量闭环

## 下一步建议

优先级从高到低：

1. 修复历史测试文件和部分后端模块中的中文乱码，提升项目展示质量。
2. 继续扩充图书馆、财务缴费、宿舍管理等高价值官方数据源，把语料规模提升到 10 万字以上。
3. 优化评测集中的 expected_source 和同义关键词，减少合理召回被误判为失败的情况。
4. 在前端引用卡片中展示 `section_title` 和 `section_path`，让结构感知切分效果更直观。
5. 如需进一步企业化，可增加 ETag / Last-Modified 级别的真实源站新鲜度校验。

