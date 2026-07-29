import os
import logging
import threading
from datetime import datetime, timedelta, timezone
from typing import Dict, Optional
from core.schemas import ActionPlan, ApprovalRequest, ApprovalStatus
from integrations.telegram_bot import TelegramBot

logger = logging.getLogger("fci-opspilot.gates.gate3")

# Biến toàn cục lưu trữ các yêu cầu phê duyệt đang chờ xử lý (Thread-safe)
_active_requests: Dict[str, ApprovalRequest] = {}
_active_events: Dict[str, threading.Event] = {}
_lock = threading.Lock()

class Gate3Approval:
    def __init__(self, bot: Optional[TelegramBot] = None):
        self.bot = bot or TelegramBot()

    def request_approval(self, action_plan: ActionPlan) -> ApprovalRequest:
        """
        Khởi tạo yêu cầu phê duyệt, gửi tin nhắn lên Telegram và đăng ký sự kiện chờ.
        """
        run_id = action_plan.run_id
        expiry_seconds = int(os.getenv("APPROVAL_EXPIRY_SECONDS", "300"))
        
        # Tính toán thời gian hết hạn (UTC ISO format)
        expires_at = (datetime.now(timezone.utc) + timedelta(seconds=expiry_seconds)).isoformat().replace("+00:00", "Z")
        
        req = ApprovalRequest(
            approval_id=f"approval-{run_id}",
            ticket_id=action_plan.ticket_id,
            run_id=run_id,
            risk_level=action_plan.risk_level,
            requested_by="FCI OpsPilot Agent",
            approved_by=None,
            action_plan_hash=action_plan.action_plan_hash,
            expires_at=expires_at,
            status="pending"
        )
        
        with _lock:
            _active_requests[run_id] = req
            _active_events[run_id] = threading.Event()
            
        logger.info(f"⏳ Gate 3: Initiated approval request for Run {run_id}. Hash: {action_plan.action_plan_hash}")
        
        # Gửi tin nhắn Telegram (nếu ở chế độ thật)
        self.bot.send_approval_message(action_plan)
        
        return req

    def wait_for_decision(self, run_id: str, timeout_seconds: Optional[int] = None) -> ApprovalRequest:
        """
        Dừng luồng hiện tại để chờ Operator bấm phê duyệt trên Telegram hoặc cho đến khi hết hạn.
        """
        if timeout_seconds is None:
            timeout_seconds = int(os.getenv("APPROVAL_EXPIRY_SECONDS", "300"))

        with _lock:
            event = _active_events.get(run_id)
            req = _active_requests.get(run_id)

        if not event or not req:
            logger.error(f"❌ Run ID {run_id} does not have an active approval request registered.")
            return ApprovalRequest(
                approval_id=f"approval-{run_id}",
                ticket_id="UNKNOWN",
                run_id=run_id,
                risk_level="low",
                requested_by="System",
                approved_by=None,
                action_plan_hash="",
                expires_at="",
                status="expired",
                notes="Approval request not found"
            )

        # Chờ sự kiện được set từ callback handler
        logger.info(f"⏸️ Gate 3: Thread waiting for decision on Run {run_id} (Timeout: {timeout_seconds}s)...")
        signaled = event.wait(timeout=timeout_seconds)

        with _lock:
            # Lấy thông tin request mới nhất sau khi event được set hoặc timeout
            final_req = _active_requests[run_id]
            
            # Nếu hết thời gian chờ mà chưa được duyệt/từ chối
            if not signaled and final_req.status == "pending":
                logger.warning(f"⏰ Gate 3: Approval timeout expired for Run {run_id}")
                final_req.status = "expired"
                final_req.notes = "Approval timeout expired."
            
            # Dọn dẹp bộ nhớ đệm
            _active_requests.pop(run_id, None)
            _active_events.pop(run_id, None)

        return final_req

    def verify_and_resolve(self, run_id: str, callback_status: str, username: str, plan_hash: str, user_role: str = "OPERATOR") -> bool:
        """
        Nhận kết quả từ callback webhook, đối chiếu chữ ký/hash, phân quyền và đánh thức luồng đang chờ.
        """
        with _lock:
            req = _active_requests.get(run_id)
            event = _active_events.get(run_id)

        if not req or not event:
            logger.error(f"❌ Gate 3 Callback: Active request not found for Run ID {run_id}")
            return False

        # 1. Kiểm tra hết hạn thời gian (so với thời gian hiện tại)
        try:
            expiry_dt = datetime.fromisoformat(req.expires_at.replace("Z", "+00:00"))
            if datetime.now(expiry_dt.tzinfo) > expiry_dt:
                logger.warning(f"⏰ Gate 3 Callback: Rejected callback for Run {run_id} due to expiry.")
                req.status = "expired"
                req.notes = "Callback arrived after expiry."
                event.set()
                return False
        except Exception as e:
            logger.error(f"Error parsing expiry datetime: {e}")

        # 2. Xác thực tính hợp lệ của Action Plan Hash
        if req.action_plan_hash != plan_hash:
            logger.error(f"🔒 Gate 3 Callback: Hash mismatch for Run {run_id}. Expected: {req.action_plan_hash}, Received: {plan_hash}")
            req.status = "rejected"
            req.notes = "Security Error: Action plan hash mismatch."
            event.set()
            return False

        # 3. Cập nhật trạng thái
        if callback_status not in ["approved", "dry_run", "rejected"]:
            logger.error(f"❌ Gate 3 Callback: Invalid status '{callback_status}'")
            return False

        req.status = callback_status
        req.approved_by = username
        req.notes = f"Processed by Telegram User @{username} (Role: {user_role})"
        
        logger.info(f"✅ Gate 3 Callback: Run {run_id} resolved as '{callback_status.upper()}' by @{username} ({user_role})")
        
        # Đánh thức luồng đang chờ ở wait_for_decision
        event.set()
        return True
