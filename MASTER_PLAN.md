# 🧭 MASTER PLAN — FCI OpsPilot
# OPS [AI]HACKATHON 2026 | Sonic Magnetar Ops

> **Đây là file bắt đầu duy nhất.** Mọi thứ khác đều link từ đây.
> Last updated: 2026-07-22

---

## ⚡ Nguồn Dữ Liệu Gốc (Source of Truth)

```
../OPS_AI_HACKATHON_2026_PROJECT_PROPOSAL.md   ← SPEC CHÍNH
```

> File Proposal là tài liệu nguồn chứa toàn bộ thông tin triển khai:
> kiến trúc, data contracts, module build plan, roadmap, safety gates, demo script, KPI.
> **Khi có mâu thuẫn, Proposal thắng.**

### Proposal → fci-opspilot/ mapping (đọc section nào → ra file nào)

| Section trong Proposal | Nội dung | Được trích xuất vào |
|------------------------|---------|-------------------|
| §5, §6, §7 — Kiến trúc C4 | Architecture, containers, components | `ARCHITECTURE.md` |
| §9 — Data contracts | ParsedTicket, ActionPlan, Evidence... | `core/schemas.py` |
| §8 — Safety gates | Gate 1-4, policy rules, approval | `gates/`, `agent/policy.py` |
| §13 — Module build plan | Must-have / Should-have / Stretch | `TEAM_PLAN.md` |
| §14 — Roadmap Phase 0→7 | Timeline, deliverables | `TEAM_PLAN.md` |
| §14.1 — Phân công 3 người | Ai làm gì | `TEAM_PLAN.md` (chi tiết hơn) |
| §10 — Demo script | 3 phút, demo acceptance D01-D14 | `FEATURE_MATRIX.md`, `DEMO_SCRIPT.md` |
| §11 — KPI nghiệm thu | Latency, safety, evidence | `FEATURE_MATRIX.md` |
| §19 — Skill catalog | network_skill, evidence_skill... | `gateways/`, `agent/evidence.py` |
| §20 — Test harness | mock_jira, mock_ssh, eval_suite | `harness/` |

### Quy tắc: Khi nào đọc file nào

```
Cần hiểu WHY (lý do thiết kế)?
  → Đọc Proposal (§6.3 Nguyên tắc thiết kế, §16 Rủi ro)

Cần biết WHAT (schema, contract, API)?
  → Đọc ARCHITECTURE.md (extract từ Proposal §9)

Cần biết WHO + WHEN (ai làm, deadline)?
  → Đọc TEAM_PLAN.md (expand từ Proposal §14.1)

Cần biết HOW (tránh conflict, interface)?
  → Đọc INTEGRATION_GUIDE.md

Cần track progress (feature xong chưa)?
  → Đọc + update FEATURE_MATRIX.md (expand từ Proposal §10.4)
```

---

## Mục lục tài liệu

| File | Vai trò | Nguồn gốc từ Proposal |
|------|---------|----------------------|
| `../OPS_AI_HACKATHON_2026_PROJECT_PROPOSAL.md` | **SPEC nguồn** — đọc khi cần lý do thiết kế | — |
| **MASTER_PLAN.md** ← đây | Entry point, luồng công cụ, ai làm gì | §14, §14.1 |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Schema lock, API routes, tech stack | §5, §6, §7, §9 |
| [TEAM_PLAN.md](TEAM_PLAN.md) | Task list chi tiết từng người + deadline | §13, §14, §14.1 |
| [INTEGRATION_GUIDE.md](INTEGRATION_GUIDE.md) | Git workflow, interface contracts, anti-patterns | §14.1 (Conflict-Free) |
| [FEATURE_MATRIX.md](FEATURE_MATRIX.md) | Status tracking ✅/🔲, D01-D14 checklist | §10.4, §11 |
| [DESIGN.md](DESIGN.md) | Dashboard UI spec (Người C) | §10.1 Demo flow |
| [GUIDE.md](GUIDE.md) | Quick start, chạy nhanh | §12 Cấu trúc thư mục |

---

## Phần 1 — Công cụ làm gì? (2 câu)

FCI OpsPilot nhận ticket Jira vận hành, tự động phân tích kỹ thuật, xin duyệt qua Telegram,
chạy lệnh kiểm tra qua Linux SSH, thu thập bằng chứng và đóng báo cáo — trong dưới 2 phút,
thay vì 30-45 phút thủ công của kỹ sư.

---

## Phần 2 — Luồng thực thi đầy đủ của công cụ

