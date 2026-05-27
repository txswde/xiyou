# 项目亮点

## 1. 不是简单聊天框

系统包含问答、导办、知识库管理、MCP 工具、自动评测和 tracing，形成了一个完整 AI 应用闭环。

## 2. 数据来自官方资料

数据来源于西安邮电大学官方公开网页和附件，回答可回溯到来源标题与 URL，降低模型幻觉。

## 3. Ingestion 链路完整

支持 HTML 正文提取、Markdown/PDF/DOCX/XLSX 解析、文本清洗、结构感知 chunk 切分、Embedding 生成与 Chroma 入库。

切分策略会优先识别章节编号、业务标题和办理事项，并保留 `section_title`、`section_path` 等 metadata，避免纯字符切分破坏办理流程语义。

## 4. 检索链路接近企业项目

检索不是单纯向量搜索，而是 Dense Retrieval、BM25、领域关键词召回、RRF 融合、轻量 rerank 和 Cross-Encoder rerank 的组合。

## 5. 支持 LangChain 接入

项目保留自研 RAG Service，同时提供 LangChain Adapter，能够输出 `langchain_core.documents.Document`，方便后续接入 Agent、Chain 或企业内部编排系统。

## 6. 支持多模态文档处理

PDF 内嵌图片会被提取出来，调用 VLM 生成中文描述，并把图片描述写入可检索文本；`image_refs` 会随附件 metadata 进入 corpus/chunk，便于追溯图片来源。

## 7. 有结构化导办

流程类问题通过结构化数据回答，返回步骤、地点、材料和注意事项，比纯 RAG 更稳定。

## 8. 有自动评测和测试

内置 18 条评测问题，覆盖多个业务场景，并用 pytest 覆盖检索、融合、API、工具、LangChain Adapter 和多模态基础逻辑。

## 9. 支持 MCP 工具调用

系统提供 MCP Server，把检索、问答、导办、统计和评测摘要封装为 tools，便于外部 AI Agent 接入。

