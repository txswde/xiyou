# 系统架构

## 项目定位

西邮手册是一个面向高校新生的 RAG 智能问答与流程导办系统。系统以西安邮电大学官方公开资料为知识来源，支持新生入学、学籍、校园网、VPN、图书馆、缴费、宿舍等场景的问答、导办、评测和 Agent 工具调用。

## 总体架构

```text
Vue3 前端
  -> FastAPI API
      -> RAG Service
          -> Dense Retrieval / Chroma
          -> BM25
          -> Domain keyword recall
          -> RRF fusion
          -> Lightweight rerank
          -> Cross-Encoder rerank
          -> DeepSeek answer generation
      -> Trace writer
      -> Freshness checker
      -> Procedure Guide
      -> Knowledge Admin
      -> MCP Server

Offline Pipeline
  -> Official web pages and attachments
  -> HTML/Markdown/PDF/DOCX/XLSX parsing
  -> PDF image extraction + VLM description
  -> text cleaning
  -> corpus flattening
  -> structure-aware chunk splitting
  -> embedding
  -> Chroma upsert
  -> eval scripts
```

## RAG 查询链路

```text
用户问题
  -> Chroma 向量检索
  -> BM25 稀疏检索
  -> 领域关键词召回
  -> RRF 融合候选
  -> Lightweight rerank
  -> Cross-Encoder rerank
  -> 拼接 Prompt
  -> DeepSeek 生成答案
  -> 返回答案、引用来源、命中信息和 rerank 分数
  -> 写入 logs/traces.jsonl
```

## LangChain 适配层

`backend/app/rag/langchain_adapter.py` 在不重写现有 RAG Service 的前提下提供 LangChain 风格接口：

```text
LangChainRagAdapter.get_relevant_documents(query)
  -> list[langchain_core.documents.Document]

LangChainRagAdapter.invoke(query)
  -> answer / documents / citations / used_llm
```

这样简历上可以合理写 LangChain，同时面试时能说明：核心检索链路是自研服务，LangChain 用作企业 Agent/Chain 生态适配层。

## 多模态文档处理

PDF 附件处理流程：

```text
PDF text extraction
  -> PyMuPDF 提取内嵌图片
  -> VLM 生成中文图片描述
  -> 图片描述追加到附件正文
  -> image_refs 写入附件 metadata
  -> corpus/chunk metadata 保留 image_refs
  -> Chroma metadata_json 持久化
```

这样流程图、表格、账号、网址、地点、时间等图片信息可以进入文本检索链路。

## 结构感知切分

系统不再只按固定长度切分，而是优先识别高校通知和 PDF 指南中的章节边界：

```text
一、二、三
第 X 章 / 第 X 条
（一）（二）
1. / 1、
报到、缴费、校园网、VPN、学籍、注意事项等业务标题
```

短小相邻小节会合并，长小节再使用滑窗兜底。每个 chunk 会保留：

```text
section_title
section_path
section_index
section_chunk_index
chunk_type
```

当前构建结果：

```text
corpus_items: 12
chunks: 75
```

## Freshness Skill

系统在 corpus/chunk metadata 中记录：

```text
crawled_at       资料采集时间
content_hash     当前入库内容 hash
ttl_days         资料有效期
```

查询时会为每条命中文档计算：

```text
fresh    未超过 TTL
stale    已超过 TTL，答案提示需要更新
unknown  缺少采集时间或时间格式异常
```

后台提供：

```text
POST /api/admin/check-freshness
POST /api/admin/refresh-sources
```

## MCP 工具层

```text
AI Agent / MCP Client
  -> backend.app.mcp_server
  -> xiyou_search / xiyou_answer / xiyou_guide
  -> xiyou_knowledge_stats / xiyou_eval_summary
```

## 当前知识库规模

```text
documents: 9
corpus_items: 12
chunks: 75
eval_questions: 18
source_hit_rate: 100%
keyword_hit_rate: 100%
pytest: 18 passed
```

## 核心目录

```text
backend/app/crawler      官方资料采集
backend/app/document     文档解析、清洗、多模态图片描述
backend/app/rag          embedding、BM25、RRF、rerank、LangChain adapter、RAG service
backend/app/api          FastAPI 接口
backend/app/mcp_server   MCP 工具服务
data/procedures          结构化导办流程
data/eval                RAG 评测集
frontend                 Vue3 前端
```

