# DEMO 演示流程

## 1. 启动服务

后端：

```powershell
.\.venv\Scripts\uvicorn.exe backend.app.main:app --reload
```

前端：

```powershell
cd frontend
npm run dev
```

浏览器打开：

```text
http://127.0.0.1:5174/
```

## 2. 截图页建议

建议演示或截图时使用前端首页的问答界面，画面需要同时包含三块内容：

- 左侧：推荐问题、知识库统计、Freshness Skill 概览。
- 中间：用户问题和 DeepSeek/RAG 回答。
- 右侧：引用来源、检索链路、BM25/Dense/RRF/rerank/CE 分数、`section_path` 和 freshness 状态。

推荐截图问题：

```text
校外使用 VPN 访问校园网资源需要什么账号？
```

这类问题能同时展示强关键词召回、官方来源引用、章节路径和 freshness 状态。

## 3. 演示路径

### 演示 A：基础 RAG 问答

问题：

```text
本科新生什么时候报到？
```

讲解点：

- 回答应包含 `8月31日`、`7:00-19:00` 等关键事实。
- 右侧来源应命中本科新生入学指南 PDF。
- 展示回答不是纯模型记忆，而是基于引用来源生成。

### 演示 B：混合检索与重排序

问题：

```text
继续教育新生入学需要注意什么？
```

讲解点：

- 继续教育、本科新生、研究生都属于“新生入学”相近语义，单纯 Dense 检索容易混淆。
- 系统通过 BM25、Dense、关键词召回、RRF 融合和 rerank，把更匹配的继续教育资料排到前面。
- 右侧可以展示 `BM25`、`Dense`、`RRF`、`Rerank`、`CE` 分数。

### 演示 C：新增官方数据源

问题：

```text
本科标准学制和最长修读年限是多少？
```

预期：

```text
回答包含标准学制、最长修读年限等信息，来源为本科生学籍管理相关资料。
```

问题：

```text
一网通办门户如何绑定校园邮箱？
```

预期：

```text
回答命中资源平台、统一身份认证或校园邮箱相关资料。
```

### 演示 D：Freshness Skill

切换到“知识库”页，点击：

```text
检查新鲜度
```

讲解点：

- 每个来源记录 `crawled_at`、`content_hash`、`ttl_days`。
- 系统返回 `fresh/stale/unknown` 状态。
- 如果命中 stale 来源，问答答案会提示“该资料可能需要更新”。
- 可以通过“手动刷新数据源”触发重新采集、构建语料和向量入库。

### 演示 E：自动化评测

命令行：

```powershell
.\.venv\Scripts\python.exe scripts\eval_rag.py --k 4
```

重点解释四个指标：

- `source_hit_rate`：Top1 来源是否命中期望资料。
- `keyword_hit_rate`：答案是否覆盖关键事实。
- `recall@4`：前 4 条引用中是否包含期望资料。
- `MRR`：期望资料排名越靠前分数越高。

### 演示 F：MCP / Agent 接入

命令行：

```powershell
.\.venv\Scripts\python.exe -m backend.app.mcp_server
```

讲解点：

- 系统将知识库检索、RAG 问答、结构化导办、知识库统计和评测摘要封装为 MCP tools。
- 外部 Agent 可以不直接调用数据库，而是通过 MCP 接入私有知识库能力。

## 4. 一分钟讲解稿

这个项目面向高校新生咨询场景，但实现方式按企业知识库 RAG 来做。数据从官方网页和附件采集，经过清洗、Markdown/PDF/DOCX/XLSX 解析、结构感知切分和 Chroma 入库；查询时同时走 Dense、BM25 和关键词召回，再用 RRF 融合、轻量 rerank 和 Cross-Encoder 精排；最终由 DeepSeek 基于引用来源生成答案。为了让系统可维护，我加了 Freshness Skill 判断资料是否过期；为了让效果可验证，我做了评测集，用 source hit、keyword hit、recall@k 和 MRR 评估检索与回答质量。

