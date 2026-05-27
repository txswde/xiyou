# Xiyou Manual: RAG 新生问答与导办系统

面向西安邮电大学新生的 RAG 智能问答与流程导办系统。项目实现了从官方资料采集、附件解析、语料切分、向量入库、混合检索、DeepSeek 问答、MCP 工具调用到自动化评测的后端闭环，并提供 Vue3 前端管理与演示界面。

## Demo 截图

![西邮手册 RAG 问答演示](docs/assets/demo-chat.png)

推荐演示问题：

```text
校外使用 VPN 访问校园网资源需要什么账号？
```

该问题可以同时展示 RAG 回答、引用来源、BM25/Dense/RRF/rerank/CE 分数、`section_path` 和 freshness 状态。

## 技术栈

- Backend: FastAPI
- Frontend: Vue3 + TypeScript + Vite
- LLM: DeepSeek OpenAI-compatible API
- Embedding: 阿里云百炼 `text-embedding-v4`
- Vector DB: Chroma local persistent mode
- Retrieval: Dense Retrieval + BM25 + RRF + Cross-Encoder rerank
- Agent Integration: LangChain Adapter + MCP Server
- Multimodal: PyMuPDF PDF 图片提取 + VLM 图片描述
- Test: pytest

## 已实现能力

- 官方网页采集、附件识别与下载
- HTML 正文清洗，Markdown/PDF/DOCX/XLSX 文本解析
- PDF 内嵌图片提取，调用 VLM 生成中文图片描述，并写入可检索语料
- `documents.jsonl`、`corpus.jsonl`、`chunks.jsonl` 自动构建，支持结构感知切分与章节 metadata
- 阿里云百炼 Embedding 接入，本地 Chroma 持久化入库
- BM25 稀疏检索、Dense 向量检索、领域关键词召回
- RRF 多路召回融合、轻量 rerank、Cross-Encoder rerank
- DeepSeek RAG 问答，返回答案、引用来源和命中信息
- 查询链路 tracing，写入 `logs/traces.jsonl`
- Freshness Skill：记录 `crawled_at`、`content_hash`、`ttl_days`，检索结果返回资料新鲜度状态
- LangChain Adapter，输出 `langchain_core.documents.Document`
- MCP tools：检索、问答、导办、知识库统计、评测摘要
- 自动评测集与 pytest 测试

## 快速开始

克隆仓库后进入项目目录：

```powershell
git clone https://github.com/txswde/xiyou.git
cd xiyou
```

后端环境：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

前端依赖：

```powershell
cd frontend
npm install
cd ..
```

复制配置模板：

```powershell
Copy-Item .env.example .env
```

编辑 `.env` 或在当前终端设置环境变量。不要把真实 Key 提交进仓库：

```powershell
$env:QWEN_API_KEY="your-qwen-key"
$env:DEEPSEEK_API_KEY="your-deepseek-key"
$env:VLM_API_KEY="your-vlm-key"
$env:DEBUG_API_URL="https://dashscope.aliyuncs.com/compatible-mode/v1"
$env:EMBEDDING_MODEL="text-embedding-v4"
```

如需避免 VLM 调用成本，可关闭多模态图片描述：

```powershell
$env:MULTIMODAL_ENABLED="false"
```

## 配置说明

| 配置项 | 说明 | 是否必需 |
| --- | --- | --- |
| `DEEPSEEK_API_KEY` | DeepSeek 问答生成 API Key | 推荐配置；不配置时返回检索式兜底回答 |
| `DEEPSEEK_BASE_URL` | DeepSeek OpenAI-compatible API 地址 | 默认 `https://api.deepseek.com` |
| `QWEN_API_KEY` | 阿里云百炼通用 Key，可用于 Embedding / rerank / VLM | 推荐配置 |
| `EMBEDDING_API_KEY` | 单独的 Embedding Key；为空时使用 `QWEN_API_KEY` | 二选一 |
| `EMBEDDING_MODEL` | Embedding 模型 | 默认 `text-embedding-v4` |
| `CROSS_ENCODER_ENABLED` | 是否启用 Cross-Encoder rerank | 默认 `true` |
| `RERANK_API_KEY` | 单独的 rerank Key；为空时使用 `QWEN_API_KEY` | 可选 |
| `VLM_API_KEY` | PDF 图片描述模型 Key；为空时使用 `QWEN_API_KEY` | 多模态重建时需要 |
| `MULTIMODAL_ENABLED` | 是否启用 PDF 图片描述 | 演示可设为 `false` 降低成本 |
| `CHROMA_PATH` | Chroma 本地索引目录 | 默认 `data/chroma` |
| `CRAWLER_DELAY_SECONDS` | 爬虫请求间隔 | 默认 `1.0` |

