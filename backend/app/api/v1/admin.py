"""管理员 API — 审计日志查看"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.common import ApiResponse
from app.middleware.auth_middleware import get_current_user, require_role
from app.services.audit_service import get_logs

router = APIRouter(prefix="/admin", tags=["管理后台"])

@router.get("/audit-logs", response_model=ApiResponse)
def list_audit_logs(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    action: str | None = None,
    target_type: str | None = None,
    user_id: int | None = None,
    db: Session = Depends(get_db),
    current_user=Depends(require_role("admin")),
):
    """查看操作审计日志（管理员）"""
    result = get_logs(db, page=page, page_size=page_size,
                      action=action, target_type=target_type, user_id=user_id)
    return ApiResponse.ok(data=result)
