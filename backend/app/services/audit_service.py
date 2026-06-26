"""审计日志服务"""
import json
from datetime import datetime, date
from sqlalchemy.orm import Session

from app.models.admin_audit_log import AdminAuditLog


def _json_safe(obj):
    """递归将 dict/list 中的 datetime/date 转为 ISO 字符串，确保可序列化到 MySQL JSON"""
    if isinstance(obj, (datetime, date)):
        return obj.isoformat()
    if isinstance(obj, dict):
        return {k: _json_safe(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_json_safe(v) for v in obj]
    return obj


def log_action(
    db: Session,
    user_id: int,
    username: str,
    action: str,          # CREATE / UPDATE / DELETE
    target_type: str,      # fund / wealth_product / article
    target_id: int,
    target_name: str = "",
    old_values: dict | None = None,
    new_values: dict | None = None,
    ip_address: str = "",
):
    """记录一条管理员操作"""
    log = AdminAuditLog(
        user_id=user_id,
        username=username,
        action=action.upper(),
        target_type=target_type,
        target_id=target_id,
        target_name=target_name,
        old_values=_json_safe(old_values) if old_values else None,
        new_values=_json_safe(new_values) if new_values else None,
        ip_address=ip_address,
    )
    db.add(log)
    db.commit()


def get_logs(
    db: Session,
    page: int = 1,
    page_size: int = 20,
    action: str | None = None,
    target_type: str | None = None,
    user_id: int | None = None,
) -> dict:
    """分页查询审计日志"""
    q = db.query(AdminAuditLog)
    if action:
        q = q.filter(AdminAuditLog.action == action.upper())
    if target_type:
        q = q.filter(AdminAuditLog.target_type == target_type)
    if user_id:
        q = q.filter(AdminAuditLog.user_id == user_id)

    total = q.count()
    items = q.order_by(AdminAuditLog.created_at.desc()) \
            .offset((page - 1) * page_size).limit(page_size).all()

    return {
        "items": [
            {
                "id": r.id,
                "user_id": r.user_id,
                "username": r.username,
                "action": r.action,
                "target_type": r.target_type,
                "target_id": r.target_id,
                "target_name": r.target_name,
                "old_values": r.old_values,
                "new_values": r.new_values,
                "ip_address": r.ip_address,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in items
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
    }
