from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.config.database import get_db
from app.schemas import (
    LogQueryRequest, LogQueryResponse,
    ElasticsearchSendRequest, ElasticsearchSendResponse,
)
from app.services import LogService
from app.utils.dependencies import get_current_user
from app.models import User

router = APIRouter(prefix="/logs", tags=["Logs"])


@router.post("/query", response_model=LogQueryResponse)
async def query_logs(
    request: LogQueryRequest,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """Query F5 logs with filters and pagination."""
    service = LogService(db)
    return await service.query_logs(request)


@router.post("/export/excel")
async def export_logs_excel(
    request: LogQueryRequest,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """Export filtered logs to Excel (.xlsx). Returns file stream."""
    service = LogService(db)
    return await service.export_to_excel(request)


@router.post("/send/elasticsearch", response_model=ElasticsearchSendResponse)
async def send_to_elasticsearch(
    request: ElasticsearchSendRequest,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """Fetch logs and bulk-send them to Elasticsearch."""
    service = LogService(db)
    return await service.send_to_elasticsearch(request)
