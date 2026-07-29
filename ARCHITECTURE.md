# FCI OpsPilot — Architecture

> 📌 AI đọc file này TRƯỚC khi fix/upgrade. Last updated: 2026-07-22
> Source of truth: `../OPS_AI_HACKATHON_2026_PROJECT_PROPOSAL.md` (§5, §6, §7, §8, §9, §12, §13)
> Khi có mâu thuẫn → Proposal thắng. Cập nhật file này khi sửa schema.

---

## 1. Mục Đích

FCI OpsPilot là AI Agent vận hành L1/L2 có kiểm soát cho hạ tầng Cloud/IaaS.
Hệ thống tự động tiếp nhận ticket Jira, lập kế hoạch chẩn đoán, xin phê duyệt qua Telegram,
thực thi readonly diagnostics qua Linux SSH Jump Host, thu thập evidence và đóng báo cáo Jira.

**Khung phương pháp luận**: FPT CASAN ver. Alpha — Level 4 (Supervised Automated Operations)

**Slogan**: "AI không thay thế Ops — AI khuếch đại tư duy Ops!"

---

## 2. Nguyên Tắc Thiết Kế Cốt Lõi (§6.3)

- **AI proposes, system disposes** — AI chỉ đề xuất kế hoạch; policy/state machine/executor quyết định có chạy không.
- **Readonly-first** — MVP chỉ readonly diagnostics; mutation chỉ dry-run hoặc mock.
- **Human approval for risk** — Action thay đổi trạng thái phải qua Telegram approval binding với ticket/run/hash.
- **Evidence before closeout** — Không close `Done` nếu thiếu evidence hoặc evidence mâu thuẫn.
- **Production-safe demo** — Demo chính dùng harness/mock, không phụ thuộc production.
- **Schema-bound AI output** — Mọi output AI (`ActionPlan`, `CloseoutDecision`) phải validate schema trước khi dùng.
- **Dual gateway, single control plane** — Linux SSH và Windows CDP dùng chung policy, approval, evidence, logging.

---

## 3. Kiến Trúc Tổng Thể (§6.1)

```
                              +---------------------------+
                              |       Ops Engineer        |
                              | Telegram Approve/Reject   |
                              +-------------+-------------+
                                            |
                                            v
+-------------------+   Webhook   +--------+-------------------+
| Jira / Mock Jira  +------------>|      Agent API Server      |
| Ticket + Comment  |<------------|  Flask, SSE, Dashboard API |
+-------------------+  Evidence  +--------+-------------------+
                                           |
                                           v
                              +------------+------------+
                              |      Run Orchestrator   |
                              | State Machine + Run Log |
                              +------------+------------+
                                           |
          +----------------+-------+-------+-------+---------------+
          |                |               |                       |
          v                v               v                       v
  +---------------+  +----------+  +-------------+  +--------------+
  | Ticket Parser |  | AI Planner|  | Policy &    |  | Case Memory  |
  | Router        |  | Prompts   |  | Safety Gates|  | CBR Engine   |
  +-------+-------+  +----+------+  +------+------+  +------+-------+
          |               |                |                 |
          +---------------+----------------+-----------------+
                          |
                          v
                +---------+----------+
                |    Action Plan     |
                | JSON + Risk Level  |
                +---------+----------+
                          |
                          v
                +---------+----------+
                | Executor Gateway   |
                | SSH + Chrome CDP   |
                +----+-----------+---+
                     |           |
                     v           v
         +----------------+   +------------------+
         | Linux Jump     |   | Windows Jump     |
         | SSH ProxyJump  |   | Chrome CDP :9222 |
         +-------+--------+   +--------+---------+
                 |                     |
                 +----------+----------+
                            v
                  +---------+----------+
                  | Evidence Ledger    |
                  | E001/E002 + Mask  |
                  +---------+----------+
                            |
                            v
                  +---------+----------+
                  | Closeout Decision  |
                  | Done / Need Review |
                  | Blocked / Rejected |
                  +--------------------+
```

---

## 4. C4 Model (§7)

### Level 1 — System Context (§7.1)

**Actors & Systems:**

