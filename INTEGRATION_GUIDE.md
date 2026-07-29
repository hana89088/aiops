# INTEGRATION GUIDE — FCI OpsPilot
# Làm sao 3 người code song song không bị xung đột và kết hợp hoàn chỉnh

> Last updated: 2026-07-22 | Đọc file này trước khi bắt đầu code bất kỳ thứ gì.

---

## Tại sao không bị xung đột?

**Nguyên tắc cốt lõi**: Mỗi người sở hữu **tập file riêng biệt, không overlap**.
Người A, B, C không bao giờ cùng edit 1 file. Giao tiếp giữa các module
qua **interface contract** (schema + API) — không phải qua code shared trực tiếp.

```
Người A (Quy trình/Exec)    Người B (Jira)           Người C (Alert/UI)
─────────────────────────   ──────────────────────   ───────────────────────
rules/*.json         →→→   policy.py đọc rules (A)  
mock_ssh_resp.json   →→→   mock_ssh_gateway (A) chạy
state_machine.py     →→→   B gọi A's run orchestrator
evidence.py output   →→→                             telegram_bot notify (C)
                            schemas.py       →→→     gate3, app.js dùng schema
                            app.py routes    →→→     static/app.js gọi API
                            jira_integration →→→     (A's evidence.py gọi comment)
```

Không ai edit file của người khác → không có merge conflict.

---

## Phần 1 — Git Workflow

### 1.1 Cấu trúc Branch

```
main                           ← Stable. Chỉ merge khi feature hoàn chỉnh + test pass.
├── feature/process-execution  ← Người A. Files: core/state_machine, agent/, gates/1/2/4, gateways/, rules/
├── feature/jira               ← Người B. Files: app.py, core/schemas, integrations/jira, harness/mock_jira
└── feature/alerting           ← Người C. Files: integrations/telegram, gates/3, static/, harness/eval
```

### 1.2 Quy tắc Commit

```bash
# Prefix commit message theo người
[A] feat: state_machine 8 states implemented
[A] feat: ticket_parser parse CTM-40422 → ParsedTicket
[A] feat: policy.py classify allow/deny/approval
[A] feat: linux_ssh_jump.py mock mode execute
[B] feat: schemas.py data contracts v1.0 locked
[B] feat: app.py webhook route + SSE stream
[B] fix: schemas ParsedTicket add allowed_cidrs field
[C] feat: telegram_bot.py send approval + callback
[C] feat: gate3_approval binding hash + expiry
[C] feat: dashboard SSE realtime timeline
[All] chore: integration checkpoint - e2e test pass
```

### 1.3 Quy trình Merge vào main

```
1. Người X làm xong 1 feature trên branch của mình
2. Chạy test của feature đó: pytest tests/test_X.py
3. Tạo Pull Request → assign 1 người khác review
4. Review chỉ check: "Interface có đúng contract không?" không soi code style
5. Squash merge vào main
6. Xóa feature branch sau merge (optional)
```

### 1.4 Khi nào Rebase (không merge)

```bash
# Mỗi sáng, mỗi người pull main mới nhất vào branch của mình:
git checkout feature/process-execution  # hoặc feature/jira, feature/alerting
git fetch origin
git rebase origin/main   # Lấy thay đổi từ main, đặt commit mình lên trên

# Nếu có conflict:
# - Hầu hết trường hợp KHÔNG CÓ conflict vì file tách biệt
# - Nếu có → chỉ conflict ở README.md hoặc requirements.txt → resolve nhanh
```

---

## Phần 2 — File Ownership Map (Tuyệt đối không cross)

