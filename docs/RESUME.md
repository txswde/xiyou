# 简历最终版

## 西邮手册：高校新生 RAG 智能问答与导办系统

2026.03 - 2026.05 | 大模型应用开发

技术栈：Python、FastAPI、Vue3、TypeScript、DeepSeek、阿里云百炼 Embedding、ChromaDB、BM25、Dense Retrieval、RRF、Cross-Encoder Rerank、LangChain、MCP、pytest

项目描述：面向高校新生入学、学籍、校园网、VPN、资源平台等高频咨询场景，设计并实现一套可追溯 RAG 智能问答与流程导办系统。系统支持官方网页和附件采集、Markdown/PDF/DOCX/XLSX 文档摄取、结构感知切分、混合检索、Cross-Encoder 重排序、DeepSeek 答案生成、Freshness Skill、查询链路 tracing、MCP 工具调用和自动化评测，并提供 Vue3 前端用于问答演示和知识库管理。

职责与成果：

1. 文档摄取与清洗：构建官方资料 Ingestion Pipeline，支持网页正文抽取、附件下载、Markdown/PDF/DOCX/XLSX 解析、PDF 图片提取与 VLM 描述入库；对正文进行空白归一、HTML 噪声清理和乱码修复，自动生成 `documents/corpus/chunks` 三层语料文件。
2. 结构感知切分：针对高校通知、入学指南和管理办法中的章节编号、业务标题、办理事项进行切分，保留 `section_title`、`section_path`、`chunk_type` 等 metadata，并对超长段落使用滑窗兜底，降低纯字符切分破坏业务语义的问题。
3. 混合检索与重排序：设计 Dense Retrieval + BM25 + 领域关键词召回链路，通过 RRF 融合多路候选，结合轻量 rerank 与阿里云百炼 Cross-Encoder 精排；前端展示 BM25/Dense/RRF/rerank/CE 分数，便于分析召回与排序效果。
4. RAG 问答与可追溯性：封装 DeepSeek OpenAI-compatible API，基于引用来源生成答案；接口返回答案、来源 URL、章节路径、检索分数和 freshness 状态，并将 trace_id、耗时、候选文档、重排分数和模型调用状态写入 `logs/traces.jsonl`。
5. Freshness Skill：为每个数据源记录 `crawled_at`、`content_hash`、`ttl_days`，检索和问答结果中标注 `fresh/stale/unknown`，提供 `/api/admin/check-freshness` 与手动刷新数据源接口，提示过期资料需要重新采集。
6. Agent 与工程化：实现 LangChain Adapter，将检索结果转换为 `Document` 并提供 `invoke` 调用；封装 MCP Server，提供知识库检索、RAG 问答、结构化导办、知识库统计和评测摘要 tools，便于外部 AI Agent 接入私有知识库。
7. 自动化评测：建设 18 条 RAG 问答评测集，覆盖本科新生、继续教育、研究生、学籍、校园网、VPN、资源平台等方向；实现 `source_hit_rate`、`keyword_hit_rate`、`recall@k`、`MRR` 指标，并使用 pytest 覆盖 BM25、RRF、API、MCP、LangChain Adapter、多模态和 Freshness 基础逻辑。

## 面试讲法精简版

这个项目不是只做一个简单聊天页面，而是围绕高校新生手册做了一套完整的企业知识库 RAG 链路：数据从官方来源采集，经过清洗、解析、结构感知切分、向量化和 Chroma 入库；查询时同时走 Dense、BM25 和关键词召回，再用 RRF 融合、轻量 rerank 和 Cross-Encoder 精排；答案由 DeepSeek 基于引用来源生成，并把来源、分数、章节路径和 freshness 状态返回给前端。

项目亮点主要有三点：第一，检索链路可解释，能看到 BM25、Dense、RRF、rerank、Cross-Encoder 每一步的分数；第二，数据可维护，Freshness Skill 能判断资料是否过期，并支持后台手动刷新；第三，项目有评测闭环，用 recall@k、MRR、source hit、keyword hit 衡量检索和生成质量，而不是只靠主观试问。