| Actor/System | Loại | Vai trò |
|---|---|---|
| Ticket Reporter / Service Owner | Person | Tạo ticket yêu cầu hỗ trợ vận hành |
| Ops Engineer | Person | Theo dõi plan, approve/reject/dry-run qua Telegram |
| FCI Jira | External System | Nguồn ticket, nhận evidence comment và status update |
| Telegram Platform | External System | Kênh human-in-the-loop approval |
| FCI OpsPilot | System | Đọc ticket, lập plan, kiểm soát policy, thực thi, tạo evidence/report |
| Linux Jump Host | External Runtime | Đường CLI kiểm tra compute/network/gateway/NAT |
| Windows Jump Host | External Runtime | Đường GUI/Web qua Chrome CDP cho PVWA/Horizon/WebSSH |

### Level 2 — Container Diagram (§7.2)

| Container | Công nghệ | Trách nhiệm |
|---|---|---|
| Agent API Server | Python Flask, SSE | Nhận Jira webhook, điều phối run, stream dashboard |
| Ticket Parser & Router | Python regex/schema + LLM fallback | Parse IP/gateway/NAT/region, chọn execution path |
| AI Planner / Prompt Governance | OpenAI-compatible LLM + schema validation | Sinh action plan, không tự bypass policy |
| Policy & Harness Gates | Python + JSON rules | CIDR boundary, readonly/mutation/destructive, evidence gate |
| Executor Gateway | SSH runner + Playwright CDP | Chạy command đã được policy cho phép |
| Telegram Approval | Telegram Bot API | Gửi plan, nhận approve/dry-run/reject, chống replay |
| Evidence Ledger & Report Builder | JSON logs, markdown report | Gắn E001/E002, mask secrets, tạo Jira comment |
| Run State / Logs | JSON → SQLite-ready | Lưu audit trail, run state, approval, evidence |

### Level 3 — Component Diagram trong Agent Engine (§7.3)

```
Agent API Server
     |
     v
+------------------------+
| Run Orchestrator       |
| state_machine.py       |
+-----------+------------+
            |
            +---> gate1_intake.py
            |       Validate ticket format, reporter, required fields
            |
            +---> agent/ticket_parser.py
            |       Extract IP/NAT/Gateway, build allowed CIDRs, choose path
            |
            +---> gate2_risk.py
            |       Classify readonly / mutation / destructive / out-of-scope
            |
            +---> agent/planner.py
            |       Build ActionPlan JSON, validate schema, fallback deterministic plan
            |       Query Case Memory for similar historical cases
            |
            +---> gate3_approval.py
            |       Telegram approval, approver allowlist, expiry, action hash
            |
            +---> gateways/linux_ssh_jump.py
            |       Run readonly diagnostics via mock/real SSH
            |
            +---> agent/evidence.py
            |       Capture START/DONE output, assign evidence ids, mask secrets
            |
            +---> gate4_evidence.py
            |       Check minimum evidence completeness before closeout
            |
            +---> integrations/jira_integration.py
                    Comment report and transition Done / Need Review / Blocked
```

**Vai trò từng component:**
- **Run Orchestrator**: giữ state machine và run_id, tránh logic phân tán.
- **Gate 1**: không cho ticket thiếu thông tin quan trọng đi vào execution.
- **Parser/Router**: biến mô tả tự nhiên thành dữ liệu có schema.
- **Gate 2**: quyết định action nào allow, cần approve, hay deny.
- **Planner**: AI đề xuất kế hoạch nhưng output phải validate schema.
- **Gate 3**: approval bind người duyệt + ticket + run + hash plan + expiry.
- **Executor**: chỉ chạy action đã qua policy.
- **Evidence Builder**: biến raw output thành evidence có id, ref, summary.
- **Gate 4**: không close `Done` nếu evidence thiếu hoặc mâu thuẫn.
- **Jira Lifecycle**: chỉ comment/transition theo closeout decision đã gate xác nhận.

### Level 4 — Sequence Diagram (CTM-40422) (§7.4)

