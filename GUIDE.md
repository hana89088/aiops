# FCI OpsPilot — Guide

> Quick reference cho team. Last updated: 2026-07-22

## Chạy Nhanh (Dev)

```bat
# 1. Tạo venv + cài dependencies
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

# 2. Copy và điền .env
copy .env.example .env

# 3. Chạy mock Jira (Terminal 1 — port 5001)
python harness/mock_jira_server.py

# 4. Chạy agent server (Terminal 2 — port 5000)
python app.py

# 5. Mở dashboard
http://localhost:5000
```

## Demo Flow (3 phút)

```
1. Mở http://localhost:5000           ← Dashboard
2. Mở Telegram demo group            ← Người A cầm điện thoại
3. Click "Trigger CTM-40422"         ← C thực hiện
4. Dashboard: parsing → plan         ← Giải thích
5. Telegram: nhận approval message   ← A bấm Approve
6. Dashboard: executing → evidence   ← Giải thích
7. Dashboard: Done + E001/E002       ← Kết quả
```

## Verify Nhanh

```bat
# Health check
curl http://localhost:5000/health

# Run tests
python -m pytest tests/ -v

# Run e2e
python tests/test_e2e_ctm40422.py

# Run eval suite (demo checklist)
python harness/eval_suite.py
```

## Branch Convention

```
feature/ai-core     ← Người B
feature/exec-ui     ← Người C
feature/ops-domain  ← Người A
main                ← Stable, merge qua PR
```

## Schema Lock Rule

> Không ai đổi schema trong `ARCHITECTURE.md#Data Contracts` hoặc `core/schemas.py`
> mà không announce nhóm trước.

## Files Quan Trọng

- `ARCHITECTURE.md` — Kiến trúc, schema, API contracts
- `TEAM_PLAN.md` — Phân công chi tiết, timeline, handoffs
- `FEATURE_MATRIX.md` — Status từng feature (cập nhật thường xuyên)
- `INTEGRATION_GUIDE.md` — **Đọc này để không bị conflict** — Git workflow, interface contracts, anti-patterns
- `DESIGN.md` — Dashboard UI spec (dành cho Người C)
- `qa.contract.json` — Machine-readable QA contract