### 2.1 Sơ đồ tổng quan (1 ticket → 1 run)

```
┌─────────────────────────────────────────────────────────────────────┐
│                         FCI OpsPilot Engine                         │
│                                                                     │
│  TICKET IN                                                          │
│  ──────────                                                         │
│  Jira/Mock ──POST──▶ /api/jira/webhook                             │
│                            │                                        │
│                            ▼                                        │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │ STEP 1 │ INTAKE              [state: INTAKE]                │   │
│  │ Owner B│ Tạo run_id          app.py → state_machine.py      │   │
│  │        │ Validate webhook payload                            │   │
│  └─────────────────────────┬───────────────────────────────────┘   │
│                             │                                        │
│                             ▼                                        │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │ STEP 2 │ GATE 1 — Intake Validation    [state: INTAKE]      │   │
│  │ Owner C│ Kiểm tra ticket có đủ fields: ticket_id, summary,  │   │
│  │        │ description                                         │   │
│  │        │ ❌ Fail → state: BLOCKED (thiếu thông tin)         │   │
│  │        │ ✅ Pass → tiếp tục                                  │   │
│  └─────────────────────────┬───────────────────────────────────┘   │
│                             │                                        │
│                             ▼                                        │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │ STEP 3 │ TICKET PARSING      [state: PARSED]                │   │
│  │ Owner B│ ticket_parser.py                                    │   │
│  │        │ • Extract regions: VHHL1, HCM02                     │   │
│  │        │ • Extract source_nodes: 172.22.6.10-12             │   │
│  │        │ • Extract gateway, destination, NAT IP              │   │
│  │        │ • Build allowed_cidrs: 172.22.6.0/24               │   │
│  │        │ • Output: ParsedTicket JSON (schema locked)         │   │
│  │        │ ❌ Parse fail → state: NEED_REVIEW                  │   │
│  └─────────────────────────┬───────────────────────────────────┘   │
│                             │                                        │
│                             ▼                                        │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │ STEP 4 │ AI PLANNING         [state: PLAN_READY]            │   │
│  │ Owner B│ planner.py                                          │   │
│  │        │ • Query Case Memory (core/case_memory.py)           │   │
│  │        │   → Tìm top-3 case tương tự trong lịch sử          │   │
│  │        │ • Gọi LLM với context: ticket + similar cases       │   │
│  │        │ • Validate output JSON theo ActionPlan schema        │   │
│  │        │ • Fallback: deterministic plan nếu LLM fail         │   │
│  │        │ • Tính action_plan_hash (sha256)                    │   │
│  │        │ • Output: ActionPlan JSON với steps[], risk_level   │   │
│  └─────────────────────────┬───────────────────────────────────┘   │
│                             │                                        │
│                             ▼                                        │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │ STEP 5 │ GATE 2 — Risk Classification                       │   │
│  │ Owner C│ gate2_risk.py + agent/policy.py                    │   │
│  │        │ • Load rules từ rules/*.json (viết bởi A)          │   │
│  │        │ • Classify từng step trong ActionPlan:             │   │
│  │        │   ping, ip route get → readonly ✅ allow           │   │
│  │        │   iptables -A → mutation ⚠️ cần approval           │   │
│  │        │   rm -rf → destructive ❌ deny                     │   │
│  │        │ • Kiểm tra target IP trong allowed_cidrs            │   │
│  │        │ • Out-of-scope IP → state: BLOCKED                 │   │
│  └─────────────────────────┬───────────────────────────────────┘   │
│                             │                                        │
│                             ▼                                        │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │ STEP 6 │ GATE 3 — Telegram Approval [state: WAIT_APPROVAL] │   │
│  │ Owner C│ gate3_approval.py + integrations/telegram_bot.py   │   │
│  │        │ • Gửi ActionPlan summary lên Telegram group         │   │
│  │        │ • Đính kèm InlineKeyboard: [Approve] [Dry-run] [X] │   │
│  │        │ • Chờ callback (timeout: 5 phút)                   │   │
│  │        │ • Validate callback:                                │   │
│  │        │   - ticket_id match ✓                              │   │
│  │        │   - run_id match ✓                                  │   │
│  │        │   - action_plan_hash match ✓                       │   │
│  │        │   - approved_by trong allowlist ✓                  │   │
│  │        │   - không hết hạn ✓                               │   │
│  │        │ ❌ Timeout / Reject → state: BLOCKED/REJECTED      │   │
│  │        │ ✅ Approve/Dry-run → tiếp tục                      │   │
│  └─────────────────────────┬───────────────────────────────────┘   │
│                             │                                        │
│                             ▼                                        │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │ STEP 7 │ EXECUTION           [state: EXECUTING]             │   │
│  │ Owner C│ gateways/linux_ssh_jump.py                         │   │
│  │        │ • Thực thi từng step trong ActionPlan              │   │
│  │        │ • Mock mode: gọi mock_ssh_gateway.py               │   │
│  │        │   → Load output từ mock_ssh_responses.json (A viết)│   │
│  │        │ • Real mode: SSH ProxyJump đến target               │   │
│  │        │ • Mỗi command wrap bằng markers:                   │   │
│  │        │   === START [ip route get 10.102.62.93] ===        │   │
│  │        │   [terminal output]                                 │   │
│  │        │   === DONE [ip route get 10.102.62.93] ===         │   │
│  │        │ • Thu thập raw output mỗi command                  │   │
│  └─────────────────────────┬───────────────────────────────────┘   │
│                             │                                        │
│                             ▼                                        │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │ STEP 8 │ EVIDENCE BUILDING   [state: EVIDENCE_CHECK]        │   │
│  │ Owner C│ agent/evidence.py                                   │   │
│  │        │ • Assign evidence IDs: E001, E002, ...             │   │
│  │        │ • Lưu raw output → logs/{run_id}/E001.txt          │   │
│  │        │ • Mask secrets: password=*** token=*** key=***     │   │
│  │        │ • Generate summary ngắn cho mỗi evidence           │   │
│  │        │ • Output: List[Evidence] JSON                       │   │
│  └─────────────────────────┬───────────────────────────────────┘   │
│                             │                                        │
│                             ▼                                        │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │ STEP 9 │ GATE 4 — Evidence Completeness                     │   │
│  │ Owner C│ gates/gate4_evidence.py                            │   │
│  │        │ • Kiểm tra ≥ 2 evidence IDs tồn tại               │   │
│  │        │ • Kiểm tra không có evidence status="error" trọng  │   │
│  │        │ ❌ Thiếu evidence → CloseoutDecision: need_review  │   │
│  │        │ ✅ Đủ evidence → CloseoutDecision: done            │   │
│  └─────────────────────────┬───────────────────────────────────┘   │
│                             │                                        │
│                             ▼                                        │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │ STEP 10│ CLOSEOUT            [state: CLOSEOUT]              │   │
│  │ Owner B│ integrations/jira_integration.py                   │   │
│  │        │ • Build Jira comment markdown từ evidence list      │   │
│  │        │ • POST comment lên Mock/Real Jira ticket            │   │
│  │        │ • Transition ticket status:                         │   │
│  │        │   done → DONE                                       │   │
│  │        │   need_review → NEED REVIEW                        │   │
│  │        │   blocked → BLOCKED                                 │   │
│  │        │   rejected → REJECTED                               │   │
│  │        │ • Gửi notify kết quả qua Telegram                  │   │
│  └─────────────────────────┬───────────────────────────────────┘   │
│                             │                                        │
│                             ▼                                        │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │ STEP 11│ CASE MEMORY INDEXING (nếu Done)                    │   │
│  │ Owner B│ core/case_memory.py                                 │   │
│  │        │ • Đóng gói: ticket → plan → evidence → outcome     │   │
│  │        │ • Sinh case_id + vectorize ticket description       │   │
│  │        │ • Index vào ChromaDB vector store                   │   │
│  │        │ • Ticket tương tự sau này → AI sẽ nhớ              │   │
│  └─────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────┘
```

