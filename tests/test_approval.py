import os
import time
import json
import pytest
import threading
from pathlib import Path
from core.schemas import ActionPlan, ActionPlanStep, ApprovalRequest
from gates.gate3_approval import Gate3Approval
from integrations.telegram_bot import TelegramBot
from app import app

# Cấu hình biến môi trường kiểm thử giả lập
os.environ["TELEGRAM_BOT_TOKEN"] = "mock"
os.environ["TELEGRAM_CHAT_ID"] = "123456789"
os.environ["TELEGRAM_ADMIN_ALLOWLIST"] = "admin_user"
os.environ["TELEGRAM_OPERATOR_ALLOWLIST"] = "ops_user1,ops_user2"
os.environ["APPROVAL_EXPIRY_SECONDS"] = "5"
os.environ["TELEGRAM_WEBHOOK_SECRET"] = "secret_token_123"

def test_happy_path_approval():
    """Kiểm tra luồng duyệt thành công (Happy Path) với role OPERATOR"""
    step = ActionPlanStep(
        id="S001",
        type="readonly_check",
        target="172.22.6.1",
        command="ip route get 10.102.62.93",
        expected_evidence="route check"
    )
    plan = ActionPlan(
        run_id="run-test-001",
        ticket_id="CTM-40422",
        risk_level="medium",
        execution_mode="readonly",
        steps=[step],
        action_plan_hash="sha256:abc123hash"
    )
    
    bot = TelegramBot()
    gate3 = Gate3Approval(bot)
    
    # 1. Yêu cầu duyệt
    req = gate3.request_approval(plan)
    assert req.status == "pending"
    assert req.action_plan_hash == "sha256:abc123hash"
    
    # 2. Giả lập callback từ Telegram từ user ops_user1
    def simulate_telegram_callback():
        time.sleep(0.5)
        success = gate3.verify_and_resolve(
            run_id="run-test-001",
            callback_status="approved",
            username="ops_user1",
            plan_hash="sha256:abc123hash",
            user_role="OPERATOR"
        )
        assert success is True
        
    thread = threading.Thread(target=simulate_telegram_callback)
    thread.start()
    
    # 3. Block luồng hiện tại để chờ quyết định
    resolved_req = gate3.wait_for_decision("run-test-001", timeout_seconds=3)
    assert resolved_req.status == "approved"
    assert resolved_req.approved_by == "ops_user1"
    assert "OPERATOR" in resolved_req.notes
    
    thread.join()

def test_dry_run_path_approval():
    """Kiểm tra duyệt chạy thử (Dry-run) với role ADMIN"""
    step = ActionPlanStep(
        id="S001",
        type="readonly_check",
        target="172.22.6.1",
        command="ip route get 10.102.62.93",
        expected_evidence="route check"
    )
    plan = ActionPlan(
        run_id="run-test-002",
        ticket_id="CTM-40422",
        risk_level="medium",
        execution_mode="readonly",
        steps=[step],
        action_plan_hash="sha256:dryrunhash"
    )
    
    bot = TelegramBot()
    gate3 = Gate3Approval(bot)
    
    gate3.request_approval(plan)
    
    def simulate_telegram_callback():
        time.sleep(0.5)
        success = gate3.verify_and_resolve(
            run_id="run-test-002",
            callback_status="dry_run",
            username="admin_user",
            plan_hash="sha256:dryrunhash",
            user_role="ADMIN"
        )
        assert success is True
        
    thread = threading.Thread(target=simulate_telegram_callback)
    thread.start()
    
    resolved_req = gate3.wait_for_decision("run-test-002", timeout_seconds=3)
    assert resolved_req.status == "dry_run"
    assert resolved_req.approved_by == "admin_user"
    assert "ADMIN" in resolved_req.notes
    
    thread.join()

def test_hash_mismatch_rejection():
    """Kiểm tra trường hợp mã Hash của Action Plan gửi lên callback sai khác với ban đầu"""
    step = ActionPlanStep(
        id="S001",
        type="readonly_check",
        target="172.22.6.1",
        command="ip route get 10.102.62.93",
        expected_evidence="route check"
    )
    plan = ActionPlan(
        run_id="run-test-003",
        ticket_id="CTM-40422",
        risk_level="medium",
        execution_mode="readonly",
        steps=[step],
        action_plan_hash="sha256:correct_hash"
    )
    
    bot = TelegramBot()
    gate3 = Gate3Approval(bot)
    
    gate3.request_approval(plan)
    
    def simulate_telegram_callback():
        time.sleep(0.5)
        success = gate3.verify_and_resolve(
            run_id="run-test-003",
            callback_status="approved",
            username="ops_user1",
            plan_hash="sha256:mismatched_wrong_hash"  # Hash bị sai lệch
        )
        assert success is False
        
    thread = threading.Thread(target=simulate_telegram_callback)
    thread.start()
    
    resolved_req = gate3.wait_for_decision("run-test-003", timeout_seconds=3)
    assert resolved_req.status == "rejected"
    assert "hash mismatch" in resolved_req.notes.lower()
    
    thread.join()