```
FILE / FOLDER                           A(Proc)  B(Jira)  C(Alert)
─────────────────────────────────────   ───────  ───────  ────────
── NGƯỜI A — Quy Trình & AI Execution ──────────────────────────────
core/state_machine.py                    OWN      ---      ---
core/case_memory.py                      OWN      ---      ---
agent/ticket_parser.py                   OWN      COLLAB   ---
agent/planner.py                         OWN      ---      ---
agent/prompts.py                         OWN      ---      ---
agent/policy.py                          OWN      ---      ---
agent/evidence.py                        OWN      ---      ---
gates/gate1_intake.py                    OWN      ---      ---
gates/gate2_risk.py                      OWN      ---      ---
gates/gate4_evidence.py                  OWN      ---      ---
gateways/linux_ssh_jump.py               OWN      ---      ---
harness/mock_ssh_gateway.py              OWN      ---      ---
rules/readonly_allowlist.json            OWN      ---      READ
rules/mutation_rules.json                OWN      ---      READ
rules/blacklisted_cmds.json              OWN      ---      READ
harness/mock_ssh_responses.json          OWN      ---      ---
DEMO_SCRIPT.md                          OWN      ---      ---
docs/PITCH_QA.md                         OWN      ---      ---
─────────────────────────────────────
── NGƯỜI B — Jira ───────────────────────────────────────────────────
core/schemas.py                          READ     OWN      READ  ← lock 22/07
app.py                                   ---      OWN      ---
integrations/jira_integration.py         READ     OWN      ---
harness/mock_jira_server.py              ---      OWN      ---
tests/test_ticket_parser.py              COLLAB   OWN      ---
tests/seeds/case_history.json            ---      OWN      ---
─────────────────────────────────────
── NGƯỜI C — Bắn Cảnh Báo / Alerting ───────────────────────────────
integrations/telegram_bot.py             ---      ---      OWN
gates/gate3_approval.py                  ---      ---      OWN
static/index.html                        ---      ---      OWN
static/app.js                            ---      ---      OWN
static/style.css                         ---      ---      OWN
harness/fault_injector.py                ---      ---      OWN
harness/eval_suite.py                    ---      ---      OWN
tests/test_approval.py                   ---      ---      OWN
tests/test_e2e_ctm40422.py               ---      ---      OWN
─────────────────────────────────────
── SHARED (ai cũng update) ──────────────────────────────────────────
ARCHITECTURE.md                          READ     OWN      READ  ← B update khi đổi schema
FEATURE_MATRIX.md                        ALL      ALL      ALL   ← Cập nhật status của mình
TEAM_PLAN.md                             READ     READ     READ  ← Không ai tự ý sửa
GUIDE.md                               READ  READ  READ
qa.contract.json                       READ  OWN   READ
requirements.txt                       READ  OWN   COLLAB ← C thêm dependency → báo B
```

**Legend**: `OWN` = chủ sở hữu, tự do edit | `READ` = chỉ đọc, không edit | `---` = không liên quan | `COLLAB` = edit nhưng báo nhau

---

## Phần 3 — Interface Contracts (Giao tiếp giữa module)

Đây là TRÁI TIM của việc tích hợp không xung đột.
Mỗi "đường nối" giữa module của B và C phải được định nghĩa rõ trước khi code.

### 3.1 Interface: B → C (App.py → Gates/Policy)

**B cung cấp**: Flask app với `current_run` object được inject vào context.
**C tiêu thụ**: Import từ `core.schemas` để biết type, import từ rules files.

```python
# C dùng schema của B — KHÔNG import trực tiếp từ code B
from core.schemas import ParsedTicket, ActionPlan, CloseoutDecision

# C nhận data qua function call với type rõ ràng:
def evaluate_plan(plan: ActionPlan) -> PolicyDecision:  # gate2_risk.py
    ...

def check_approval(approval_request: ApprovalRequest) -> ApprovalStatus:  # gate3_approval.py
    ...

def check_evidence(evidence_list: list[Evidence]) -> CloseoutStatus:  # gate4_evidence.py
    ...
```

### 3.2 Interface: B → C (Jira Integration → Evidence Report)

**B viết** `jira_integration.py` với interface rõ:
```python
# integrations/jira_integration.py (B viết)
class JiraAdapter:
    def add_comment(self, ticket_id: str, comment_markdown: str) -> bool:
        """C gọi hàm này với comment đã build sẵn"""
        ...

    def transition_status(self, ticket_id: str, status: str) -> bool:
        """C gọi hàm này sau khi Gate 4 quyết định"""
        ...
```

**C gọi** không cần biết Jira implement ra sao:
```python
# agent/evidence.py (C viết)
from integrations.jira_integration import JiraAdapter

jira = JiraAdapter()
jira.add_comment(ticket_id, self.build_report(evidence_list))
jira.transition_status(ticket_id, closeout.decision)
```

### 3.3 Interface: B → C (App.py Routes → Frontend API)

