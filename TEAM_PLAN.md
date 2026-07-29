# TEAM PLAN — FCI OpsPilot
# OPS [AI]HACKATHON 2026 | Sonic Magnetar Ops

> 📌 Tài liệu phân công chính thức. Cập nhật khi có thay đổi.
> Last updated: 2026-07-22

---

## 👥 Vai Trò 3 Thành Viên — Phân theo Domain

| Người | Domain | Mô tả | Branch Git |
|-------|--------|-------|-----------|
| **Người A** | **Quy trình & AI Execution** | Hiểu quy trình vận hành thật. Owns toàn bộ luồng thực thi: state machine, AI agent, policy, executor, evidence | `feature/process-execution` |
| **Người B** | **Jira** | Owns tất cả liên quan đến Jira: ticket intake, parse, data contracts, jira report | `feature/jira` |
| **Người C** | **Bắn cảnh báo** | Owns tất cả liên quan đến notify/alert: Telegram approval, dashboard realtime, SSE | `feature/alerting` |

---

## 🗺️ Phân Chia Domain — 1 Trang

```
┌───────────────────────────────────────────────────────────────────┐
│                        FCI OpsPilot                               │
│                                                                   │
│  ┌──────────────────┐  ┌──────────────────┐  ┌────────────────┐  │
│  │  NGƯỜI B — Jira  │  │ NGƯỜI A — Quy    │  │ NGƯỜI C — Báo  │  │
│  │                  │  │ trình & AI Agent  │  │ cảnh / Alert   │  │
│  │ • Jira webhook   │  │                  │  │                │  │
│  │ • Ticket parse   │──│• State machine   │──│• Telegram bot  │  │
│  │ • Data contracts │  │• AI Planner      │  │• Gate 3 Apprvl │  │
│  │ • Mock Jira HTML │  │• Policy engine   │  │• Dashboard UI  │  │
│  │ • Jira comment   │  │• Gates 1, 2, 4   │  │• SSE realtime  │  │
│  │ • Status transit │  │• SSH Executor    │  │• Eval suite    │  │
│  │ • app.py server  │  │• Evidence build  │  │• Test E2E      │  │
│  │ • schemas.py     │  │• Case Memory     │  │                │  │
│  │ • test_parser    │  │• Rules files     │  │                │  │
│  └──────────────────┘  └──────────────────┘  └────────────────┘  │
│       ↕ ticket JSON           ↕ approved plan       ↕ notify     │
│  Jira/Mock ─────────────────────────────────────── Telegram      │
└───────────────────────────────────────────────────────────────────┘
```

---

## 📂 File Ownership Map

```
FILE / FOLDER                              A(Proc)  B(Jira)  C(Alert)
──────────────────────────────────────────────────────────────────────
core/state_machine.py                       OWN      ---      ---
core/case_memory.py                         OWN      ---      ---
core/schemas.py                             READ     OWN      READ  ← B lock 22/07
agent/ticket_parser.py                      OWN      COLLAB   ---   ← A parse, B verify
agent/planner.py                            OWN      ---      ---
agent/prompts.py                            OWN      ---      ---
agent/policy.py                             OWN      ---      ---
agent/evidence.py                           OWN      ---      ---
gates/gate1_intake.py                       OWN      ---      ---
gates/gate2_risk.py                         OWN      ---      ---
gates/gate4_evidence.py                     OWN      ---      ---
gateways/linux_ssh_jump.py                  OWN      ---      ---
rules/readonly_allowlist.json               OWN      ---      READ
rules/mutation_rules.json                   OWN      ---      READ
rules/blacklisted_cmds.json                 OWN      ---      READ
harness/mock_ssh_responses.json             OWN      ---      ---
harness/mock_ssh_gateway.py                 OWN      ---      ---
──────────────────────────────────────────────────────────────────────
app.py                                      ---      OWN      ---
core/schemas.py                             READ     OWN      READ
integrations/jira_integration.py            ---      OWN      ---
harness/mock_jira_server.py                 ---      OWN      ---
tests/test_ticket_parser.py                 COLLAB   OWN      ---
tests/seeds/case_history.json               ---      OWN      ---
──────────────────────────────────────────────────────────────────────
integrations/telegram_bot.py                ---      ---      OWN
gates/gate3_approval.py                     ---      ---      OWN
static/index.html                           ---      ---      OWN
static/app.js                               ---      ---      OWN
static/style.css                            ---      ---      OWN
harness/fault_injector.py                   ---      ---      OWN
harness/eval_suite.py                       ---      ---      OWN
tests/test_approval.py                      ---      ---      OWN
tests/test_e2e_ctm40422.py                  ---      ---      OWN
──────────────────────────────────────────────────────────────────────
ARCHITECTURE.md                             READ     OWN      READ  ← B update khi đổi schema
FEATURE_MATRIX.md                           ALL      ALL      ALL   ← Ai cũng update status mình
MASTER_PLAN.md                              READ     READ     READ
TEAM_PLAN.md                                READ     READ     READ
DESIGN.md                                   ---      ---      OWN
requirements.txt                            COLLAB   OWN      COLLAB
```