```
Reporter → Jira → API → Parser → Planner → Telegram → OpsEng → Executor → Evidence → Jira
  |          |      |      |          |          |          |         |          |       |
  | Create   |      |      |          |          |          |         |          |       |
  |--------->|      |      |          |          |          |         |          |       |
  |          |Wbhk  |      |          |          |          |         |          |       |
  |          |----->|      |          |          |          |         |          |       |
  |          |      |Parse |          |          |          |         |          |       |
  |          |      |----->|          |          |          |         |          |       |
  |          |      |ParsedTicket     |          |          |         |          |       |
  |          |      |<-----|          |          |          |         |          |       |
  |          |      |Build plan       |          |          |         |          |       |
  |          |      |---------------->|          |          |         |          |       |
  |          |      |      ActionPlan  |          |          |         |          |       |
  |          |      |<----------------|          |          |         |          |       |
  |          |      |Send approval               |          |         |          |       |
  |          |      |--------------------------->|          |         |          |       |
  |          |      |                            | Approve  |         |          |       |
  |          |      |                            |<---------|         |          |       |
  |          |      |Approval callback           |          |         |          |       |
  |          |      |<---------------------------|          |         |          |       |
  |          |      |Execute checks                                   |          |       |
  |          |      |---------------------------------------------------->       |       |
  |          |      |                                        Raw output          |       |
  |          |      |<----------------------------------------------------       |       |
  |          |      |Build evidence                                              |       |
  |          |      |-------------------------------------------------------------->     |
  |          |      |                                                   E001/E002 |       |
  |          |      |<--------------------------------------------------------------     |
  |          |      |Comment + status                                                    |
  |          |      |--------------------------------------------------------------------------->
  |          |      |                                                            Done/NeedReview
```

**Closeout states** (Gate 4 quyết định, không mặc định Done):
- `Done` — đủ evidence, kết quả hợp lệ
- `Need Review` — evidence partial, output mâu thuẫn
- `Blocked` — thiếu approval, ngoài CIDR, connection failure
- `Rejected` — operator reject

---

## 5. Dual-Agent Architecture (§6.7)

```
Ticket Webhook
      |
      v
[ AGENT 1: REASONING & PLANNER AGENT ]
  Model: Gemini 1.5 Pro / High-Reasoning
  • Parse Ticket Context & Extract Entities
  • Query Case Memory Store (CBR RAG)
  • Generate Structured ActionPlan (JSON)
  Quyền hạ tầng: KHÔNG (Air-gapped — chống Prompt Injection)
      |
      v
[ CONTROL GATEWAY & TELEGRAM APPROVAL ]
  • Policy Engine (Allow / Deny / CIDR Check)
  • Human Approval Gate (Telegram Bot)
      | (Approved Action Plan)
      v
[ AGENT 2: EXECUTION WORKER AGENT ]
  Model: Gemini 1.5 Flash / Fast Tool-Calling
  • Parse ActionPlan → Technical Tool Calls
  • SSH ProxyJump & Terminal Interaction
  • Exception Handling & Retries (ReAct Loop)
  • Evidence Capture & Masking (E001, E002)
  Quyền hạ tầng: Policy-bound (chỉ trong CIDR/Rule đã duyệt)
```

| Tiêu chí | Agent 1 (Planner) | Agent 2 (Executor) |
|---|---|---|
| Vai trò | Bộ não chiến lược | Kỹ sư chẩn đoán kỹ thuật |
| Model | Gemini 1.5 Pro / GPT-4o | Gemini 1.5 Flash / GPT-4o-mini |
| Infra access | **Không** (air-gapped) | **Có** (policy-bound) |
| Output | ParsedTicket + ActionPlan JSON | Evidence E001/E002 + CloseoutDecision |

**Agent 2 không phải script runner** — là AI tự chủ chẩn đoán:
1. **Intelligent Log Comprehension** — phân biệt `No route to host` (routing) vs `Connection timed out` (firewall) vs `Connection refused` (service down).
2. **Self-Correction & Tool Fallback** — nếu `nc` không có → tự chuyển sang `curl -v` hoặc `bash /dev/tcp`.
3. **Hop-by-Hop Trace** — phân tích từng chặng Source→Gateway→NAT→Destination, chỉ ra chính xác điểm nghẽn.

---

## 6. Case Memory Engine — CBR Self-Learning (§7.5)