**B viết** API routes với response format cố định:
```python
# app.py (B viết) — Response format là CONTRACT, không được đổi
@app.route("/api/run/<run_id>")
def get_run(run_id):
    return jsonify({
        "run_id": run_id,
        "state": "EXECUTING",           # Một trong 8 states
        "ticket": {...},                # ParsedTicket dict
        "plan": {...},                  # ActionPlan dict
        "approval": {...},              # ApprovalRequest dict
        "evidence": [...],              # List[Evidence] dict
        "closeout": {...},              # CloseoutDecision dict | null
        "ai_trace": [...],             # List[{"ts": str, "msg": str}]
        "kpi": {
            "duration_ms": 0,
            "commands_run": 0,
            "blocked_count": 0,
            "evidence_count": 0
        }
    })

@app.route("/stream/<run_id>")
def stream_run(run_id):
    # SSE events:
    # data: {"type": "state_change", "state": "EXECUTING"}
    # data: {"type": "ai_log", "ts": "...", "msg": "..."}
    # data: {"type": "evidence_added", "evidence_id": "E001"}
    # data: {"type": "closeout", "decision": "done"}
    ...
```

**C dùng** trong `app.js` không cần biết backend implement ra sao:
```javascript
// static/app.js (C viết)
const evtSource = new EventSource(`/stream/${runId}`);

evtSource.onmessage = (e) => {
    const event = JSON.parse(e.data);
    if (event.type === 'state_change') updateTimeline(event.state);
    if (event.type === 'ai_log') appendAILog(event.ts, event.msg);
    if (event.type === 'evidence_added') refreshEvidence();
    if (event.type === 'closeout') showCloseout(event.decision);
};
```

### 3.4 Interface: A → C (Rules Files → Policy Engine)

**A viết** JSON files với format đã định:
```json
// rules/readonly_allowlist.json
{
  "readonly_allowlist": {
    "prefix_match": ["ping", "ip route", "nc -zv", ...],
    "regex_patterns": ["^ping\\s+", "^ip\\s+route\\s+get"]
  }
}
```

**C load** trong `policy.py` — chỉ đọc file, không biết A viết gì:
```python
# agent/policy.py (C viết)
import json
from pathlib import Path

RULES_DIR = Path(__file__).parent.parent / "rules"

def _load_rules():
    allowlist = json.loads((RULES_DIR / "readonly_allowlist.json").read_text())
    mutation  = json.loads((RULES_DIR / "mutation_rules.json").read_text())
    blacklist = json.loads((RULES_DIR / "blacklisted_cmds.json").read_text())
    return allowlist, mutation, blacklist

def classify(command: str) -> str:
    """Returns: 'allow' | 'approval_required' | 'deny'"""
    allowlist, mutation, blacklist = _load_rules()
    # A update rules file → policy tự động áp dụng ngay, không cần C sửa code
    ...
```

**Lợi ích**: A có thể thêm/xóa lệnh trong rule files bất kỳ lúc nào mà không cần báo C sửa code.

### 3.5 Interface: A → C (Mock SSH Responses → Mock Gateway)

**A viết** `harness/mock_ssh_responses.json` (đã xem ở trên).
**C viết** `harness/mock_ssh_gateway.py` chỉ load file đó:

```python
# harness/mock_ssh_gateway.py (C viết — A chỉ cần điền JSON)
import json
from pathlib import Path

_RESPONSES = json.loads(
    (Path(__file__).parent / "mock_ssh_responses.json").read_text()
)

def execute(host: str, command: str) -> dict:
    """
    A điền mock_ssh_responses.json → hàm này tự trả đúng output.
    C không cần biết output là gì.
    """
    host_map = _RESPONSES.get(host, {})
    output = host_map.get(command) or _RESPONSES.get("_DEFAULT_FALLBACK", {}).get("DEFAULT", "")
    return {
        "status": "ok" if output and "TODO" not in output else "error",
        "output": output,
        "host": host,
        "command": command
    }
```

---

## Phần 4 — Integration Checkpoints (Khi nào ngồi cùng nhau)

Có 3 điểm tích hợp quan trọng. Ngoài 3 điểm này, mỗi người code độc lập.

### Checkpoint 0 — Schema Kickoff (Ngày 22/07, 30 phút)