---

## 👤 NGƯỜI A — Quy Trình & AI Execution Lead

### Domain: "Cái gì được chạy, chạy như thế nào, chạy xong trả gì"

**A là người duy nhất hiểu quy trình vận hành thật.** A không chỉ viết data mock — A xây toàn bộ "engine" của hệ thống: từ lúc nhận ticket đã parse đến lúc có evidence.

#### Files Người A Sở Hữu

```
core/state_machine.py          ← 8 states INTAKE→CLOSEOUT, run_id management
core/case_memory.py            ← ChromaDB CBR, vector retrieval, auto-index
agent/ticket_parser.py         ← Rule-based parse IP/NAT/Gateway/Region
agent/planner.py               ← AI Planner (Agent 1) + deterministic fallback
agent/prompts.py               ← Prompt templates, few-shot examples
agent/policy.py                ← Load rules, classify allow/deny/approval, CIDR check
agent/evidence.py              ← E001/E002, secret masking, report builder
gates/gate1_intake.py          ← Validate ticket format
gates/gate2_risk.py            ← Risk classifier per step
gates/gate4_evidence.py        ← Evidence completeness check
gateways/linux_ssh_jump.py     ← SSH executor (mock + real)
harness/mock_ssh_gateway.py    ← Load mock_ssh_responses.json
rules/readonly_allowlist.json  ← Lệnh được auto-allow (ops knowledge)
rules/mutation_rules.json      ← Lệnh cần approve
rules/blacklisted_cmds.json    ← Lệnh bị deny tuyệt đối
harness/mock_ssh_responses.json← Output terminal thật từ lab
DEMO_SCRIPT.md                 ← Kịch bản demo 3 phút
docs/PITCH_QA.md               ← Q&A ban giám khảo
```

#### Việc Cần Làm (Theo Phase)

**Phase 0 — 22/07 (UNBLOCKING: chờ schema B lock)**
- [ ] Viết `rules/readonly_allowlist.json` — lệnh ops thật: `ping`, `traceroute`, `ip route get`, `ip a`, `ss -tulpen`, `nc -zv`, `curl -v`, `df -h`, `uptime`, `netstat`, `mtr`
- [ ] Viết `rules/blacklisted_cmds.json` — prefix nguy hiểm: `rm -rf`, `mkfs`, `dd if=`, `iptables -F`, `shutdown`, `reboot`, `fdisk`
- [ ] Viết `rules/mutation_rules.json` — cần approve: `iptables -A`, `ip route add`, `systemctl restart`, `openstack server reboot`
- [ ] Review schema của B khi B commit → xác nhận ParsedTicket đúng với ticket thật

**Phase 1 — 23/07→25/07**
- [ ] `core/state_machine.py`: 8 states, run_id, không có state transition tắt
- [ ] `agent/ticket_parser.py`:
  - Rule-based: parse IP range `x.x.x.x-y` → list IPs
  - Build `allowed_cidrs` từ source nodes
  - Parse gateway, NAT, destination, region từ description text
  - Fallback AI parser khi rule-based fail
- [ ] `agent/policy.py`:
  - Load 3 rule files (A tự viết)
  - `classify(command) → "allow"|"approval_required"|"deny"`
  - `check_cidr(target_ip, allowed_cidrs) → bool`

**Phase 2 — 25/07→28/07**
- [ ] `harness/mock_ssh_responses.json`:
  - Copy output thật từ terminal lab (VHHL1: 172.22.6.1, HCM02: 172.18.5.1)
  - Cover: `ip route get`, `ping -c 3`, `nc -zv -w 3`, `traceroute`
  - Phải có: failure case (no route, timeout, connection refused)
- [ ] `harness/mock_ssh_gateway.py`: Load JSON → `execute(host, command) → dict`
- [ ] `gates/gate1_intake.py`: validate required fields
- [ ] `gates/gate2_risk.py`: gọi `policy.classify()` cho từng step