## 仓库数据说明

GitHub 仓库默认包含：

- `data/processed/*.jsonl`：已清洗和切分后的演示语料。
- `data/eval/*.jsonl`：评测集与最近一次评测结果。
- `data/procedures/procedures.json`：流程导办示例数据。
- `docs/assets/demo-chat.png`：README 演示截图。

GitHub 仓库默认不包含：

- `.venv/`、`frontend/node_modules/`：本地依赖目录。
- `data/raw/`：原始网页、PDF、图片等采集数据，体积较大。
- `data/chroma/`、`data/qdrant_local/`：本地向量索引，可通过脚本重建。
- `logs/`、`tmp/`：运行日志和临时文件。

## 数据构建

如果只想运行演示，仓库内已经包含处理后的 `chunks.jsonl`，只需执行向量入库：

```powershell
.\.venv\Scripts\python.exe scripts\index_chunks_to_chroma.py
```

如果需要从官方来源重新采集、清洗、切分、入库，按顺序执行：

```powershell
.\.venv\Scripts\python.exe scripts\crawl_xupt_sources.py
.\.venv\Scripts\python.exe scripts\build_rag_corpus.py
.\.venv\Scripts\python.exe scripts\index_chunks_to_chroma.py
.\.venv\Scripts\python.exe scripts\eval_rag.py
```

## 启动服务

后端：

```powershell
.\.venv\Scripts\uvicorn.exe backend.app.main:app --reload
```

前端：

```powershell
cd frontend
npm run dev
```

健康检查：

```text
http://127.0.0.1:8000/health
http://127.0.0.1:5173/
```

如果本机已有其他 Vite 服务占用端口，Vite 可能自动切换到 `5174`，以终端输出为准。

## API 示例

检索：

```powershell
Invoke-RestMethod -Uri http://127.0.0.1:8000/api/search `
  -Method Post `
  -ContentType "application/json" `
  -Body '{"query":"校外使用 VPN 访问校园网资源需要什么账号？","limit":3}'
```

问答：

```powershell
Invoke-RestMethod -Uri http://127.0.0.1:8000/api/chat `
  -Method Post `
  -ContentType "application/json" `
  -Body '{"query":"本科新生入学报到需要注意什么？","limit":3}'
```

导办：

```powershell
Invoke-RestMethod -Uri http://127.0.0.1:8000/api/guide `
  -Method Post `
  -ContentType "application/json" `
  -Body '{"query":"我要办理校园卡"}'
```

MCP Server：

```powershell
.\.venv\Scripts\python.exe -m backend.app.mcp_server
```

检查资料新鲜度：

```powershell
.\.venv\Scripts\python.exe scripts\check_freshness.py
```

后台接口：

```text
POST /api/admin/check-freshness
POST /api/admin/refresh-sources
```

## 当前评测结果

```text
eval_questions: 30
source_hit_rate: 80.00%
keyword_hit_rate: 96.67%
recall@4: 100%
MRR: 0.8778
pytest: 18 passed
```

## 评测指标说明

- `source_hit_rate`：Top1 引用来源是否命中评测集中配置的期望资料，用来衡量首条来源是否足够准。
- `keyword_hit_rate`：最终答案是否覆盖评测集中要求的关键事实或同义表达，用来衡量生成答案是否答到要点。
- `recall@k`：前 k 条引用来源中是否包含期望资料，用来衡量检索链路的召回能力。本项目默认 `k=4`，对应问答接口默认返回 4 条引用。
- `MRR`：Mean Reciprocal Rank，期望资料出现在第 1 名记为 1.0，第 2 名记为 0.5，第 3 名记为 0.333；所有问题取平均，用来同时反映召回位置和排序质量。

## 检索链路展示

前端问答页右侧会展示每条引用的检索链路信息：

```text
Dense -> BM25 -> Keyword -> RRF -> Lightweight Rerank -> Cross-Encoder
```

每条来源包含 `Dense`、`BM25`、`RRF`、`Rerank`、`CE` 分数，`section_path` 章节路径，以及 Freshness Skill 计算出的 `fresh/stale/unknown` 状态。后端同时会把这些字段写入 `logs/traces.jsonl`，便于面试时说明一次查询从召回、融合、重排到生成的完整过程。

## 项目材料

```text
docs/ARCHITECTURE.md        系统架构与 RAG 链路
docs/RESUME.md              简历描述
docs/INTERVIEW_SCRIPT.md    面试讲解稿
docs/DEMO_FLOW.md           演示流程
docs/DEMO_QUESTIONS.md      固定面试演示问题
docs/PROJECT_HIGHLIGHTS.md  项目亮点
```