```
Ticket mới
    │
    ▼
Feature Extractor & Vectorizer
(Ticket Type, Symptoms, Topology)
    │
    ▼
Hybrid Case Retriever
(Vector Similarity + Metadata Filter: Region/Service)
    │
    ▼
Case Memory Store (ChromaDB local)
    │ Top-K similar cases (success + negative)
    ▼
AI Dynamic Context Planner
(In-Context Few-Shot Learning)
    │
    ▼
Action Execution + Evidence
    │
    ▼
Auto Indexing & Learning Loop
(Lưu Case mới + Human Feedback từ Telegram)
```

**Chi tiết triển khai:**
- `core/case_memory.py` — ChromaDB local vector store
- Feature extractor: `ticket_type`, `source_region`, `destination_ip`, `error_symptoms`
- Hybrid retrieval: cosine similarity + metadata filter (region, service_type)
- Top-K = 3 (configurable)
- Auto-index sau mỗi `Done` closeout
- Negative learning: lưu cả case `Rejected`/`Need Review` kèm lý do

---

## 7. Safety Gates — 4 Lớp Kiểm Soát (§8)

### Bốn lớp harness

| Layer | Mục tiêu | Quy tắc MVP |
|---|---|---|
| Boundary & Sandbox | Giới hạn phạm vi thao tác | Chỉ IP/CIDR parse từ ticket hoặc allowlist mới được target |
| Guardrails & Policy | Phân loại lệnh | Readonly allow, mutation approval, destructive deny |
| Telegram Approval | Human-in-the-loop | Mutation hoặc action rủi ro phải có approval id hợp lệ |
| Evidence Evaluator | Chống hallucination | Không close ticket nếu thiếu evidence tối thiểu |

### Command Policy

| Nhóm lệnh | Ví dụ | Hành động | File |
|---|---|---|---|
| Readonly diagnostic | `ping`, `traceroute`, `ip route get`, `ip a`, `ss -tulpen`, `nc -zv`, `df -h`, `uptime` | Allow | `rules/readonly_allowlist.json` |
| Mutation/risk | `iptables -A`, `ip route add`, `systemctl restart`, `openstack server reboot` | Approval required (MVP: dry-run/mock) | `rules/mutation_rules.json` |
| Destructive | `rm -rf /`, `mkfs`, `dd if=/dev/zero`, `iptables -F`, `shutdown`, `reboot` | Deny | `rules/blacklisted_cmds.json` |

### Approval Security Binding (§8.4)

Mỗi approval phải bind đủ 7 trường:
```
ticket_id       ← từ ticket đang xử lý
run_id          ← unique per run
risk_level      ← từ Gate 2 classify
requested_by    ← agent system identity
approved_by     ← telegram user (phải trong allowlist)
expires_at      ← 300 giây từ khi gửi
action_plan_hash← sha256 của ActionPlan JSON
```
Callback hết hạn / sai hash / sai người → reject, yêu cầu approval mới.

### Trust Boundaries (§6.5)

| Boundary | Rủi ro | Cơ chế kiểm soát |
|---|---|---|
| Jira input → Agent | Ticket sai data, prompt injection | Schema validation, deterministic parser, allowlist fields |
| AI Planner → Executor | AI sinh command sai hoặc vượt quyền | Policy engine, command classifier, schema validation |
| Agent → Linux Jump | Chạy nhầm host/IP | CIDR boundary, target allowlist, START/DONE markers |
| Telegram → Approval Gate | Callback replay/sai người | Approver allowlist, expiry, action hash, run id binding |
| Evidence → Jira comment | Lộ secrets, report thiếu căn cứ | Masking, evidence ids, Gate 4 completeness check |

---

## 8. Module Build Plan (§13) — Must-have / Should-have / Stretch

### Must-have (làm trước, MVP không chạy được nếu thiếu)