---

### 2.2 Bảng: Mỗi bước — ai làm gì — file nào — state nào

| Bước | Tên | State | Owner | File chính | Input | Output |
|------|-----|-------|-------|-----------|-------|--------|
| 1 | Intake | `INTAKE` | **B** | `app.py` | Jira webhook JSON | `run_id` |
| 2 | Gate 1 — Validate | `INTAKE` | **A** | `gates/gate1_intake.py` | Webhook payload | Pass / Blocked |
| 3 | Ticket Parsing | `PARSED` | **A** | `agent/ticket_parser.py` | Ticket description | `ParsedTicket` JSON |
| 4 | AI Planning | `PLAN_READY` | **A** | `agent/planner.py` + `core/case_memory.py` | `ParsedTicket` | `ActionPlan` JSON |
| 5 | Gate 2 Risk | `PLAN_READY` | **A** | `gates/gate2_risk.py` + `agent/policy.py` | `ActionPlan` | Allow/Deny/Approval |
| 6 | Gate 3 Approval | `WAIT_APPROVAL` | **C** | `gates/gate3_approval.py` + `integrations/telegram_bot.py` | `ActionPlan` | Approved / Rejected / Expired |
| 7 | Execution | `EXECUTING` | **A** | `gateways/linux_ssh_jump.py` | Approved steps | Raw terminal output |
| 8 | Evidence | `EXECUTING` | **A** | `agent/evidence.py` | Raw output | `Evidence[]` JSON |
| 9 | Gate 4 | `EVIDENCE_CHECK` | **A** | `gates/gate4_evidence.py` | `Evidence[]` | `CloseoutDecision` |
| 10 | Closeout | `CLOSEOUT` | **B** | `integrations/jira_integration.py` | `CloseoutDecision` | Jira comment + status |
| 11 | Case Memory | `CLOSEOUT` | **A** | `core/case_memory.py` | Full run data | Indexed `CaseRecord` |
| — | Notify kết quả | `CLOSEOUT` | **C** | `integrations/telegram_bot.py` | `CloseoutDecision` | Telegram notify |

