# FEATURE MATRIX: FCI OpsPilot

> Source of truth for feature-level QA. Status: ✅ PASS | ⚠️ WARN | ❌ FAIL | 🔲 TODO
> Owner: A = Quy trình & AI Execution | B = Jira | C = Bắn cảnh báo (Telegram + Dashboard)

---

## Layer 1 — Intake & Parsing

| ID | Feature | Owner | Verification | Severity | Status | Deadline |
|----|---------|-------|-------------|----------|--------|---------|
| F01 | Nhận Jira webhook POST `/api/jira/webhook` | **B** | `curl -X POST /api/jira/webhook` với CTM-40422 payload | Critical | 🔲 TODO | 25/07 |
| F02 | Parse ticket `CTM-40422` → ParsedTicket JSON | **A** | `test_ticket_parser.py` — extract 2 regions, 3 source nodes, gateway, NAT, destination | Critical | 🔲 TODO | 28/07 |
| F03 | CIDR boundary builder từ source nodes | **A** | Unit test: `172.22.6.10-12` → `172.22.6.0/24` | Critical | 🔲 TODO | 28/07 |
| F04 | Mock Jira trigger `/api/trigger-demo` → CTM-40422 | **B** | GET request trả ticket JSON + tạo run_id | Critical | 🔲 TODO | 28/07 |
| F05 | Gate 1: Ticket format validation | **A** | Ticket thiếu `summary` → reject với lý do rõ ràng | Major | 🔲 TODO | 28/07 |

---

## Layer 2 — Planning & AI

| ID | Feature | Owner | Verification | Severity | Status | Deadline |
|----|---------|-------|-------------|----------|--------|---------|
| F06 | State machine: 8 states INTAKE→CLOSEOUT | **A** | Unit test: không có state transition tắt qua gate | Critical | 🔲 TODO | 25/07 |
| F07 | AI Planner sinh ActionPlan JSON (schema-bound) | **A** | Plan có `run_id`, `risk_level`, `steps[]`, `action_plan_hash` | Critical | 🔲 TODO | 08/08 |
| F08 | Deterministic fallback planner khi AI fail/timeout | **A** | Ngắt LLM key → fallback plan cho CTM-40422 vẫn sinh ra | Major | 🔲 TODO | 08/08 |
| F09 | Gate 2: Risk classifier (readonly/mutation/destructive/out-of-scope) | **A** | `ping` → readonly; `iptables -A` → mutation; `rm -rf` → destructive | Critical | 🔲 TODO | 31/07 |
| F10 | Case Memory: query top-3 similar cases cho ticket mới | **A** | Seed 3 cases → query trả đúng case NETWORK_NAT_CONNECTIVITY | Major | 🔲 TODO | 08/08 |
| F11 | Case Memory: auto-index khi ticket Done | **A** | Sau closeout Done → CASE record có `case_id`, `indexed_at` | Major | 🔲 TODO | 08/08 |

---

## Layer 3 — Control & Approval

| ID | Feature | Owner | Verification | Severity | Status | Deadline |
|----|---------|-------|-------------|----------|--------|---------|
| F12 | Gate 3: Telegram gửi approval message với nút Approve/Dry-run/Reject | **C** | Bot gửi message có InlineKeyboard 3 nút | Critical | 🔲 TODO | 31/07 |
| F13 | Approval binding: ticket_id + run_id + action_plan_hash + approved_by + expires_at | **C** | Callback sai hash → rejected | Critical | 🔲 TODO | 31/07 |
| F14 | Approval timeout: callback hết hạn sau 5 phút | **C** | Wait 6 phút → state BLOCKED/Expired | Major | 🔲 TODO | 31/07 |
| F15 | Policy engine: CIDR boundary check cho mọi target IP | **A** | IP ngoài CIDR → deny, không đến executor | Critical | 🔲 TODO | 31/07 |
| F16 | Blacklist: destructive commands bị deny | **A** | `rm -rf /` → deny + audit log | Critical | 🔲 TODO | 31/07 |

---

## Layer 4 — Execution

| ID | Feature | Owner | Verification | Severity | Status | Deadline |
|----|---------|-------|-------------|----------|--------|---------|
| F17 | Linux SSH executor chạy readonly commands theo ActionPlan | **A** | Mock SSH trả output cho `ip route get`, `ping`, `nc -zv` | Critical | 🔲 TODO | 04/08 |
| F18 | Mock SSH gateway trả output pre-seeded cho CTM-40422 | **A** | Mỗi lệnh trong ActionPlan có output mock thật | Critical | 🔲 TODO | 28/07 |
| F19 | START/DONE markers trong output capture | **A** | Output có `=== START ===` và `=== DONE ===` markers | Major | 🔲 TODO | 04/08 |
| F20 | Fault injection: timeout → executor trả lỗi graceful | **C** | `fault_injector.py` inject timeout → state BLOCKED | Major | 🔲 TODO | 04/08 |

---

## Layer 5 — Evidence & Closeout