| Module/File | Owner | Tiêu chí hoàn thành |
|---|---|---|
| `app.py` | B | Nhận ticket mock và tạo run_id |
| `core/state_machine.py` | B | Không có run đi tắt qua approval/evidence gate |
| `core/schemas.py` | B | ParsedTicket, ActionPlan, Evidence, CloseoutDecision — lock 22/07 |
| `integrations/jira_integration.py` | B | Mock Jira nhận comment và status |
| `integrations/telegram_bot.py` | C | Approve/dry-run/reject hoạt động |
| `agent/ticket_parser.py` | B | Parse đúng CTM-40422 |
| `agent/policy.py` | C | Test destructive deny pass |
| `gates/gate3_approval.py` | C | Chặn callback hết hạn/sai hash/sai approver |
| `gates/gate4_evidence.py` | C | Thiếu evidence → Need Review |
| `gateways/linux_ssh_jump.py` | C | Capture START/DONE output |
| `agent/evidence.py` | C | Có E001/E002 và secret masking |
| `harness/mock_jira_server.py` | C | Demo không phụ thuộc Jira thật |
| `harness/mock_ssh_gateway.py` | C | Happy/failure outputs ổn định |
| `harness/mock_ssh_responses.json` | **A** | Output thật từ lab/terminal |
| `rules/*.json` | **A** | 3 rule files đầy đủ |

### Should-have (làm sau khi happy path chạy ổn)

| Module/File | Owner | Tiêu chí |
|---|---|---|
| `harness/eval_suite.py` | C | In summary pass/fail D01-D14 |
| `agent/planner.py` | B | Plan JSON validate schema, có deterministic fallback |
| `static/app.js` + dashboard | C | Demo dễ nhìn trong 3 phút |

### Stretch (chỉ làm khi còn thời gian)

| Module/File | Owner | Ghi chú |
|---|---|---|
| `core/case_memory.py` | B | CBR vector store, demo nếu còn thời gian |
| `gateways/windows_chrome_cdp.py` | C | PVWA/Horizon path — Roadmap |
| `harness/fault_injector.py` | C | Failure demo phụ |

---

## 9. Cấu Trúc Thư Mục (§12)

```
fci-opspilot/
├── app.py                          # Server chính (Flask API + Dashboard)
├── requirements.txt
├── .env.example
│
├── core/                           # Bộ não xử lý
│   ├── schemas.py                  # DATA CONTRACT (lock 22/07)
│   ├── state_machine.py            # 8 states INTAKE→CLOSEOUT
│   └── case_memory.py              # ChromaDB CBR engine
│
├── agent/                          # AI logic
│   ├── ticket_parser.py            # Parse ticket → ParsedTicket
│   ├── planner.py                  # AI planner + deterministic fallback
│   ├── prompts.py                  # Prompt templates
│   ├── policy.py                   # Load rules → allow/deny/approval
│   └── evidence.py                 # E001/E002, masking, report
│
├── gates/                          # 4 cổng kiểm soát
│   ├── gate1_intake.py
│   ├── gate2_risk.py
│   ├── gate3_approval.py
│   └── gate4_evidence.py
│
├── gateways/                       # Execution paths
│   ├── linux_ssh_jump.py           # SSH executor (mock + real)
│   └── windows_chrome_cdp.py       # Stretch — CDP path
│
├── integrations/                   # External systems
│   ├── jira_integration.py         # Mock/real Jira adapter
│   └── telegram_bot.py             # Bot handler + callback
│
├── rules/                          # Policy data (Owner: A)
│   ├── readonly_allowlist.json
│   ├── mutation_rules.json
│   └── blacklisted_cmds.json
│
├── harness/                        # Test + demo environment
│   ├── mock_jira_server.py         # HTML trigger + REST mock
│   ├── mock_ssh_gateway.py         # Load mock_ssh_responses.json
│   ├── mock_ssh_responses.json     # (Owner: A) — output thật từ lab
│   ├── fault_injector.py           # Stretch
│   └── eval_suite.py               # D01-D14 checker
│
├── static/                         # Dashboard UI
│   ├── index.html
│   ├── app.js
│   └── style.css
│
└── tests/
    ├── test_ticket_parser.py
    ├── test_policy.py
    ├── test_approval.py
    ├── test_e2e_ctm40422.py
    └── seeds/
        └── case_history.json       # 3-5 seed cases cho demo CBR
```

---

## 10. Tech Stack