**Phân domain**:
- **A (Quy trình/Execution)**: bước 2→5, 7→9, 11 — toàn bộ engine chạy
- **B (Jira)**: bước 1, 10 — ticket vào, report ra
- **C (Alert)**: bước 6, notify — Telegram approval + dashboard

---

### 2.3 State Machine đầy đủ

```
               ┌──────────┐
               │  INTAKE  │◀── Jira webhook trigger
               └────┬─────┘
                    │ Gate 1 pass
                    ▼
               ┌──────────┐
               │  PARSED  │◀── ticket_parser.py
               └────┬─────┘
                    │ Gate 2 classify
              ┌─────┴──────┐
              │            │
              ▼            ▼
        ┌──────────┐  ┌─────────┐
        │PLAN_READY│  │ BLOCKED │◀── out-of-scope IP
        └────┬─────┘  └─────────┘
             │ Gate 3 send approval
             ▼
       ┌─────────────┐
       │WAIT_APPROVAL│
       └──┬──┬───┬───┘
          │  │   │
       Approve│  Reject
          │  Dry-run
          ▼  ▼   │
      ┌──────────┐ │
      │EXECUTING │ │
      └────┬─────┘ │
           │ Evidence built
           ▼       ▼
    ┌────────────┐ ┌──────────┐
    │EVIDENCE_   │ │ REJECTED │
    │CHECK       │ └──────────┘
    └─────┬──────┘
          │
     ┌────┴────┐
     │         │
  enough    missing
  evidence  evidence
     │         │
     ▼         ▼
┌──────────┐ ┌─────────────┐
│ CLOSEOUT │ │ NEED_REVIEW │
│  (Done)  │ └─────────────┘
└────┬─────┘
     │
     ▼
Case Memory Index
(auto, nếu Done)
```

---

## Phần 3 — Phân công tổng hợp (1 trang)

