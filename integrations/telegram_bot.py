import os
import json
import logging
import asyncio
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Dict
from telegram import Bot, InlineKeyboardButton, InlineKeyboardMarkup
from core.schemas import ActionPlan, ApprovalStatus

logger = logging.getLogger("fci-opspilot.telegram")

# ─── Telegram Audit Logger ──────────────────────────────────────────────────

class TelegramAuditLogger:
    def __init__(self, log_dir: str = "logs"):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.audit_file = self.log_dir / "telegram_audit.jsonl"

    def log_event(
        self,
        event_type: str,
        username: str,
        user_id: str,
        chat_id: str,
        run_id: str,
        action: str,
        role: str,
        plan_hash: str,
        outcome: str,
        details: str = ""
    ):
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event_type": event_type,
            "username": username,
            "user_id": str(user_id),
            "chat_id": str(chat_id),
            "run_id": run_id,
            "action": action,
            "role": role,
            "plan_hash": plan_hash,
            "outcome": outcome,
            "details": details
        }
        
        # Log to file (JSON Lines)
        try:
            with open(self.audit_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        except Exception as e:
            logger.error(f"Failed to write audit log entry: {e}")
            
        # Log to console
        logger.info(f"🛡️ AUDIT [{event_type}] user=@{username} ({role}) run={run_id} outcome={outcome} details={details}")


def _get_or_create_event_loop() -> asyncio.AbstractEventLoop:
    try:
        return asyncio.get_event_loop_policy().get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        return loop


# ─── Telegram Bot Adapter ───────────────────────────────────────────────────

class TelegramBot:
    def __init__(self):
        self.token = os.getenv("TELEGRAM_BOT_TOKEN", "mock")
        self.expected_chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
        
        # RBAC allowlists
        self.admin_allowlist = [
            u.strip() for u in os.getenv("TELEGRAM_ADMIN_ALLOWLIST", "").split(",") if u.strip()
        ]
        self.operator_allowlist = [
            u.strip() for u in os.getenv("TELEGRAM_OPERATOR_ALLOWLIST", "").split(",") if u.strip()
        ]
        # Legacy allowlist support
        self.legacy_allowlist = [
            u.strip() for u in os.getenv("TELEGRAM_APPROVER_ALLOWLIST", "").split(",") if u.strip()
        ]

        self.audit_logger = TelegramAuditLogger()
        self.is_mock = self.token == "mock" or not self.token

        if self.is_mock:
            logger.info("🤖 Telegram Bot: Running in MOCK mode (Offline).")
        else:
            logger.info(
                f"🟢 Telegram Bot: Running in REAL mode. Admins: {self.admin_allowlist}, "
                f"Operators: {self.operator_allowlist or self.legacy_allowlist}"
            )
            self.bot = Bot(token=self.token)

    def get_user_role(self, username: str) -> str:
        """Phân loại vai trò của Telegram user (ADMIN, OPERATOR, VIEWER)"""
        if not username:
            return "VIEWER"
        if self.admin_allowlist and username in self.admin_allowlist:
            return "ADMIN"
        if self.operator_allowlist and username in self.operator_allowlist:
            return "OPERATOR"
        if self.legacy_allowlist and username in self.legacy_allowlist:
            return "OPERATOR"
        # Nếu cả 3 allowlist đều rỗng -> mặc định coi là OPERATOR để dev dễ dàng
        if not self.admin_allowlist and not self.operator_allowlist and not self.legacy_allowlist:
            return "OPERATOR"
        return "VIEWER"

    async def _send_message_async(self, text: str, reply_markup: Optional[InlineKeyboardMarkup] = None) -> Optional[int]:
        if self.is_mock:
            logger.info(f"[MOCK TG SEND] Text: {text[:200]}...")
            return 99999  # Mock message ID
        try:
            async with self.bot:
                msg = await self.bot.send_message(
                    chat_id=self.expected_chat_id,
                    text=text,
                    parse_mode="HTML",
                    reply_markup=reply_markup
                )
                logger.info(f"📱 Telegram message sent. ID: {msg.message_id}")
                return msg.message_id
        except Exception as e:
            logger.error(f"❌ Failed to send Telegram message: {e}")
            return None

    def send_approval_message(self, action_plan: ActionPlan) -> Optional[int]:
        """Gửi Action Plan sang nhóm Telegram để chờ phê duyệt."""
        risk_emoji = {
            "low": "🟢 LOW",
            "medium": "⚠️ MEDIUM",
            "high": "🔥 HIGH",
            "critical": "🚨 CRITICAL"
        }.get(action_plan.risk_level, action_plan.risk_level.upper())

        text = (
            f"<b>🚀 FCI OpsPilot - YÊU CẦU PHÊ DUYỆT</b>\n"
            f"──────────────────────\n"
            f"<b>🎫 Ticket ID:</b> {action_plan.ticket_id}\n"
            f"<b>🆔 Run ID:</b> <code>{action_plan.run_id}</code>\n"
            f"<b>⚡ Rủi ro:</b> {risk_emoji}\n"
            f"<b>⚙️ Chế độ:</b> <code>{action_plan.execution_mode.upper()}</code>\n"
            f"──────────────────────\n"
            f"<b>📋 Kế hoạch hành động ({len(action_plan.steps)} bước):</b>\n\n"
        )

        for step in action_plan.steps:
            text += (
                f"<b>Step {step.id}:</b> [{step.type}]\n"
                f"🎯 Target: <code>{step.target}</code>\n"
                f"💻 Command: <code>{step.command}</code>\n"
                f"🔍 Kỳ vọng: <i>{step.expected_evidence}</i>\n\n"
            )

        text += (
            f"──────────────────────\n"
            f"<b>🔑 Hash:</b> <code>{action_plan.action_plan_hash}</code>\n"
            f"<i>Vui lòng duyệt hành động dưới đây:</i>"
        )

        keyboard = [
            [
                InlineKeyboardButton("✅ Approve", callback_data=f"approve:{action_plan.run_id}:{action_plan.action_plan_hash}"),
                InlineKeyboardButton("🧪 Dry-run", callback_data=f"dry_run:{action_plan.run_id}:{action_plan.action_plan_hash}"),
            ],
            [
                InlineKeyboardButton("❌ Reject", callback_data=f"reject:{action_plan.run_id}:{action_plan.action_plan_hash}")
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        loop = _get_or_create_event_loop()
        
        if loop.is_running():
            future = asyncio.run_coroutine_threadsafe(
                self._send_message_async(text, reply_markup), loop
            )
            return future.result()
        else:
            return loop.run_until_complete(self._send_message_async(text, reply_markup))

    async def _answer_callback_async(self, callback_query_id: str, text: str):
        if self.is_mock:
            return
        try:
            async with self.bot:
                await self.bot.answer_callback_query(callback_query_id=callback_query_id, text=text)
        except Exception as e:
            logger.error(f"❌ Failed to answer callback query: {e}")

    async def _edit_message_async(self, message_id: int, new_text: str):
        if self.is_mock:
            return
        try:
            async with self.bot:
                await self.bot.edit_message_text(
                    chat_id=self.expected_chat_id,
                    message_id=message_id,
                    text=new_text,
                    parse_mode="HTML"
                )
        except Exception as e:
            logger.error(f"❌ Failed to edit message: {e}")

    def handle_callback(self, update_data: dict) -> dict:
        """
        Xử lý Telegram Webhook callback update với kiểm tra RBAC, Chat ID và ghi Audit Log.
        """
        callback_query = update_data.get("callback_query", {})
        if not callback_query:
            self.audit_logger.log_event(
                event_type="INVALID_PAYLOAD", username="unknown", user_id="0",
                chat_id="0", run_id="", action="none", role="NONE", plan_hash="",
                outcome="REJECTED", details="Payload lacks callback_query object"
            )
            return {"status": "invalid", "run_id": "", "hash": "", "username": "", "role": "NONE", "error": "No callback_query"}

        query_id = callback_query.get("id", "")
        user = callback_query.get("from", {})
        username = user.get("username", "")
        user_id = str(user.get("id", "0"))
        data = callback_query.get("data", "")
        message = callback_query.get("message", {})
        message_id = message.get("message_id")
        chat = message.get("chat", {})
        chat_id = str(chat.get("id", ""))
        original_text = message.get("text", "")

        # 1. Ràng buộc Chat ID
        if self.expected_chat_id and chat_id and chat_id != self.expected_chat_id:
            err_msg = f"Callback from unauthorized Chat ID {chat_id} (Expected: {self.expected_chat_id})"
            self.audit_logger.log_event(
                event_type="UNAUTHORIZED_CHAT_ID", username=username, user_id=user_id,
                chat_id=chat_id, run_id="", action="unknown", role="UNKNOWN", plan_hash="",
                outcome="REJECTED", details=err_msg
            )
            try:
                loop = _get_or_create_event_loop()
                loop.run_until_complete(self._answer_callback_async(query_id, "❌ Chat ID không được phép!"))
            except Exception:
                pass
            return {"status": "invalid", "run_id": "", "hash": "", "username": username, "role": "NONE", "error": err_msg}

        # 2. Phân quyền RBAC
        role = self.get_user_role(username)
        if role == "VIEWER":
            err_msg = f"User @{username} has role VIEWER and is not authorized to perform actions."
            self.audit_logger.log_event(
                event_type="UNAUTHORIZED_ROLE", username=username, user_id=user_id,
                chat_id=chat_id, run_id="", action="click_button", role=role, plan_hash="",
                outcome="REJECTED", details=err_msg
            )
            try:
                loop = _get_or_create_event_loop()
                loop.run_until_complete(self._answer_callback_async(query_id, "❌ Bạn không có quyền duyệt (Role: VIEWER)!"))
            except Exception:
                pass
            return {"status": "invalid", "run_id": "", "hash": "", "username": username, "role": role, "error": err_msg}

        # 3. Parse callback_data: "action:run_id:hash"
        parts = data.split(":", 2)
        if len(parts) != 3:
            err_msg = f"Malformed callback_data: {data}"
            self.audit_logger.log_event(
                event_type="MALFORMED_CALLBACK", username=username, user_id=user_id,
                chat_id=chat_id, run_id="", action="parse", role=role, plan_hash="",
                outcome="REJECTED", details=err_msg
            )
            return {"status": "invalid", "run_id": "", "hash": "", "username": username, "role": role, "error": err_msg}

        action, run_id, plan_hash = parts
        
        status_map = {
            "approve": "approved",
            "dry_run": "dry_run",
            "reject": "rejected"
        }
        status = status_map.get(action, "invalid")

        # Ghi Audit Log thành công
        self.audit_logger.log_event(
            event_type="CALLBACK_PROCESSED", username=username, user_id=user_id,
            chat_id=chat_id, run_id=run_id, action=action, role=role, plan_hash=plan_hash,
            outcome="SUCCESS", details=f"Action '{action}' selected by @{username} ({role})"
        )

        # Cập nhật giao diện tin nhắn Telegram (Xóa các nút bấm)
        status_decor = {
            "approved": "✅ ĐÃ PHÊ DUYỆT (APPROVED)",
            "dry_run": "🧪 CHẠY THỬ (DRY-RUN)",
            "rejected": "❌ ĐÃ TỪ CHỐI (REJECTED)"
        }.get(status, "⚠️ KHÔNG XÁC ĐỊNH")

        lines = original_text.split("\n")
        body = []
        for line in lines:
            if "ĐÃ PHÊ DUYỆT" in line or "CHẠY THỬ" in line or "ĐÃ TỪ CHỐI" in line or "Người duyệt:" in line:
                continue
            body.append(line)
        
        clean_text = "\n".join(body).strip()
        
        updated_text = (
            f"{clean_text}\n\n"
            f"──────────────────────\n"
            f"<b>{status_decor}</b>\n"
            f"👤 Người duyệt: @{username} (Role: <code>{role}</code>)"
        )

        try:
            loop = _get_or_create_event_loop()
            loop.run_until_complete(self._answer_callback_async(query_id, f"Đã ghi nhận [{role}]: {status.upper()}"))
            loop.run_until_complete(self._edit_message_async(message_id, updated_text))
        except Exception as e:
            logger.error(f"Failed to update Telegram message UI: {e}")

        return {
            "status": status,
            "run_id": run_id,
            "hash": plan_hash,
            "username": username,
            "role": role,
            "error": None
        }

    def send_notify(self, run_id: str, ticket_id: str, message: str, status: str):
        """Gửi thông báo trạng thái kết thúc run."""
        status_emoji = {
            "done": "✅ DONE",
            "blocked": "❌ BLOCKED",
            "need_review": "⚠️ NEED REVIEW",
            "rejected": "🚫 REJECTED"
        }.get(status.lower(), status.upper())

        text = (
            f"<b>🔔 FCI OpsPilot - THÔNG BÁO TRẠNG THÁI RUN</b>\n"
            f"──────────────────────\n"
            f"<b>🎫 Ticket ID:</b> {ticket_id}\n"
            f"<b>🆔 Run ID:</b> <code>{run_id}</code>\n"
            f"<b>📊 Trạng thái kết thúc:</b> {status_emoji}\n"
            f"──────────────────────\n"
            f"📝 <b>Chi tiết:</b> {message}"
        )

        self.audit_logger.log_event(
            event_type="NOTIFICATION_SENT", username="system", user_id="0",
            chat_id=self.expected_chat_id, run_id=run_id, action="notify", role="SYSTEM",
            plan_hash="", outcome="SENT", details=f"Status: {status}, Ticket: {ticket_id}"
        )

        try:
            loop = _get_or_create_event_loop()
            loop.run_until_complete(self._send_message_async(text))
        except Exception as e:
            logger.error(f"Failed to send result notify: {e}")