| Layer | Tech | Ghi chú |
|-------|------|---------|
| Backend | Python Flask | Port 5000, SSE stream |
| AI Planner (Agent 1) | Gemini 1.5 Pro / GPT-4o | High-reasoning, air-gapped |
| AI Executor (Agent 2) | Gemini 1.5 Flash / GPT-4o-mini | Fast tool-calling, CLI log parsing |
| Case Memory | ChromaDB (local) | Vector similarity + metadata filter |
| Storage | JSON files + SQLite-ready | Run logs, evidence ledger |
| Frontend | Vanilla JS + HTML/CSS | SSE realtime, no framework |
| Telegram | python-telegram-bot | Approval gate, result notify |
| SSH (mock) | mock_ssh_responses.json | Pre-seeded terminal output |
| SSH (real) | Paramiko / subprocess | Real ProxyJump — post-hackathon |

---

## 11. API Endpoints

| Method | Path | Chức năng | Owner |
|--------|------|-----------|-------|
| `GET` | `/` | Service info | B |
| `GET` | `/health` | Status check | B |
| `POST` | `/api/jira/webhook` | Nhận Jira webhook | B |
| `GET/POST` | `/api/trigger-demo` | Trigger CTM-40422 mock | B |
| `GET` | `/api/run/{run_id}` | Get run status + timeline | B |
| `GET` | `/api/runs` | List all runs | B |
| `GET` | `/stream/{run_id}` | SSE stream for dashboard | B |
| `POST` | `/api/telegram/callback` | Approval callback từ Telegram | C |

---

## 12. Data Contracts (Schema Lock — 22/07) (§9)

> ⚠️ **Schema Lock**: Không đổi schema dưới đây mà không announce team trước.
> Code reference: `core/schemas.py`

### ParsedTicket
```json
{
  "ticket_id": "CTM-40422",
  "summary": "Hỗ trợ thông kết nối tới Lakehouse",
  "regions": [
    {
      "region": "VHHL1",
      "source_nodes": ["172.22.6.10", "172.22.6.11", "172.22.6.12"],
      "gateway": "172.22.6.1",
      "destination": "10.102.62.93",
      "nat_ip": "172.22.126.4"
    },
    {
      "region": "HCM02",
      "source_nodes": ["172.18.5.96", "172.18.5.97", "172.18.5.98"],
      "gateway": "172.18.5.1",
      "destination": "172.22.234.87",
      "nat_ip": "172.19.58.227"
    }
  ],
  "allowed_cidrs": ["172.22.6.0/24", "172.18.5.0/24"],
  "requested_action": "connectivity_check"
}
```

### ActionPlan
```json
{
  "run_id": "run-20260722-001",
  "ticket_id": "CTM-40422",
  "risk_level": "medium",
  "execution_mode": "readonly",
  "steps": [
    {
      "id": "S001",
      "type": "readonly_check",
      "target": "172.22.6.1",
      "command": "ip route get 10.102.62.93",
      "expected_evidence": "route decision from gateway VHHL1"
    },
    {
      "id": "S002",
      "type": "readonly_check",
      "target": "172.22.6.1",
      "command": "nc -zv -w 3 10.102.62.93 443",
      "expected_evidence": "port 443 reachability check"
    }
  ],
  "action_plan_hash": "sha256:a1b2c3d4e5f6...",
  "case_references": ["CASE-20260101-CTM38001"]
}
```

### Evidence
```json
{
  "evidence_id": "E001",
  "run_id": "run-20260722-001",
  "ticket_id": "CTM-40422",
  "source": "linux_jump",
  "command": "ip route get 10.102.62.93",
  "status": "ok",
  "raw_ref": "logs/run-20260722-001/E001.txt",
  "summary": "Gateway VHHL1 has route to destination via NAT 172.22.126.4",
  "masked": true,
  "duration_ms": 412
}
```

### CloseoutDecision
```json
{
  "ticket_id": "CTM-40422",
  "run_id": "run-20260722-001",
  "decision": "done",
  "evidence_ids": ["E001", "E002"],
  "operator_approval_id": "approval-abc123",
  "block_reason": null,
  "summary": "Readonly checks completed. Evidence E001/E002 present and valid.",
  "timestamp": "2026-07-22T10:00:45Z"
}
```