```
┌─────────────────────────────────────────────────────────────────────┐
│  NGƯỜI A — Quy Trình & AI Execution      Branch: feature/process   │
│  Hiểu quy trình vận hành thật. Xây ENGINE: từ parse ticket đến     │
│  evidence. Integrate Model AI Agent thực thi.                      │
├─────────────────────────────────────────────────────────────────────┤
│  FILES SỞ HỮU:                                                      │
│  • core/state_machine.py        ← 8 states, run_id management      │
│  • core/case_memory.py          ← CBR engine, ChromaDB             │
│  • agent/ticket_parser.py       ← Parse CTM-40422 → ParsedTicket  │
│  • agent/planner.py             ← AI Planner + deterministic       │
│  • agent/prompts.py             ← Prompt templates                  │
│  • agent/policy.py              ← Load rules, classify command     │
│  • agent/evidence.py            ← E001/E002, masking               │
│  • gates/gate1_intake.py        ← Validate ticket format           │
│  • gates/gate2_risk.py          ← Risk classifier                  │
│  • gates/gate4_evidence.py      ← Evidence completeness check      │
│  • gateways/linux_ssh_jump.py   ← SSH executor (mock + real)       │
│  • harness/mock_ssh_gateway.py  ← Load mock SSH data               │
│  • rules/*.json                 ← Ops command knowledge            │
│  • harness/mock_ssh_responses.json ← Terminal output thật          │
│  • DEMO_SCRIPT.md               ← Kịch bản demo 3 phút            │
│  • docs/PITCH_QA.md             ← Q&A ban giám khảo               │
│                                                                     │
│  DEADLINE:                                                          │
│  22/07 ─ 3 rule files + review schema B                            │
│  25/07 ─ state_machine + parser + policy.py                        │
│  28/07 ─ mock_ssh_responses.json (output thật) + gates 1/2/4       │
│  04/08 ─ SSH executor + evidence.py hoàn chỉnh                     │
│  08/08 ─ AI planner + case memory                                   │
│  13/08 ─ Presenter + explain AI engine                             │
└─────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────┐
│  NGƯỜI B — Jira Lead                     Branch: feature/jira      │
│  Owns vòng đời Jira: ticket vào → parse structure → evidence ra.   │
│  Lock data contracts vì schema bắt đầu từ ticket format.           │
├─────────────────────────────────────────────────────────────────────┤
│  FILES SỞ HỮU:                                                      │
│  • core/schemas.py              ← DATA CONTRACT (lock 22/07)       │
│  • app.py                       ← Flask server + tất cả API routes │
│  • integrations/jira_integration.py ← get_ticket/add_comment      │
│  • harness/mock_jira_server.py  ← HTML trigger + REST Jira mock    │
│  • tests/test_ticket_parser.py  ← ≥10 test cases verify parse     │
│  • tests/seeds/case_history.json ← 3-5 seed cases cho CBR demo    │
│                                                                     │
│  DEADLINE:                                                          │
│  22/07 ─ ⚡ LOCK core/schemas.py → commit → báo A+C               │
│  25/07 ─ app.py routes + mock_jira_server.py                       │
│  28/07 ─ jira_integration: add_comment + transition_status         │
│  04/08 ─ Case seed data + test_ticket_parser 10x pass              │
│  13/08 ─ Technical backup Jira Q&A                                 │
└─────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────┐
│  NGƯỜI C — Bắn Cảnh Báo / Alerting Lead  Branch: feature/alerting  │
│  Owns toàn bộ notification layer: Telegram approval, dashboard     │
│  realtime, SSE, và test harness E2E.                               │
├─────────────────────────────────────────────────────────────────────┤
│  FILES SỞ HỮU:                                                      │
│  • integrations/telegram_bot.py ← Bot handler + notify             │
│  • gates/gate3_approval.py      ← Approval binding (hash+expiry)   │
│  • static/index.html            ← Dashboard shell                  │
│  • static/app.js                ← SSE client + panel rendering     │
│  • static/style.css             ← Dark ops theme                   │
│  • harness/fault_injector.py    ← Inject failure scenarios         │
│  • harness/eval_suite.py        ← D01-D14 checker                 │
│  • tests/test_approval.py       ← Approval gate unit tests         │
│  • tests/test_e2e_ctm40422.py   ← Full E2E test                   │
│                                                                     │
│  DEADLINE:                                                          │
│  22/07 ─ ⚡ Setup Telegram bot (@BotFather) + test callback        │
│  28/07 ─ telegram_bot.py + gate3_approval.py hoàn chỉnh           │
│  04/08 ─ test_approval.py + fault_injector.py                      │
│  11/08 ─ Dashboard + eval_suite D01-D14                            │
│  13/08 ─ Demo operator: APPROVE trên Telegram + show dashboard     │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Phần 4 — Timeline tổng hợp

```
TUẦN 1    22/07  23  24  25  26  27  28
───────────────────────────────────────
Người A   ████  ░░  ░░  ░░  ░░  ░░  ███
          Rules       Data domain review        Mock SSH
Người B   ████████████████████  ░░  ████████
          Schema│State│API routes│    │Parser done
Người C   ███████████████████████████████████
          Bot setup│Policy│Gates    │Mock Jira+SSH

TUẦN 2    29/07  30  31  01  02  03  04/08
───────────────────────────────────────────
Người A   ░░  ░░  ░░  ░░  ░░  ░░  ░░░
               Domain review khi cần
Người B   ████████  ████████████████████
          Jira adapter  │  Case memory
Người C   ████████████████████████████████████
          Gate3 Telegram  │  Executor│Evidence│E2E

TUẦN 3    05/08  06  07  08  09  10  11/08
───────────────────────────────────────────
Người A   ░░░░░░░░  ░░  ░░  ░░  ████████
                              Demo script│QA.md
Người B   ████████████████████  ░░  ████
          AI Planner│Planner done│Integration│Fix
Người C   ████████████████████████████████████
          E2E test│Eval suite│Dashboard polish