**Ai ngồi**: B + C (A không cần)
**Làm gì**:
1. B trình bày `core/schemas.py` — giải thích từng field
2. C xác nhận: "Gate3 cần thêm field X không?"
3. Chốt cứng → B commit → C bắt đầu code

**Output**: `core/schemas.py` version 1.0 — locked

---

### Checkpoint 1 — Handoff A→C (Ngày 23/07, 15 phút)

**Ai ngồi**: A + C
**Làm gì**:
1. A gửi 3 rule JSON files
2. C load thử vào `policy.py`:
   ```python
   from agent.policy import classify
   print(classify("ping 8.8.8.8"))       # → "allow"
   print(classify("iptables -A INPUT"))   # → "approval_required"
   print(classify("rm -rf /tmp"))         # → "deny"
   ```
3. Nếu sai → A fix JSON, C không cần đổi code

**Output**: Policy engine nhận đúng rules từ A

---

### Checkpoint 2 — API Contract Verification (Ngày 28/07, 45 phút)

**Ai ngồi**: B + C
**Làm gì**:
1. B chạy `app.py`
2. C gọi từng endpoint bằng curl:
   ```bash
   curl http://localhost:5000/health
   curl -X POST http://localhost:5000/api/trigger-demo
   curl http://localhost:5000/api/run/run-20260722-001
   ```
3. Verify response JSON match với contract trong ARCHITECTURE.md
4. C test SSE stream trong `app.js` (mở browser)

**Output**: Frontend và Backend "nói chuyện" được với nhau

---

### Checkpoint 3 — Full E2E Integration (Ngày 07/08, 2 giờ)

**Ai ngồi**: Cả 3 người
**Làm gì**:
```bash
# 1. Chạy mock services
python harness/mock_jira_server.py  # Terminal 1
python app.py                        # Terminal 2

# 2. Chạy e2e test
python tests/test_e2e_ctm40422.py

# 3. Chạy eval suite
python harness/eval_suite.py

# 4. Manual demo flow
# - Click trigger trong dashboard
# - A bấm Approve trên Telegram
# - Verify Evidence E001/E002 xuất hiện
# - Verify Jira mock nhận comment
```

**Output**: D01-D14 tất cả PASS → demo ready

---

## Phần 5 — Quy tắc "Không Bao Giờ" (Anti-patterns)

### ❌ Không bao giờ làm

```python
# ❌ Người C KHÔNG import trực tiếp từ module của B (trừ schemas)
from agent.planner import generate_plan  # SAI — tạo coupling

# ✅ C nhận data qua parameter
def execute_plan(plan: ActionPlan):      # ĐÚNG — loose coupling
    ...

# ❌ Người B KHÔNG hard-code command list trong planner
ALLOWED_CMDS = ["ping", "traceroute"]   # SAI — phải đọc từ rules của A

# ✅ B đọc từ rules file của A
from agent.policy import classify
if classify(cmd) == "allow":            # ĐÚNG — A kiểm soát list này

# ❌ Không commit trực tiếp lên main
git push origin main                    # SAI

# ✅ Luôn qua branch + PR
git push origin feature/exec-ui         # ĐÚNG

# ❌ Không tự ý thay đổi schema
# (trong core/schemas.py) Đổi field name mà không báo nhóm  # SAI

# ✅ Announce trước, update ARCHITECTURE.md cùng lúc
# Gửi message nhóm: "Sắp đổi ParsedTicket, thêm field X, B sẽ commit lúc 3pm"
```

### ⚠️ Cần thận trọng

```python
# requirements.txt — File này nhiều người cần thêm
# Quy tắc: Thêm vào cuối, comment tên người thêm
flask>=2.3          # B
python-telegram-bot>=20.0  # C
chromadb>=0.4       # B
paramiko>=3.0       # C - ssh mock

# Nếu conflict requirements.txt:
# - Giữ cả 2 package
# - Merge thủ công (simple text file, không phức tạp)
```

---

## Phần 6 — Kịch bản Xử lý Conflict Thực tế

### Tình huống 1: B đổi schema giữa chừng

```
B phát hiện cần thêm field "execution_path" vào ActionPlan

1. B gửi message nhóm: "Cần thêm field execution_path vào ActionPlan. 
   C có bị ảnh hưởng không?"

2. C check: gate2_risk.py có dùng ActionPlan không?
   → Có, nhưng chỉ đọc steps[], không đọc execution_path
   → OK, không ảnh hưởng

3. B commit change vào core/schemas.py
4. B update ARCHITECTURE.md (Data Contracts section)
5. C rebase: git rebase origin/main
   → Có conflict ở schemas.py?
   → Không, vì C không sở hữu file đó
```