**Phase 3-4 — 28/07→04/08**
- [ ] `agent/planner.py`:
  - Gọi LLM với context: ParsedTicket + top-3 case memory
  - Validate output JSON theo ActionPlan schema
  - Fallback deterministic plan cho loại connectivity_check
  - Tính `action_plan_hash` (sha256)
- [ ] `agent/prompts.py`: system prompt + user prompt + few-shot template
- [ ] `gateways/linux_ssh_jump.py`:
  - `execute(host, command, mode="mock")` → dict
  - Mock mode: gọi `mock_ssh_gateway.execute()`
  - Wrap output: `=== START ===` ... `=== DONE ===`
- [ ] `agent/evidence.py`:
  - Assign E001, E002 theo thứ tự
  - Secret masking: regex `password=`, `token=`, `Bearer `
  - `build_jira_comment(evidence_list) → str markdown`
- [ ] `gates/gate4_evidence.py`: ≥2 evidence IDs, không có error critical

**Phase 5 — 04/08→08/08**
- [ ] `core/case_memory.py`:
  - ChromaDB local
  - `add_case(case_record)` — auto-index sau Done
  - `query_similar(ticket_features, top_k=3)` — hybrid search
  - Feature extractor từ ParsedTicket → embedding

**Phase 6-7 — 08/08→12/08**
- [ ] Viết `DEMO_SCRIPT.md` chi tiết (ai nói gì, click đâu)
- [ ] Viết `docs/PITCH_QA.md` (Q&A ban giám khảo)
- [ ] Chạy demo happy path 5 lần liên tiếp — sign-off
- [ ] Sign-off checklist D01→D14

---

## 👤 NGƯỜI B — Jira Lead

### Domain: "Ticket từ đâu vào, evidence báo cáo về đâu, data có cấu trúc gì"

**B là owner của toàn bộ vòng đời Jira**: nhận ticket vào → phân tích cấu trúc → đưa evidence ra → đóng ticket. B cũng lock schema vì schema bắt đầu từ cấu trúc ticket Jira.

#### Files Người B Sở Hữu

```
core/schemas.py                ← DATA CONTRACT (lock 22/07 EOD — UNBLOCKING)
app.py                         ← Flask server, tất cả API routes, SSE endpoint
integrations/jira_integration.py ← get_ticket(), add_comment(), transition_status()
harness/mock_jira_server.py    ← Mock Jira: HTML button + REST API nhận comment
tests/test_ticket_parser.py    ← ≥10 test cases verify parse đúng CTM-40422
tests/seeds/case_history.json  ← 3-5 seed cases lịch sử cho demo Case Memory
```

#### Việc Cần Làm (Theo Phase)

**Phase 0 — 22/07 (UNBLOCKING — DEADLINE CỨNG: 22/07 EOD)**
- [ ] Tạo `core/schemas.py` — Pydantic/dataclass models:
  - `Region`, `ParsedTicket`, `ActionPlanStep`, `ActionPlan`
  - `Evidence`, `ApprovalRequest`, `CloseoutDecision`, `CaseRecord`
- [ ] **Commit + báo A và C** — họ mới bắt đầu code được
- [ ] Chốt API response format cho `/api/run/{id}` và SSE events

**Phase 1 — 23/07→25/07**
- [ ] `app.py`:
  - `POST /api/jira/webhook` — nhận Jira webhook, tạo run_id, gọi A's state_machine
  - `GET/POST /api/trigger-demo` — trigger CTM-40422 mock
  - `GET /api/run/{run_id}` — trả run status + timeline JSON
  - `GET /api/runs` — list all runs
  - `GET /stream/{run_id}` — SSE stream (events: state_change, ai_log, evidence_added, closeout)
  - `POST /api/telegram/callback` — forward sang C's gate3_approval
- [ ] `integrations/jira_integration.py`:
  - `get_ticket(ticket_id) → ParsedTicket` (hoặc raw dict)
  - `add_comment(ticket_id, comment_markdown) → bool`
  - `transition_status(ticket_id, status) → bool`
  - Mock mode: không cần Jira thật

**Phase 2 — 25/07→28/07**
- [ ] `harness/mock_jira_server.py`:
  - Flask server port 5001
  - HTML page: nút "Create Ticket CTM-40422" đẹp
  - Bảng hiển thị comment log + status hiện tại
  - `POST /webhook` — phát CTM-40422 payload
  - `POST /comment` — nhận và lưu evidence comment
  - `PATCH /status` — nhận status transition