TUẦN 4    12/08  13/08
──────────────────────
Người A   ████  DEMO ← Approve Telegram + Presenter
Người B   ████  DEMO ← Technical backup
Người C   ████  DEMO ← Demo operator (click)
          │
          └── 07/08: Integration Checkpoint (cả 3 cùng chạy E2E)
```

---

## Phần 5 — Điểm kết nối giữa 3 người (Handoffs)

```
Người A                    Người B                    Người C
───────────────────────────────────────────────────────────────
                   ┌──────────────────────────────────────────┐
                   │ H1: 22/07 — B commit core/schemas.py     │
                   │     B → A và C: "Schema locked, bắt đầu" │
                   └──────────────────────────────────────────┘

rules/*.json ──────────────────────────────────────────▶ policy.py đọc
(A viết 23/07)                                           (C implement)

mock_ssh_responses.json ────────────────────────────────▶ mock_ssh_gateway.py
(A viết 28/07)                                            (C implement)

                   ┌──────────────────────────────────────────┐
                   │ H2: 28/07 — B + C verify API contract    │
                   │     curl /api/run/{id} → C check JSON    │
                   └──────────────────────────────────────────┘

                   ┌──────────────────────────────────────────┐
                   │ jira_integration.py (B viết)             │
                   │     expose: add_comment(), transition()  │
                   │     ──────────────────────────────────▶  │
                   │     evidence.py (C viết) gọi vào        │
                   └──────────────────────────────────────────┘

                   ┌──────────────────────────────────────────┐
                   │ H3: 07/08 — Full E2E Integration         │
                   │     Cả 3 chạy test_e2e_ctm40422.py      │
                   │     Mục tiêu: D01-D14 tất cả PASS       │
                   └──────────────────────────────────────────┘
```

---

## Phần 6 — Demo Day Plan (13/08)

### Ai làm gì trong 3 phút demo

| Phút | Người A | Người B | Người C |
|------|---------|---------|---------|
| 0:00-0:30 | **Nói** Pain Point story | Standby kỹ thuật | Mở dashboard sẵn |
| 0:30-1:00 | **Nói** Solution insight | Nếu hỏi kỹ thuật → trả lời | Click "Trigger CTM-40422" |
| 1:00-1:30 | Quan sát dashboard | Giải thích AI trace nếu cần | Chỉ các panel: Parsed Ticket, Action Plan |
| 1:30-2:00 | **Bấm Approve** trên Telegram | — | Chỉ Telegram message + 3 nút |
| 2:00-2:30 | — | Giải thích Evidence E001/E002 | Chỉ execution + evidence panel |
| 2:30-3:00 | **Nói** Impact + Roadmap | Backup Q&A kỹ thuật | Show KPI panel (< 90s) |

### Backup plan nếu có lỗi

| Sự cố | Xử lý |
|-------|-------|
| Telegram bot lỗi | C click "Dry-run" thay vì Approve — demo vẫn chạy |
| LLM API timeout | Deterministic fallback tự động kích hoạt — demo không bị đứng |
| Dashboard không load | Dùng video recording đã chuẩn bị sẵn |
| Mock SSH không trả output | A verify file trước: `python harness/eval_suite.py` |

---

## Phần 7 — Quick Status Check

**Hằng ngày**, mỗi người tự hỏi 3 câu:

```
1. Feature của mình trong FEATURE_MATRIX.md: còn bao nhiêu 🔲 TODO?
2. Có blocking dependency nào chờ người khác không?
3. Có thay đổi interface/schema nào cần báo nhóm không?
```

**Mỗi 3 ngày**, team check chung:
- Chạy: `python -m pytest tests/ -v --tb=short`
- Verify: `curl http://localhost:5000/health` → `{"status": "online"}`
- Check: FEATURE_MATRIX.md có feature nào stuck > 3 ngày không?

---

## Phần 8 — Định nghĩa "Hoàn chỉnh" cho Hackathon

Ngày 12/08 cuối ngày, demo được gọi là **hoàn chỉnh** khi:

```
✅ D01-D14 tất cả PASS (chạy eval_suite.py)
✅ Happy path < 90 giây (5 lần liên tiếp không fail)
✅ Blocked path hoạt động (3 lần: out-of-scope IP, destructive cmd)
✅ Telegram approval thật (không mock)
✅ Evidence E001/E002 có masking
✅ Dashboard realtime (không static)
✅ Video backup đã record
✅ DEMO_SCRIPT.md hoàn chỉnh, A đã thuộc
```
