import os
import json
import logging
from flask import Flask, request, jsonify
from dotenv import load_dotenv
from integrations.telegram_bot import TelegramBot
from gates.gate3_approval import Gate3Approval

# Load environment variables
load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("fci-opspilot")

app = Flask(__name__)

@app.route("/", methods=["GET"])
def index():
    return jsonify({
        "status": "online",
        "service": "FCI OpsPilot - Autonomous Operations Agent",
        "casan_level": "Level 4 - Automated",
        "dual_gateways": {
            "path_1_cli": "Linux Jump Host (SSH ProxyJump)",
            "path_2_gui": "Windows Jump Host (Chrome CDP Port 9222)"
        }
    })

@app.route("/api/jira/webhook", methods=["POST"])
def jira_webhook():
    """Endpoint tiếp nhận Webhook sự kiện từ Jira Enterprise"""
    data = request.json or {}
    issue_key = data.get("issue", {}).get("key", "CTM-UNKNOWN")
    summary = data.get("issue", {}).get("fields", {}).get("summary", "")
    
    logger.info(f"Received Jira Webhook for Ticket {issue_key}: {summary}")
    
    # Kích hoạt AI Agent Engine xử lý Ticket bất đồng bộ
    # (Sẽ gọi core/agent_engine.py -> integrations/telegram_bot.py)
    return jsonify({
        "status": "received",
        "issue_key": issue_key,
        "message": f"FCI OpsPilot is processing ticket {issue_key}"
    }), 200

@app.route("/api/telegram/callback", methods=["POST"])
def telegram_callback():
    """Endpoint tiếp nhận Webhook callback từ Telegram Bot với xác thực Secret Token"""
    webhook_secret = os.getenv("TELEGRAM_WEBHOOK_SECRET", "").strip()
    if webhook_secret:
        header_secret = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
        if header_secret != webhook_secret:
            logger.warning("🔒 Unauthorized Telegram webhook request: Invalid or missing X-Telegram-Bot-Api-Secret-Token header.")
            return jsonify({
                "status": "error",
                "message": "Forbidden: Invalid secret token header"
            }), 403

    data = request.json or {}
    logger.info("Received Telegram callback webhook update.")
    
    bot = TelegramBot()
    result = bot.handle_callback(data)
    
    if result["status"] == "invalid":
        return jsonify({
            "status": "error",
            "message": result.get("error") or "Invalid callback query payload"
        }), 400
        
    # Gọi Gate 3 để cập nhật trạng thái phê duyệt và đánh thức thread đang chờ
    gate3 = Gate3Approval(bot)
    success = gate3.verify_and_resolve(
        run_id=result["run_id"],
        callback_status=result["status"],
        username=result["username"],
        plan_hash=result["hash"],
        user_role=result.get("role", "OPERATOR")
    )
    
    if not success:
        return jsonify({
            "status": "error",
            "message": "Gate3 failed to verify and resolve callback"
        }), 400
        
    return jsonify({
        "status": "success",
        "resolved_status": result["status"],
        "run_id": result["run_id"],
        "user_role": result.get("role")
    }), 200

@app.route("/trigger-test-ticket", methods=["GET", "POST"])
def trigger_test_ticket():
    """Endpoint phục vụ Demo Hackathon phát sự kiện Ticket CTM-40422 mẫu"""
    test_ticket = {
        "issue_key": "CTM-40422",
        "summary": "[IaaS] Hỗ trợ thông kết nối từ đến hệ thống Lakehouse",
        "description": "Region VHHL1: 172.22.6.10-12 -> Dest 10.102.62.93 via NAT 172.22.126.4\nRegion HCM02: 172.18.5.96-98 -> Dest 172.22.234.87 via NAT 172.19.58.227",
        "reporter": "Ticket Reporter",
        "assignee": "Ops Engineer"
    }
    logger.info(f"Triggered Hackathon Demo Ticket: {test_ticket['issue_key']}")
    return jsonify({
        "status": "triggered",
        "demo_ticket": test_ticket,
        "next_step": "Sending Action Plan to Telegram for Human Approval..."
    }), 200

if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    logger.info(f"Starting FCI OpsPilot Server on port {port}...")
    app.run(host="0.0.0.0", port=port, debug=True)