- [ ] `tests/test_ticket_parser.py`: ≥10 test cases (happy path + edge cases)

**Phase 5 — 04/08→08/08**
- [ ] `tests/seeds/case_history.json`: 3-5 case records realistic
  - Ít nhất 1 case giống CTM-40422 (để demo Case Memory retrieval)
  - Ít nhất 1 case Rejected (để demo negative learning)
- [ ] Verify jira_integration kết nối đúng với evidence.py của A

**Phase 6-7**
- [ ] SSE stream gửi đúng 4 event types: state_change, ai_log, evidence_added, closeout
- [ ] Verify dashboard C nhận SSE đúng định dạng

---

## 👤 NGƯỜI C — Bắn Cảnh Báo / Alerting Lead

### Domain: "Ai được thông báo, thông báo cái gì, hiển thị thế nào"

**C owns toàn bộ notification layer**: Telegram approval (gate quan trọng nhất trong demo), dashboard realtime, và test harness để verify toàn bộ hệ thống.

#### Files Người C Sở Hữu

```
integrations/telegram_bot.py   ← Bot handler, gửi approval, nhận callback, notify kết quả
gates/gate3_approval.py        ← Approval binding: ticket+run+hash+approver+expiry
static/index.html              ← Dashboard shell
static/app.js                  ← SSE client, panel rendering realtime
static/style.css               ← Dashboard styles (dark ops theme)
harness/fault_injector.py      ← Inject timeout/OOB/auth-fail để test failure path
harness/eval_suite.py          ← D01-D14 checker tự động
tests/test_approval.py         ← Approval binding, timeout, wrong approver
tests/test_e2e_ctm40422.py     ← Happy path + blocked path end-to-end
DESIGN.md                      ← UI spec (C sở hữu và update)
```

#### Việc Cần Làm (Theo Phase)

**Phase 0 — 22/07 (NGAY HÔM NAY — không chờ schema)**
- [ ] Tạo Telegram Bot qua @BotFather → lấy `TELEGRAM_BOT_TOKEN`
- [ ] Setup ngrok / localtunnel cho webhook URL (để nhận Telegram callback)
- [ ] Test gửi message + nhận callback button click
- [ ] Ghi `TELEGRAM_CHAT_ID` + `TELEGRAM_BOT_TOKEN` vào `.env.example`
- [ ] Confirm: bot hoạt động offline demo được không?

**Phase 1-2 — 23/07→28/07 (sau khi có schema từ B)**
- [ ] `integrations/telegram_bot.py`:
  - `send_approval_message(action_plan: ActionPlan) → str` — gửi plan + InlineKeyboard [Approve][Dry-run][Reject]
  - `handle_callback(update) → ApprovalStatus` — validate + return status
  - `send_notify(run_id, message, level) → None` — notify kết quả Done/Blocked
- [ ] `gates/gate3_approval.py`:
  - Generate approval_id
  - Gọi `telegram_bot.send_approval_message()`
  - Wait callback với timeout (300s)
  - Validate: hash match, approver in allowlist, not expired
  - Return: `ApprovalRequest` với status approved/rejected/expired

**Phase 3 — 28/07→31/07**
- [ ] `tests/test_approval.py`:
  - Test: callback đúng → approved
  - Test: hash sai → rejected
  - Test: timeout → expired
  - Test: approver không trong allowlist → rejected
  - Mock telegram_bot để test offline

**Phase 4 — 31/07→04/08**
- [ ] `harness/fault_injector.py`:
  - `inject_timeout(host)` — SSH response timeout
  - `inject_oob_ip(ticket)` — thêm IP ngoài CIDR
  - `inject_missing_evidence()` — xóa E002 trước Gate 4
  - `inject_destructive_cmd(plan)` — thêm rm -rf vào plan
- [ ] `tests/test_e2e_ctm40422.py`:
  - Happy path: trigger → approve → done
  - Blocked path: OOB IP → blocked
  - Blocked path: destructive cmd → denied
  - Blocked path: missing evidence → need_review

