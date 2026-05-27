# 面试讲解稿

## 1. 项目背景

这个项目叫“西邮手册”，目标是解决高校新生入学时信息分散的问题。新生经常需要查询报到时间、报到地点、校园卡、宿舍、校园网、学籍管理等事项，而这些信息通常散落在新生指南、教务处、网络信息中心、学生工作部等不同网站和 PDF 中。

所以我做了一个 RAG 智能问答与流程导办系统，让用户可以直接提问，系统基于官方资料回答，并返回引用来源。

## 2. 技术架构

系统分为四层：

```text
前端展示层：Vue3 + TypeScript
后端服务层：FastAPI
AI 能力层：DeepSeek + 阿里云百炼 Embedding
知识存储层：Chroma + JSONL 语料
```

后端主要有三个能力：

```text
RAG 问答
结构化流程导办
知识库管理与评测
```

## 3. 数据处理

数据来源优先选择学校官方公开资料，包括招生网、继续教育学院、研究生院、教务处、信息网络中心、学生工作部等。

采集流程是：

```text
抓取官方页面
提取正文
识别并下载附件
解析 Markdown/PDF/DOCX/XLSX
清洗文本
展开 corpus
切分 chunks
调用百炼 Embedding
写入 Chroma
```

清洗时做了几类过滤：

```text
去除 script/style/iframe
过滤上一篇/下一篇/点击数/关闭等页面噪声
跳过无标题、超长异常、正文过短且无附件的页面
跳过招聘、录取分数、旧年份无关招生大纲
```

## 4. RAG 检索优化

最初只做向量检索时，遇到一个问题：像“继续教育”这种强关键词问题，向量检索有时会召回本科新生指南。

所以我加了轻量混合检索：

```text
Chroma 向量检索
BM25 稀疏检索
领域关键词检索
RRF 融合
Lightweight rerank 初排
Cross-Encoder rerank 精排
```

rerank 会综合：

```text
向量分数
标题关键词命中
正文关键词命中
完整问题片段命中
```

这样可以提高强业务词场景下的稳定性。

Cross-Encoder rerank 使用百炼 rerank 模型，对 query 和候选 chunk 进行相关性打分。接口不可用时会自动回退到本地 lightweight rerank，保证系统可用性。

同时我给 search/chat 接口增加了查询链路 tracing。每次请求都会生成 trace_id，并把 query、耗时、命中文档、RRF 分数、rerank 分数、是否调用 LLM 等信息写入 logs/traces.jsonl，也可以通过管理接口查看。

## 5. 流程导办

除了 RAG 问答，我还做了结构化导办模块。

比如用户问“我要办理校园卡”，系统不会只返回一段问答，而是返回：

```text
办理步骤
办理地点
所需材料
注意事项
参考依据
```

目前覆盖：

```text
本科新生报到
学费缴纳
宿舍入住
校园卡办理
校园网办理
```

## 6. 评测体系

我做了一个轻量 RAG 评测集，共 18 个问题，覆盖：

```text
本科报到
继续教育
研究生入学
学籍管理
校园网
VPN
资源聚合平台
流程导办
```

评测指标包括：

```text
source_hit_rate：引用来源是否命中预期文档
keyword_hit_rate：回答是否包含关键事实
```

当前评测结果：

```text
source_hit_rate: 100%
keyword_hit_rate: 100%
```

## 7. 项目亮点

我认为这个项目的亮点不是简单调用大模型，而是做了完整 AI 应用闭环：

```text
数据采集
文档解析
文本清洗
向量入库
混合检索
rerank
RAG 生成
流程导办
知识库管理
自动评测
```

这让我对 RAG 系统从 Demo 到工程化应用的关键问题有了实践经验。

## 8. MCP 工具调用

为了让外部 AI Agent 能接入这个系统，我把核心能力封装成 MCP tools：

```text
xiyou_search：检索知识库
xiyou_answer：RAG 问答
xiyou_guide：结构化导办
xiyou_knowledge_stats：知识库统计
xiyou_eval_summary：评测摘要
```

这样 Agent 不需要直接调用内部 FastAPI 接口，只需要通过 MCP 工具协议就可以使用私有知识库能力。