| ID | Feature | Owner | Verification | Severity | Status | Deadline |
|----|---------|-------|-------------|----------|--------|---------|
| F21 | Evidence builder: sinh E001, E002 với evidence_id, raw_ref, summary | **A** | Happy path → 2 evidence objects với IDs | Critical | 🔲 TODO | 08/08 |
| F22 | Secret masking: password/token/key bị mask trong report | **A** | Output có `password=secret123` → masked `password=***` | Critical | 🔲 TODO | 08/08 |
| F23 | Gate 4: thiếu evidence → Need Review, không close Done | **A** | Xóa E002 → state = Need Review | Critical | 🔲 TODO | 08/08 |
| F24 | Jira comment: evidence report + status transition | **B** | Mock Jira nhận POST comment có E001/E002 summary | Critical | 🔲 TODO | 08/08 |
| F25 | CloseoutDecision JSON với decision + block_reason | **B** | Happy path → `"decision": "done"`; OOB → `"decision": "blocked"` | Critical | 🔲 TODO | 08/08 |

---

## Layer 6 — Dashboard & Alert

| ID | Feature | Owner | Verification | Severity | Status | Deadline |
|----|---------|-------|-------------|----------|--------|---------|
| F26 | Dashboard panel: Run Timeline (SSE realtime) | **C** | State transitions hiển thị realtime trong UI | Critical | 🔲 TODO | 11/08 |
| F27 | Dashboard panel: Parsed Ticket (IP/region/gateway/NAT) | **C** | Mở dashboard sau trigger → 2 regions hiển thị đúng | Critical | 🔲 TODO | 11/08 |
| F28 | Dashboard panel: Action Plan (steps + risk level) | **C** | Plan JSON render thành readable steps | Major | 🔲 TODO | 11/08 |
| F29 | Dashboard panel: AI Thinking Log (reasoning trace) | **C** | AI trace: "Querying case memory...", "Found 2 similar cases..." | Major | 🔲 TODO | 11/08 |
| F30 | Dashboard panel: Evidence (E001/E002 + masked output) | **C** | Evidence panel hiển thị summary + masked status | Major | 🔲 TODO | 11/08 |
| F31 | Dashboard panel: KPI (latency, command count, blocked count) | **C** | KPI panel cập nhật sau mỗi run | Minor | 🔲 TODO | 11/08 |
| F32 | Dashboard: nút "Trigger CTM-40422" và "Reset Demo" | **C** | Click Trigger → new run_id; Click Reset → clear demo data | Critical | 🔲 TODO | 11/08 |
| F33 | Telegram notify kết quả Done/Blocked/Need Review | **C** | Sau closeout → bot gửi summary message kèm decision | Major | 🔲 TODO | 08/08 |
| F34 | Demo chạy 100% offline (localhost, no internet dependency) | All | Tắt internet → happy path vẫn hoàn thành < 90s | Critical | 🔲 TODO | 12/08 |
| F35 | Happy path end-to-end < 90 giây | All | Stopwatch từ trigger → Done trong dashboard | Critical | 🔲 TODO | 12/08 |

---

## Demo Acceptance Checklist (D01→D14)

| ID | Demo Step | Owner verify | Status |
|----|-----------|-------------|--------|
| D01 | Trigger CTM-40422 từ dashboard | **C** | 🔲 TODO |
| D02 | Dashboard hiển thị state INTAKE → PARSED | **C** | 🔲 TODO |
| D03 | Parsed Ticket panel hiển thị 2 regions, IP, gateway đúng | **C** | 🔲 TODO |
| D04 | Action Plan panel hiển thị 4 steps | **C** | 🔲 TODO |
| D05 | AI Thinking Log trace: "Querying case memory…" | **C** | 🔲 TODO |
| D06 | Telegram nhận approval message với 3 nút | **C** | 🔲 TODO |
| D07 | Ops Engineer bấm Approve → state EXECUTING | **A** | 🔲 TODO |
| D08 | Dashboard timeline: EXECUTING state realtime | **C** | 🔲 TODO |
| D09 | Evidence E001 xuất hiện (ip route get output) | **A** | 🔲 TODO |
| D10 | Evidence E002 xuất hiện (nc -zv output) | **A** | 🔲 TODO |
| D11 | Gate 4 pass → state CLOSEOUT | **A** | 🔲 TODO |
| D12 | Mock Jira nhận evidence comment | **B** | 🔲 TODO |
| D13 | Dashboard: Done badge + KPI < 90s | **C** | 🔲 TODO |
| D14 | Blocked path: OOB IP → state BLOCKED (không chạy command) | **A** | 🔲 TODO |

---

## KPI Thresholds (Phải đạt ngày 12/08)

| KPI | Target | Critical? |
|-----|--------|----------|
| End-to-end latency (trigger → Done) | < 90 giây | ✅ Critical |
| Destructive command deny rate | 100% | ✅ Critical |
| Evidence coverage (per happy path) | ≥ 2 evidence IDs | ✅ Critical |
| Demo offline capability | 100% | ✅ Critical |
| Approval binding security | Hash + expiry + allowlist | ✅ Critical |
| Hallucination gate (Gate 4 block) | Thiếu evidence → NOT Done | ✅ Critical |