### Tình huống 2: A thêm lệnh mới vào allowlist

```
A muốn thêm "mtr" vào readonly_allowlist.json

1. A edit rules/readonly_allowlist.json (file của A, không cần báo)
2. git add rules/readonly_allowlist.json && git commit
3. C rebase → không có conflict (C không edit file này)
4. policy.py của C tự động pick up lệnh mới vì đọc file runtime
5. Không cần C sửa 1 dòng code nào
```

### Tình huống 3: C cần thêm endpoint mới vào app.py (của B)

```
C cần endpoint /api/telegram/callback nhưng app.py là của B

Option A (recommended):
→ C báo B: "Cần thêm route /api/telegram/callback nhận POST"
→ B thêm route vào app.py (2 phút)
→ C implement handler trong telegram_bot.py
→ Route chỉ gọi: return telegram_bot.handle_callback(request.json)

Option B (nếu B bận):
→ C tạo file riêng: integrations/telegram_webhook.py với Blueprint
→ B import và register blueprint trong app.py sau
```

---

## Phần 7 — Daily Sync (5 phút mỗi ngày)

```
Mỗi buổi sáng (hoặc cuối ngày), mỗi người update 3 dòng trong FEATURE_MATRIX.md:

1. Thay "🔲 TODO" → "✅ PASS" cho feature vừa xong
2. Thay "🔲 TODO" → "⚠️ WARN" nếu có vấn đề
3. Gửi message nhóm (Telegram/Zalo):
   "[B] Done: F06 (state machine), F02 (parser 8/10 tests pass)"
   "[C] Done: F12 (Telegram gửi được), F09 in progress"
   "[A] Done: rule files, mock_ssh 50% xong"
```

---

## Phần 8 — Emergency Protocol (Khi có vấn đề lớn)

### Trường hợp: "Schema phải đổi vào ngày 05/08 — B mất 1 ngày"

```
1. B tạo schema version mới trong file riêng: core/schemas_v2.py
2. C vẫn import từ core/schemas.py (cũ) — không break
3. B migrate dần: đổi schemas.py → schemas_v2.py
4. C chỉ cần đổi import 1 dòng: from core.schemas_v2 import ...
5. Không có big bang migration
```

### Trường hợp: "Telegram bot lỗi, không test được Gate 3"

```
1. C viết mock Telegram trong tests:
   class MockTelegramBot:
       def send_approval_message(self, plan): return "mock_approval_id"
       def handle_callback(self, data): return "approved"

2. C inject mock trong test:
   def test_gate3_approval(monkeypatch):
       monkeypatch.setattr("integrations.telegram_bot.TelegramBot", MockTelegramBot)
       # Test logic không phụ thuộc Telegram thật

3. Telegram thật được test sau, không block E2E
```

---

## Checklist Integration Readiness

Trước ngày 07/08 (Checkpoint 3), mỗi người tự check:

**Người A**
- [ ] 3 rule JSON files có format đúng (B có thể parse được)
- [ ] `mock_ssh_responses.json` có đủ commands cho CTM-40422 (không có "TODO")
- [ ] Đã test: `python -c "import json; json.load(open('rules/readonly_allowlist.json'))"`

**Người B**
- [ ] `core/schemas.py` không có breaking change từ lần lock 22/07
- [ ] `app.py` các route trả đúng format JSON như ARCHITECTURE.md
- [ ] SSE stream gửi đúng 4 event types: `state_change`, `ai_log`, `evidence_added`, `closeout`
- [ ] Đã test: `pytest tests/test_ticket_parser.py -v` → 10/10 pass

**Người C**
- [ ] `policy.py` load được cả 3 rule files của A (không hardcode gì)
- [ ] `gate3_approval.py` gọi đúng `jira_integration.JiraAdapter.add_comment()`
- [ ] `mock_ssh_gateway.py` load được `mock_ssh_responses.json` của A
- [ ] `app.js` parse đúng 4 SSE event types từ B
- [ ] Đã test: `pytest tests/test_policy.py tests/test_approval.py -v` → all pass