**Phase 5-6 — 04/08→11/08**
- [ ] `static/index.html` + `app.js` + `style.css`:
  - Sidebar: 5 nav items (Overview, Ticket, Plan, Evidence, KPI)
  - **Panel 1 — Run Timeline** (SSE state_change events realtime)
  - **Panel 2 — Parsed Ticket** (2 regions table: IP/gateway/NAT)
  - **Panel 3 — Action Plan** (steps list + risk badge)
  - **Panel 4 — AI Thinking Log** (SSE ai_log events, scrollable, với timestamp)
  - **Panel 5 — Approval Status** (pending/approved badge + approver info)
  - **Panel 6 — Evidence** (E001/E002 cards: command, status, masked summary)
  - **Panel 7 — KPI** (latency, cmd count, blocked count, evidence count)
  - **Button: "Trigger CTM-40422"** → POST `/api/trigger-demo`
  - **Button: "Reset Demo"** → clear run data + reload
- [ ] `harness/eval_suite.py`: check D01-D14 tự động, in PASS/FAIL

---

## 📅 Timeline Tổng Hợp

```
PHASE   DATE           A (Quy trình/Exec)         B (Jira)                C (Alert/Notify)
────────────────────────────────────────────────────────────────────────────────────────────
0       22/07          Viết 3 rule JSON files     ⚡ LOCK schemas.py      ⚡ Setup Telegram bot
                       Chờ schema từ B             Commit + báo A+C        Test callback

1       23-25/07       State machine               app.py API routes       Telegram bot handler
                       ticket_parser               jira_integration        gate3_approval

2       25-28/07       mock_ssh_responses.json     mock_jira_server.py     test_approval.py
                       mock_ssh_gateway.py         test_ticket_parser      (viết mock telegram)
                       gate1, gate2, policy.py

3       28-31/07       AI Planner skeleton         Verify jira adapter     fault_injector
                       prompts.py                  test_ticket_parser 10x  test_e2e scaffold

4       31-04/08       SSH executor complete       Case seed data          test_e2e_ctm40422
                       evidence.py + gate4         seeds/case_history.json eval_suite.py

5       04-08/08       Case memory (CBR)           SSE stream verify       Dashboard scaffold
                       AI Planner full             Verify B→C SSE format   Timeline + Ticket panel

6       08-11/08       Polish AI trace logging     Final SSE events        Dashboard polish
                       DEMO_SCRIPT draft           Demo Jira mock UI       AI Thinking panel
                                                                            KPI panel

7       11-12/08       DEMO_SCRIPT final           Integration fix         Full test suite
                       PITCH_QA.md                 Backup video            eval_suite pass
                       Demo 5x happy               13/08 → Jira backup     13/08 → Dashboard op
13/08   HACKATHON      Presenter + explain AI      Technical Jira Q&A      Telegram Approver op
```

---

## 🔗 Integration Handoffs

| # | Từ | Đến | Nội dung | Deadline |
|---|----|----|---------|---------|
| **H1** | **B → A & C** | Schema lock | `core/schemas.py` committed | **22/07 EOD** |
| **H2** | **A → C** | Rule files | 3 JSON files trong `rules/` | **23/07** |
| **H3** | **B → A** | Jira adapter | `jira_integration.py` với `add_comment()` | **28/07** |
| **H4** | **A → B** | Parser verify | A parse CTM-40422 → B xác nhận đúng ticket | **28/07** |
| **H5** | **B → C** | SSE format | Xác nhận 4 event types, C test nhận | **28/07** |
| **H6** | **B → A** | Case seed | `tests/seeds/case_history.json` | **04/08** |
| **H7** | **ALL** | E2E checkpoint | Chạy `test_e2e_ctm40422.py` cùng nhau | **07/08** |

---

## ⚠️ Risk Register

| Risk | Owner | Impact | Phòng ngừa |
|------|-------|--------|-----------|
| B chậm lock schema → A+C block | B | Critical | Deadline cứng 22/07 EOD |
| Telegram callback lỗi trong demo | C | Critical | Setup Phase 0, test nhiều lần |
| Mock SSH output không đủ thật | A | High | A copy từ terminal lab thật |
| AI Planner timeout → demo đứng | A | High | Deterministic fallback luôn sẵn |
| SSE disconnect → dashboard đứng | C | High | Heartbeat + polling fallback |
| Jira mock không nhận comment | B | High | Test mock_jira_server.py sớm |
| Merge conflict | All | Medium | Strict file ownership |

---

## ✅ Definition of Done

Feature được coi là DONE khi:
1. Code pass unit test của feature đó
2. Update `FEATURE_MATRIX.md` từ 🔲 → ✅
3. Nếu là schema change → update `ARCHITECTURE.md` và announce team
4. Không làm break feature của người khác (chạy `pytest tests/` trước khi commit)
