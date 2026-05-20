# Ticket Processing System · 智能工单处理系统

多 Agent 协作的客服工单自动化系统。三个专用 AI Agent 分工协作——分诊、知识检索、质检——编排器统一调度，按优先级路由。

![架构](https://img.shields.io/badge/架构-多_Agent-7c5cfc)
![运行环境](https://img.shields.io/badge/运行环境-Python_3.11-3776AB)
![LLM](https://img.shields.io/badge/LLM-Claude_Sonnet-5B7CFA)
![UI](https://img.shields.io/badge/UI-Tailwind_CDN-38bdf8)

---

## 工作流程

```
工单 → ┌──────────┐    ┌──────────────┐    ┌───────────┐    ┌─────────┐
       │  分诊    │ →  │  知识检索    │ →  │  质量检查  │ →  │  路由   │
       │  Agent   │    │    Agent     │    │   Agent    │    │         │
       └──────────┘    └──────────────┘    └───────────┘    └─────────┘
            │                │                   │               │
       意图/情绪/优先级   向量检索 FAQ         语气/准确性    自动回复
                          + 草稿回复           安全性/幻觉   人工审核/紧急
```

### Agent 说明

| Agent | 职责 | 功能 |
|-------|------|------|
| **分诊** | 分类器 | 分析工单标题和描述，识别意图（退款/投诉/技术/咨询）、情绪（非常负面→正面）和优先级（1-5 级）。VIP 客户和重复投诉者自动提权。 |
| **知识检索** | RAG 检索器 | 使用 sentence-transformers 将工单向量化，在 FAQ 和历史工单库中做相似度搜索，再用 LLM 基于检索结果生成回复草稿。无法下载模型时自动降级为关键词匹配。 |
| **质量检查** | 审核员 | 评估回复的语气、准确性、完整性、安全性和幻觉。输出 0-100 分。失败时自动修复并重新检查——修复仍失败才转人工。 |

### 路由规则

| 条件 | 行为 |
|------|------|
| 优先级 ≥ 4（紧急/严重） | → 立即升级，Agent 提前整理好客户上下文推给人工 |
| 知识检索置信度 < 0.3 | → 带草稿转人工审核 |
| 质检通过 | → 自动回复 |
| 质检未通过 → 自动修复通过 | → 自动回复 |
| 质检未通过 → 修复也未通过 | → 带改进版草稿转人工审核 |

---

## 快速开始

### 环境要求

- Python 3.11+
- [Anthropic API key](https://console.anthropic.com)

### Docker 运行

```bash
git clone https://github.com/2353868306/ticket-agent-system
cd ticket-agent-system

cp .env.example .env
# 编辑 .env，填入你的 ANTHROPIC_API_KEY

docker compose up -d
# 打开 http://localhost:8000
```

### 本地运行

```bash
pip install -r requirements.txt
cp .env.example .env
# 编辑 .env，填入你的 ANTHROPIC_API_KEY

# 启动 Web 仪表盘
uvicorn app:app --host 0.0.0.0 --port 8000
```

打开 [http://localhost:8000](http://localhost:8000) 即可看到仪表盘，内置了演示预设可以直接体验。

> 首次运行会自动下载 sentence-transformer 向量模型（约 80 MB）。如果下载失败（例如在中国大陆），系统会自动降级为关键词匹配，无需额外配置。

### CLI 模式

```bash
# 运行 5 条示例工单
python main.py demo

# 交互式处理单条工单
python main.py single

# 从 JSON 文件批量处理
python main.py batch samples/tickets.json
```

---

## Web 仪表盘

仪表盘提供了完整的流水线可视化：

1. **输入面板** —— 填写工单信息，或点击演示预设快速填充
2. **流水线可视化** —— 四个节点通过 SVG 环形进度指示器实时展示每个 Agent 的执行状态
3. **决策追踪** —— 处理完成后，逐条展示每个 Agent 的决策、置信度和匹配结果
4. **回复卡片** —— 显示最终自动生成的回复，或标注需要人工审核
5. **指标栏** —— 延迟、质检分数、匹配文章数、检测到的意图一目了然

---

## 项目结构

```
ticket-agent-system/
├── app.py                   # FastAPI 服务（REST API + 静态文件）
├── main.py                  # CLI 入口（demo / single / batch）
├── orchestrator.py          # Agent 编排、路由、链路追踪
├── models.py                # 数据模型
├── knowledge_base.py        # 知识库（8 篇 FAQ + 5 条历史工单）
├── vector_store.py          # 向量检索（sentence-transformers / 关键词降级）
│
├── agents/
│   ├── triage.py            # 分诊 Agent（意图、情绪、优先级）
│   ├── knowledge.py         # 知识检索 Agent（RAG + 草稿生成）
│   └── quality.py           # 质检 Agent（回复评估 + 自动修复）
│
├── static/
│   ├── index.html           # 仪表盘（Tailwind CSS CDN）
│   ├── style.css            # 自定义动画 + 管道状态
│   └── app.js               # 前端逻辑
│
├── samples/
│   └── tickets.json         # 批量输入示例
│
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── .env.example
```

---

## 技术栈

| 层 | 技术 |
|----|------|
| 大语言模型 | Anthropic Claude（Sonnet 4） |
| 向量检索 | sentence-transformers + NumPy |
| 后端 | FastAPI |
| 前端 | Tailwind CSS（CDN）、原生 JavaScript |
| 运行环境 | Python 3.11 |
| 容器化 | Docker / docker-compose |

---

## License

MIT