def test_rbac_roles():
    """Kiểm tra tính năng RBAC (ADMIN, OPERATOR, VIEWER)"""
    bot = TelegramBot()
    
    # User admin -> ADMIN
    assert bot.get_user_role("admin_user") == "ADMIN"
    # User operator -> OPERATOR
    assert bot.get_user_role("ops_user1") == "OPERATOR"
    # User lạ -> VIEWER
    assert bot.get_user_role("guest_user") == "VIEWER"

    # Giả lập payload từ VIEWER
    update_viewer = {
        "callback_query": {
            "id": "query_viewer_1",
            "from": {"username": "guest_user", "id": 999},
            "data": "approve:run-rbac-01:sha256:hash",
            "message": {"message_id": 100, "chat": {"id": 123456789}, "text": "OpsPilot"}
        }
    }
    res_viewer = bot.handle_callback(update_viewer)
    assert res_viewer["status"] == "invalid"
    assert res_viewer["role"] == "VIEWER"
    assert "VIEWER" in res_viewer["error"]

    # Giả lập payload từ ADMIN
    update_admin = {
        "callback_query": {
            "id": "query_admin_1",
            "from": {"username": "admin_user", "id": 111},
            "data": "approve:run-rbac-01:sha256:hash",
            "message": {"message_id": 100, "chat": {"id": 123456789}, "text": "OpsPilot"}
        }
    }
    res_admin = bot.handle_callback(update_admin)
    assert res_admin["status"] == "approved"
    assert res_admin["role"] == "ADMIN"

def test_chat_id_restriction():
    """Kiểm tra chặn callback từ Chat ID không hợp lệ"""
    bot = TelegramBot()
    
    update_unauthorized_chat = {
        "callback_query": {
            "id": "query_chat_bad",
            "from": {"username": "ops_user1", "id": 222},
            "data": "approve:run-chat-01:sha256:hash",
            "message": {"message_id": 200, "chat": {"id": 999999999}, "text": "OpsPilot"} # Chat ID sai
        }
    }
    
    res = bot.handle_callback(update_unauthorized_chat)
    assert res["status"] == "invalid"
    assert "unauthorized Chat ID" in res["error"]

def test_webhook_secret_token():
    """Kiểm tra xác thực Webhook Secret Token từ Flask level"""
    client = app.test_client()
    
    payload = {
        "callback_query": {
            "id": "q_secret",
            "from": {"username": "admin_user", "id": 111},
            "data": "approve:run-sec-01:sha256:hash",
            "message": {"message_id": 300, "chat": {"id": 123456789}, "text": "OpsPilot"}
        }
    }
    
    # 1. Gửi không có Header Secret -> 403 Forbidden
    resp1 = client.post("/api/telegram/callback", json=payload)
    assert resp1.status_code == 403
    
    # 2. Gửi với Header Secret sai -> 403 Forbidden
    resp2 = client.post(
        "/api/telegram/callback",
        json=payload,
        headers={"X-Telegram-Bot-Api-Secret-Token": "wrong_secret"}
    )
    assert resp2.status_code == 403
    
    # 3. Gửi với Header Secret đúng -> 400 hoặc 200 (vì run_id chưa registered ở Gate 3)
    resp3 = client.post(
        "/api/telegram/callback",
        json=payload,
        headers={"X-Telegram-Bot-Api-Secret-Token": "secret_token_123"}
    )
    # Vì run_id "run-sec-01" chưa đăng ký ở Gate 3 nên verify_and_resolve trả False -> 400
    assert resp3.status_code == 400
    assert "Gate3 failed" in resp3.json["message"]

def test_audit_log_generation():
    """Kiểm tra việc ghi file log audit (JSONL format)"""
    bot = TelegramBot()
    
    audit_file = Path("logs/telegram_audit.jsonl")
    initial_exists = audit_file.exists()
    
    # Trigger an audit event
    bot.audit_logger.log_event(
        event_type="TEST_EVENT",
        username="test_auditor",
        user_id="888",
        chat_id="123456789",
        run_id="run-audit-99",
        action="test_action",
        role="ADMIN",
        plan_hash="sha256:audithash",
        outcome="SUCCESS",
        details="Audit log test run"
    )
    
    assert audit_file.exists()
    
    with open(audit_file, "r", encoding="utf-8") as f:
        lines = f.readlines()
        
    last_line = lines[-1]
    log_data = json.loads(last_line)
    
    assert log_data["event_type"] == "TEST_EVENT"
    assert log_data["username"] == "test_auditor"
    assert log_data["role"] == "ADMIN"
    assert log_data["run_id"] == "run-audit-99"

def test_approval_timeout():
    """Kiểm tra trường hợp Operator không phản hồi sau timeout"""
    step = ActionPlanStep(
        id="S001",
        type="readonly_check",
        target="172.22.6.1",
        command="ip route get 10.102.62.93",
        expected_evidence="route check"
    )
    plan = ActionPlan(
        run_id="run-test-005",
        ticket_id="CTM-40422",
        risk_level="medium",
        execution_mode="readonly",
        steps=[step],
        action_plan_hash="sha256:somehash"
    )
    
    bot = TelegramBot()
    gate3 = Gate3Approval(bot)
    
    gate3.request_approval(plan)
    
    resolved_req = gate3.wait_for_decision("run-test-005", timeout_seconds=1)
    
    assert resolved_req.status == "expired"
    assert "timeout" in resolved_req.notes.lower()
