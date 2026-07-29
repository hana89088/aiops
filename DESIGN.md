# FCI OpsPilot — Dashboard Design

> Reference: ops-v2 template. Owner: Người C (static/ files). Last updated: 2026-07-22

## Design Direction

- **Style**: Data-Dense Dashboard (dark theme, ops monitoring)
- **Pattern**: Real-Time Monitoring với SSE stream
- **Font**: Inter (Google Fonts)
- **Icons**: Lucide Icons (SVG inline)
- **Color**: Dark background `#0d1117`, accent `#2f81f7` (blue), `#3fb950` (green), `#f85149` (red), `#d29922` (yellow)

---

## Layout Contract

```
#app-shell [data-template-version="ops-v2"]
|-- #sidebar [aria-label="Primary navigation"]
|   |-- .sidebar-logo
|   |     |-- SVG icon (FCI OpsPilot logo)
|   |     └── "FCI OpsPilot"
|   └── .nav-items
|       |-- [Overview] data-pane="pane-overview"     ← Run Timeline
|       |-- [Ticket]   data-pane="pane-ticket"       ← Parsed Ticket
|       |-- [Plan]     data-pane="pane-plan"         ← Action Plan + AI Log
|       |-- [Evidence] data-pane="pane-evidence"     ← E001/E002 + Approval
|       └── [KPI]      data-pane="pane-kpi"          ← Metrics
└── #main-area
    |-- #topbar
    |   |-- .topbar-title "FCI OpsPilot"
    |   |-- .topbar-subtitle  (run_id hoặc "Ready")
    |   └── .topbar-actions
    |       |-- badge#system-status (Online/Processing)
    |       |-- button#btn-trigger "Trigger CTM-40422"   ← Primary action
    |       └── button#btn-reset   "Reset Demo"
    └── main#content
        |-- section.pane#pane-overview
        |-- section.pane#pane-ticket
        |-- section.pane#pane-plan
        |-- section.pane#pane-evidence
        └── section.pane#pane-kpi
```

---

## Pane Specifications

### Pane 1: Overview (pane-overview)

**Purpose**: Run timeline realtime — trung tâm của dashboard

```
+─────────────────────────────────────────────────────────+
│  Run Timeline                              run_id badge  │
│ ─────────────────────────────────────────────────────── │
│  ● INTAKE          2026-07-22 09:55:01  [✓ 0.1s]       │
│  ● PARSED          2026-07-22 09:55:02  [✓ 1.2s]       │
│  ● PLAN_READY      2026-07-22 09:55:04  [✓ 2.0s]       │
│  ⟳ WAIT_APPROVAL  2026-07-22 09:55:06  [pending...]    │
│  ○ EXECUTING                                            │
│  ○ EVIDENCE_CHECK                                       │
│  ○ CLOSEOUT                                             │
│ ─────────────────────────────────────────────────────── │
│  Last run: Done ✓  |  Duration: 45.2s  |  2 evidence   │
+─────────────────────────────────────────────────────────+
```

**SSE Events** (listen từ `/stream/{run_id}`):
- `state_change`: cập nhật badge và timestamp
- `ai_log`: append vào AI Thinking log
- `evidence_added`: cập nhật evidence panel

---

### Pane 2: Parsed Ticket (pane-ticket)

```
+─────────────────────────────────────────────────────────+
│  Parsed Ticket — CTM-40422                              │
│ ─────────────────────────────────────────────────────── │
│  Summary: Hỗ trợ thông kết nối tới Lakehouse           │
│  Action: connectivity_check                             │
│ ─────────────────────────────────────────────────────── │
│  Region │ Source Nodes    │ Gateway    │ Destination    │
│ ────────┼─────────────────┼────────────┼─────────────── │
│  VHHL1  │ 172.22.6.10-12  │ 172.22.6.1 │ 10.102.62.93  │
│  HCM02  │ 172.18.5.96-98  │ 172.18.5.1 │ 172.22.234.87 │
│ ─────────────────────────────────────────────────────── │
│  Allowed CIDRs: 172.22.6.0/24 | 172.18.5.0/24         │
+─────────────────────────────────────────────────────────+
```

---

### Pane 3: Plan & AI Log (pane-plan)

