# DevOps Incident Response Agent

![Python Version](https://img.shields.io/badge/python-3.13-blue.svg)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)
![Status: Production Ready](https://img.shields.io/badge/Status-Production--Ready-green.svg)

An autonomous, agentic AI system designed to streamline production incident response. This system leverages **LangGraph** to orchestrate a multi-step pipeline that extracts critical error metadata, performs semantic RAG searches over internal runbooks, and utilizes real-time web intelligence to synthesize actionable remediation plans. By gating heavy-compute tools behind severity-based conditional logic, the agent maintains high efficiency while ensuring critical failures receive comprehensive investigation.

---

## 🏗 Architecture Diagram

This agentic workflow is modeled as a directed graph, where state is evolved through sequential and conditional node execution.

```text
       [ INPUT ]
           │
           ▼
    ┌────────────────┐
    │ log_analyzer   │───▶ [ LLM extract: severity, service, errors ]
    └────────────────┘
           │
           ▼
    ┌────────────────┐
    │ runbook_search │───▶ [ ChromaDB: Semantic RAG Search ]
    └────────────────┘
           │
           ▼
    ( Is Severity >= HIGH? )
          / \
      YES/   \NO
        /     \
       ▼       │
┌────────────┐ │
│ web_search │ │─────────▶ [ Tavily: Real-time Web Search ]
└────────────┘ │
       │       │
       ▼       ▼
    ┌────────────────┐
    │ reasoning_node │───▶ [ LLM Synthesis: Root Cause & Fixes ]
    └────────────────┘
           │
           ▼
    ┌────────────────┐
    │ reporter_node  │───▶ [ Markdown Report Generation ]
    └────────────────┘
           │
           ▼
       [ OUTPUT ]
```

---

## 🚀 Key Features

### 🧠 Agentic Design
- **Autonomous Reasoning:** Uses Claude-3.5-Sonnet to synthesize data from multiple disparate sources into a cohesive remediation plan.
- **Conditional Workflow:** Logic gates ensure external web search (Tavily) is only triggered for `High` or `Critical` incidents to optimize latency and cost.
- **Multi-Step State:** Maintains a persistent `AgentState` that tracks every tool result, LLM call, and metadata field throughout the lifecycle.

### 🔌 Real Integrations
- **Vectorized Runbooks:** Uses **ChromaDB** for local, high-performance semantic search against internal incident playbooks.
- **Live Intelligence:** Integrates with **Tavily API** for real-time search, providing context on breaking software bugs or cloud provider outages.
- **Model Interfacing:** Utilizes the **Poe API** for robust access to state-of-the-art LLMs.

### 🛡 Production Guardrails
- **Structured Validation:** Every node output is validated via **Pydantic** models to ensure type safety and state consistency.
- **Resilient Execution:** Implements retry logic (3 attempts) on all LLM calls to handle transient API failures.
- **Lazy Initialization:** API clients are initialized only when required to minimize startup overhead.

### 📊 Observability
- **Detailed Tracing:** Every report includes metadata on `llm_calls`, `tools_used`, and execution `timestamp`.
- **System Logging:** Hierarchical logging (DEBUG/INFO/ERROR) provides a clear trail of the agent's internal decision-making process.

---

## 🛠 Tech Stack

| Component | Technology | Purpose |
| :--- | :--- | :--- |
| **Orchestration** | LangGraph | Agentic workflow and state management |
| **Logic Engine** | Claude-3.5-Sonnet (via Poe) | Reasoning, extraction, and synthesis |
| **Vector DB** | ChromaDB | Local semantic search for runbooks |
| **Web Search** | Tavily API | Real-time external incident intelligence |
| **Validation** | Pydantic | Structured data modeling and validation |
| **Runtime** | Python 3.13 | Core language runtime |

---

## 📂 Project Structure

```text
devops-incident-agent/
├── agent/
│   ├── __init__.py
│   ├── graph.py         # LangGraph pipeline and node orchestration
│   ├── nodes.py         # Functional logic for each agent node
│   ├── state.py         # Pydantic state model and schema definitions
│   ├── schemas.py       # JSON extraction schemas for LLM prompts
│   └── prompts.py       # Curated system prompts for incident analysis
├── agent_traces/        # Output directory for generated markdown reports
├── chroma_db/           # Local persistent storage for the vector store
├── tests/
│   ├── test_nodes.py    # Unit tests for individual node logic
│   └── test_graph.py    # Integration tests for the full graph flow
├── .env.example         # Example environment configuration
├── .gitignore           # Standard git exclusion rules
├── requirements.txt     # Python dependencies
└── README.md            # System documentation
```

---

## ⚡ Quick Start

### Prerequisites
- Python 3.13+
- Poe API Key (for LLM access)
- Tavily API Key (for web search)

### Step by Step Install

1. **Clone the repository:**
   ```bash
   git clone https://github.com/iam-dev-rads/devops-incident-agent.git
   cd devops-incident-agent
   ```

2. **Setup virtual environment:**
   ```bash
   python -m venv venv
   source venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment:**
   ```bash
   cp .env.example .env
   # Edit .env and add your POE_API_KEY and TAVILY_API_KEY
   ```

5. **Run targeted tests:**
   ```bash
   python test_e2e.py
   ```

---

## ⚙ Configuration

| Variable | Required | Default | Description |
| :--- | :--- | :--- | :--- |
| `POE_API_KEY` | Yes | - | API key for Poe LLM interface |
| `TAVILY_API_KEY` | Yes | - | API key for Tavily web search |
| `LLM_MODEL` | No | `Claude-Sonnet-4-6` | The specific model identifier to use |
| `LOG_LEVEL` | No | `INFO` | Logging verbosity (DEBUG, INFO, ERROR) |
| `CHROMA_DB_PATH` | No | `./chroma_db` | Path to persistent vector database |
| `REPORTS_PATH` | No | `./agent_traces` | Directory where markdown reports are saved |

---

## 📖 How It Works

1.  **Log Analysis:** The agent ingests raw logs and uses an LLM to "de-noise" them, extracting the affected service name and assigning a severity level.
2.  **Runbook RAG:** The extracted service and errors are converted into embeddings and queried against **ChromaDB** to find relevant internal playbooks.
3.  **External Intel:** If the incident is `High` or `Critical`, the agent queries **Tavily** to see if there are known issues with the specific tech stack versions found in the logs.
4.  **Reasoning Synthesis:** The agent combines the internal runbook data with external web results and its own internal training knowledge to identify the root cause.
5.  **Final Reporting:** A structured markdown report is generated containing immediate mitigation steps, long-term fix suggestions, and an escalation recommendation.

---

## 📚 Runbook Knowledge Base

The system comes pre-seeded with the following emergency runbooks:

| ID | Service | Severity | Title |
| :--- | :--- | :--- | :--- |
| RB-001 | postgres | critical | PostgreSQL High CPU Consumption |
| RB-002 | redis | high | Redis Connection Refused / OOM |
| RB-003 | k8s | critical | Kubernetes CrashLoopBackOff Debugging |
| RB-004 | gateway | high | API Gateway 5xx Error Rate Spike |
| RB-005 | storage | critical | Disk Space Critical (Partition Full) |

> **Note:** To extend the knowledge base, add your markdown runbooks to the `data/` directory and re-run the ingestion script.

---

## 📝 Example Output

### Terminal Execution
```text
INFO:agent.graph:Starting incident analysis for INC-2025-001...
INFO:agent.nodes:log_analyzer_node: Detected 'postgres' service with 'critical' severity.
INFO:agent.nodes:runbook_search_node: Found matching runbook RB-001.
INFO:agent.nodes:web_search_node: Severity is critical. Triggering Tavily search...
INFO:agent.nodes:reasoning_node: Synthesizing remediation plan...
INFO:agent.nodes:reporter_node: Report saved to agent_traces/INC-2025-001_report.md
Analysis complete.
```

### Sample Report (Snippet)
```markdown
# Incident Report: INC-2025-001
**Timestamp:** 2025-04-10 21:06:00
**Severity:** CRITICAL
**Affected Service:** postgres

## 🔍 Root Cause Analysis
The logs indicate a `max_connections exceeded` fatal error alongside query deadlocks. This is consistent with the high CPU utilization (100%) observed. The issue is likely caused by a spike in unoptimized 'orders' table queries locking resources.

## 🛠 Remediation Plan
### Immediate Actions
1. **Connection Flush:** Terminate idle connections to free up slots for the gateway.
2. **Query Kill:** Identify and terminate the PID holding the 'orders' table lock.
3. **Scaling:** Increase connection limit temporarily in `postgresql.conf`.

### Long-term Fix
- Implement `pg_bouncer` for connection pooling.
- Add missing composite indexes on the `orders` table.

**Should Escalate:** ✅ YES (On-call DBA required)
```

---

## 🔭 Observability

The agent maintains high visibility through:
- **Node-level Logging:** Every transition in the LangGraph is logged with its specific inputs and outputs at the `DEBUG` level.
- **Trace Persistence:** Every incident run generates a permanent artifact in `agent_traces/`, allowing for retrospective analysis of the agent's logic.
- **Error Handling:** Any node failure is caught and stored in the `errors` state field, preventing silent crashes.

---

## 🛠 Extending the System

- **Add Runbooks:** Simply drop new text files into the `data/runbooks/` folder and trigger `chroma_client.seed()`.
- **Swap LLMs:** Update the `LLM_MODEL` in `.env`. Since the system uses the Poe API, you can easily switch between Claude-3, GPT-4, or specialized models.
- **New Tools:** Add a new node in `nodes.py` and register it in `graph.py` using `workflow.add_node()`.
- **Integrations:** To add Slack alerting, append a `slack_notifier_node` to the end of the `reporter_node` success edge.

---

## 🏗 Production Considerations

- **Rate Limiting:** LLM processing includes exponential backoff to respect API limits.
- **Security:** Secrets are managed via `.env` and never logged.
- **Cost Efficiency:** Conditional search gating reduces Tavily/LLM unit costs per incident.

---

## 🗺 Roadmap

- [ ] **Slack/PagerDuty Integration:** Direct alerting to SRE channels.
- [ ] **Auto-Remediation:** Optional execution of safe commands (e.g., restarting a pod).
- [ ] **Runbook Auto-Update:** Sync knowledge base directly from Confluence/Notion.
- [ ] **FastAPI Wrapper:** Expose the agent via a REST endpoint for CI/CD integration.
- [ ] **Multi-Model Voting:** Querying multiple LLMs for high-severity reasoning.
- [ ] **LangSmith Tracing:** Full cloud-based observability and evaluation.
- [ ] **Dockerization:** Containerized deployment for easy scaling.

---

## ⚖ License

Inherited under the [MIT License](LICENSE).