### CaseRecord (Case Memory)
```json
{
  "case_id": "CASE-20260722-CTM40422",
  "ticket_id": "CTM-40422",
  "category": "NETWORK_NAT_CONNECTIVITY",
  "signature": {
    "summary": "Hỗ trợ thông kết nối từ hệ thống nguồn tới Lakehouse",
    "source_regions": ["VHHL1", "HCM02"],
    "target_service": "Lakehouse",
    "destination_ips": ["10.102.62.93", "172.22.234.87"]
  },
  "resolution_experience": {
    "effective_commands": ["ip route get 10.102.62.93", "nc -zv -w 3 10.102.62.93 443"],
    "identified_root_cause": "Thiếu NAT forwarding rule tại Gateway 172.22.126.4",
    "evidence_keys": ["E001", "E002"],
    "outcome": "SUCCESS",
    "human_feedback": "Approved. Plan chính xác, đủ các hop."
  },
  "indexed_at": "2026-07-22T10:01:00Z"
}
```

---

## 13. MVP vs Roadmap (§6.6)

| Khối | MVP Hackathon | Sau Hackathon |
|---|---|---|
| Jira | Mock Jira + adapter interface | Jira Enterprise staging/production |
| Telegram | Bot approval cho demo group | RBAC, audit, expiry policy, approver groups |
| Linux Jump | Mock SSH Gateway + command runner | Real ProxyJump/PAM integration |
| Windows CDP | **Stretch goal** | PVWA/Horizon/WebSSH workflow catalog |
| AI Planner | JSON plan + deterministic fallback | Multi-service runbook planner |
| Policy | JSON allow/deny/approval rules | Policy-as-code review workflow |
| Evidence | Local JSON evidence ledger | Central audit store, dashboard analytics |
| Case Memory | Seed data + basic CBR | Full CBR + negative learning + feedback loop |
| Evaluation | Harness/eval suite | Incident replay, regression corpus |

---

## 14. Config Key Parameters

```python
# .env
PORT = 5000
DEBUG = True                     # Tắt khi demo (tránh auto-reload)
TELEGRAM_BOT_TOKEN = ""          # Required — setup Phase 0
TELEGRAM_CHAT_ID = ""            # Required — nhóm demo
TELEGRAM_APPROVER_ALLOWLIST = "" # Comma-separated usernames
LLM_API_KEY = ""                 # Gemini / OpenAI key
LLM_PLANNER_MODEL = "gemini-1.5-pro"
LLM_EXECUTOR_MODEL = "gemini-1.5-flash"
APPROVAL_EXPIRY_SECONDS = 300    # 5 phút
CASE_MEMORY_TOP_K = 3
CASE_MEMORY_DB_PATH = "data/case_memory.db"
EVIDENCE_LOG_PATH = "logs/"
MOCK_SSH_RESPONSES = "harness/mock_ssh_responses.json"
```

---

## 15. Constraints & Gotchas

| Vấn đề | Workaround |
|--------|-----------|
| Demo phụ thuộc internet (Telegram/LLM) | Deterministic fallback planner; mock response offline |
| Telegram callback rate-limit | Setup + test từ Phase 0, không để đêm hackathon |
| AI output sai schema | Gate schema-validate trước khi executor dùng; fallback deterministic |
| SSE disconnect sau 60s | Heartbeat ping hoặc polling fallback trong app.js |
| Mock SSH output không đủ | A điền file từ terminal thật; C viết mock_ssh_gateway load file |
| Schema conflict khi merge | B lock ngày 22/07; không ai code trước khi có schema |
| Evidence thiếu → demo fail Gate 4 | Seed mock SSH đủ output cho happy path trước khi demo |

---

## 16. Chạy (Dev)

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
# Điền TELEGRAM_BOT_TOKEN, LLM_API_KEY

# Terminal 1 — Mock Jira (port 5001)
python harness/mock_jira_server.py

# Terminal 2 — Agent server (port 5000)
python app.py
# → http://localhost:5000
```

---

## 17. Change History

| Date | Change | Author |
|------|--------|--------|
| 2026-07-22 | Full rewrite — extract all sections from Proposal §5,6,7,8,9,12,13 | Team |