**Sub-section A: Action Plan**
```
+─────────────────────────────────────────────────────────+
│  Action Plan          Risk: [MEDIUM]  Mode: [READONLY]  │
│ ─────────────────────────────────────────────────────── │
│  S001 [✓] ip route get 10.102.62.93  → 172.22.6.1     │
│  S002 [✓] nc -zv -w 3 10.102.62.93 443  → 172.22.6.1  │
│  S003 [ ] ip route get 172.22.234.87 → 172.18.5.1     │
│  S004 [ ] nc -zv -w 3 172.22.234.87 443 → 172.18.5.1  │
+─────────────────────────────────────────────────────────+
```

**Sub-section B: AI Thinking Log**
```
+─────────────────────────────────────────────────────────+
│  AI Thinking Log                              [scroll]  │
│ ─────────────────────────────────────────────────────── │
│  09:55:01  Parsing ticket CTM-40422...                  │
│  09:55:02  Extracted 2 regions, 6 source nodes          │
│  09:55:02  Querying case memory for similar cases...    │
│  09:55:03  Found 2 similar cases: CASE-2026-001, 002   │
│  09:55:03  Applying few-shot context from past cases    │
│  09:55:04  Generating ActionPlan (risk: medium)...      │
│  09:55:04  Plan validated. 4 steps, 2 target hosts      │
│  09:55:04  Requesting Telegram approval...              │
+─────────────────────────────────────────────────────────+
```

---

### Pane 4: Evidence & Approval (pane-evidence)

**Approval Status**
```
+─────────────────────────────────────────────────────────+
│  Approval Gate                                          │
│  Status: [APPROVED ✓]  By: ops_engineer  At: 09:55:06  │
│  Hash: sha256:a1b2c3d4...  Expires: 09:60:06           │
+─────────────────────────────────────────────────────────+
```

**Evidence Cards**
```
+────────────────────────┐  +────────────────────────+
│  E001              [✓] │  │  E002              [✓] │
│  ─────────────────── │  │  ─────────────────── │
│  cmd: ip route get...  │  │  cmd: nc -zv -w 3...   │
│  host: 172.22.6.1      │  │  host: 172.22.6.1      │
│  status: ok            │  │  status: ok            │
│  masked: yes           │  │  masked: yes           │
│  ─────────────────── │  │  ─────────────────── │
│  "Route exists via     │  │  "Port 443 open.       │
│   NAT 172.22.126.4"   │  │   Connection success"  │
└────────────────────────┘  └────────────────────────+
```

---

### Pane 5: KPI (pane-kpi)

```
+──────────────┐ +──────────────┐ +──────────────┐ +──────────────+
│  Latency     │ │  Commands    │ │  Blocked     │ │  Evidence    │
│   45.2s      │ │     4        │ │     0        │ │     2        │
│  [< 90s ✓]  │ │  executed    │ │  actions     │ │  collected   │
└──────────────┘ └──────────────┘ └──────────────┘ └──────────────+
```

---

## Button IDs (required for QA)

| ID | Element | Action |
|----|---------|--------|
| `#btn-trigger` | Button | POST `/api/trigger-demo` |
| `#btn-reset` | Button | Clear run data + reload |
| `#system-status` | Badge | Green=online, Yellow=processing, Red=error |
| `#run-id-display` | Span | Current run_id |
| `#closeout-badge` | Badge | Done/Need Review/Blocked/Rejected |

## Color Tokens

```css
--color-bg:          #0d1117;  /* Page background */
--color-surface:     #161b22;  /* Card/panel background */
--color-border:      #30363d;  /* Dividers */
--color-text:        #e6edf3;  /* Primary text */
--color-text-muted:  #7d8590;  /* Secondary text */
--color-accent:      #2f81f7;  /* Blue - primary actions */
--color-success:     #3fb950;  /* Green - ok/done */
--color-warning:     #d29922;  /* Yellow - need review */
--color-error:       #f85149;  /* Red - blocked/fail */
--color-info:        #58a6ff;  /* Light blue - info badges */
```

## State Machine Badge Colors

| State | Color |
|-------|-------|
| INTAKE | `--color-text-muted` |
| PARSED, PLAN_READY | `--color-info` |
| WAIT_APPROVAL | `--color-warning` (pulse animation) |
| EXECUTING | `--color-accent` (spinner) |
| EVIDENCE_CHECK | `--color-accent` |
| CLOSEOUT → Done | `--color-success` |
| CLOSEOUT → Need Review | `--color-warning` |
| BLOCKED / REJECTED | `--color-error` |
