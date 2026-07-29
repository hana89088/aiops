# 🚀 FCI OpsPilot - Enterprise Autonomous L1/L2 Operations Agent

> **Ops [AI]Hackathon 2026 Project** | FPT Smart Cloud (FCI)  
> **Khung năng lực**: FPT CASAN ver. Alpha - **Level 4: Automated (AI Tự hành)**  
> **Mô hình**: **Dual Access Gateway Model** (Linux SSH ProxyJump + Windows Chrome CDP)

---

## 📌 TỔNG QUAN DỰ ÁN

`fci-opspilot` là dự án mã nguồn mới được xây dựng riêng cho cuộc thi Ops [AI]Hackathon 2026 của FPT Smart Cloud. Hệ thống tự động tiếp nhận ticket Jira (`CTM-40422`), phân tích tham số mạng, gửi kế hoạch hành động sang **Telegram** xin duyệt 1-click (**Human-in-the-Loop**), sau đó thực thi qua **Linux Jump Host** (lệnh CLI) hoặc **Windows Jump Host** (Chrome CDP Web UI), trích xuất bằng chứng `E001/E002` và tự động cập nhật Jira sang status `DONE`.

---

## 🏗️ CẤU TRÚC MÃ NGUỒN DỰ ÁN (PROJECT TREE)

```
fci-opspilot/
├── app.py                      # Server chính (Webhook Endpoint & Dashboard API)
├── requirements.txt            # Thư viện phụ thuộc Python
├── .env.example                # Cấu hình biến môi trường
│
├── core/                       # Bộ não xử lý của Agent
│   ├── agent_engine.py         # AI Agent Loop & State Machine
│   ├── router.py               # Phân loại Ticket & chọn Jump Host Path
│   ├── policy_engine.py        # Kiểm tra quy tắc an toàn (Readonly vs Mutation)
│   └── evidence_ledger.py      # Quản lý bằng chứng E001/E002 & Audit Trail
│
├── integrations/               # Các kết nối hệ thống bên ngoài
│   ├── jira_listener.py        # Nhận Jira Webhook & Đăng Comment Evidence
│   └── telegram_bot.py         # Telegram Bot gửi Alert & nhận nút [Approve]
│
├── skills/                     # Danh mục Kỹ năng Agent
│   ├── network_skill.py        # SSH ProxyJump qua Linux Bastion -> Target CLI
│   ├── cdp_skill.py            # Playwright Chrome CDP trên Windows Bastion
│   └── jira_skill.py           # Format Markdown & Jira Status Transition
│
├── gates/                      # 4 Cổng kiểm soát an toàn
│   ├── gate1_intake.py         # Validate Ticket Reporter
│   ├── gate2_risk.py           # Đánh giá Risk Level 1, 2, 3
│   ├── gate3_telegram.py       # Treo chờ nút bấm Approve từ Telegram
│   └── gate4_evidence.py       # Masking thông tin nhạy cảm trước khi comment
│
└── harness/                    # Môi trường kiểm thử & Giả lập Demo
    ├── mock_jira_server.py     # Nút bấm phát giả lập Ticket CTM-40422
    ├── mock_ssh_gateway.py     # Giả lập Linux Jump Terminal Output
    └── eval_suite.py           # Chấm điểm độ chính xác & an toàn của Agent
```

---

## 🚀 HƯỚNG DẪN CHẠY DEMO HACKATHON

### 1. Cài đặt Môi trường
```bash
python -m venv .venv
source .venv/bin/activate  # Trên Linux/Mac
# .venv\Scripts\activate   # Trên Windows

pip install -r requirements.txt
```

### 2. Cấu hình Biến Môi trường
Tạo file `.env` từ `.env.example`:
```env
TELEGRAM_BOT_TOKEN="your_telegram_bot_token"
TELEGRAM_CHAT_ID="your_telegram_chat_id"
JIRA_URL="https://jira.fptsmartcloud.com"
JIRA_API_TOKEN="your_jira_token"
OPENAI_API_KEY="your_llm_api_key"
```

### 3. Chạy Server Giả lập Demo (Harness)
```bash
# Terminal 1: Chạy Mock Jira Server
python harness/mock_jira_server.py

# Terminal 2: Chạy Core Agent Service
python app.py
```

### 4. Trigger Kịch bản Test `CTM-40422`
Truy cập `http://localhost:5000/trigger-test-ticket` hoặc bấm nút trên Telegram để xem AI Agent nhận ticket, gửi Action Plan xin duyệt và thực thi tự động!
