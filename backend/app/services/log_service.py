"""
Log Service - orchestrates F5 log retrieval, Excel export, Elasticsearch ingestion.
"""
import io
import time
import uuid
from datetime import datetime
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException
from fastapi.responses import StreamingResponse

from app.schemas import (
    LogQueryRequest, LogQueryResponse, LogEntry, LogType,
    ElasticsearchSendRequest, ElasticsearchSendResponse,
)
from app.services.f5_client import F5ApiClient
from app.services.tenant_service import TenantService
from app.config.logging import logger


class LogService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.tenant_service = TenantService(db)

    async def _get_client(self, tenant_id: uuid.UUID) -> tuple[str, str]:
        return await self.tenant_service.get_tenant_token(tenant_id)

    async def query_logs(self, request: LogQueryRequest) -> LogQueryResponse:
        start = time.time()
        token, base_url = await self._get_client(request.tenant_id)

        logs: List[LogEntry] = []
        async with F5ApiClient(token, base_url) as client:
            if request.log_type == LogType.ACCESS:
                logs = await client.get_access_logs(
                    namespace=request.namespace,
                    load_balancer=request.load_balancer,
                    time_range=request.time_range,
                    start_time=request.start_time,
                    end_time=request.end_time,
                )
            elif request.log_type == LogType.AUDIT:
                logs = await client.get_audit_logs(
                    namespace=request.namespace,
                    time_range=request.time_range,
                    start_time=request.start_time,
                    end_time=request.end_time,
                )
            elif request.log_type == LogType.SECURITY:
                logs = await client.get_security_events(
                    namespace=request.namespace,
                    load_balancer=request.load_balancer,
                    time_range=request.time_range,
                    start_time=request.start_time,
                    end_time=request.end_time,
                )

        total = len(logs)
        start_idx = (request.page - 1) * request.page_size
        paginated = logs[start_idx: start_idx + request.page_size]

        elapsed_ms = int((time.time() - start) * 1000)
        logger.info(
            "log_query_complete",
            tenant_id=str(request.tenant_id),
            log_type=request.log_type,
            total=total,
            elapsed_ms=elapsed_ms,
        )

        return LogQueryResponse(
            items=paginated,
            total=total,
            page=request.page,
            page_size=request.page_size,
            tenant_id=request.tenant_id,
            log_type=request.log_type,
            query_time_ms=elapsed_ms,
        )

    async def export_to_excel(self, request: LogQueryRequest) -> StreamingResponse:
        """Generate and stream an Excel file with log data."""
        import pandas as pd
        from openpyxl.styles import Font, PatternFill, Alignment
        from openpyxl.utils import get_column_letter

        token, base_url = await self._get_client(request.tenant_id)

        logs: List[LogEntry] = []
        async with F5ApiClient(token, base_url) as client:
            if request.log_type == LogType.ACCESS:
                logs = await client.get_access_logs(
                    namespace=request.namespace,
                    load_balancer=request.load_balancer,
                    time_range=request.time_range,
                    start_time=request.start_time,
                    end_time=request.end_time,
                    max_results=5000,
                )
            elif request.log_type == LogType.AUDIT:
                logs = await client.get_audit_logs(
                    namespace=request.namespace,
                    time_range=request.time_range,
                    start_time=request.start_time,
                    end_time=request.end_time,
                    max_results=5000,
                )
            elif request.log_type == LogType.SECURITY:
                logs = await client.get_security_events(
                    namespace=request.namespace,
                    load_balancer=request.load_balancer,
                    time_range=request.time_range,
                    start_time=request.start_time,
                    end_time=request.end_time,
                    max_results=5000,
                )

        if not logs:
            raise HTTPException(status_code=404, detail="No logs found for the given filters")

        rows = []
        for log in logs:
            rows.append({
                "Time": log.time or (log.timestamp.isoformat() if log.timestamp else ""),
                "Request ID": log.req_id or "",
                "Action": log.action or "",
                "Method": log.method or "",
                "Request Path": log.req_path or log.url or "",
                "Original Path": log.original_path or "",
                "Response Code": log.rsp_code or str(log.status_code) if log.status_code else "",
                "Response Code Class": log.rsp_code_class or "",
                "Response Code Details": log.rsp_code_details or "",
                "Response Size": log.rsp_size or "",
                "Request Size": log.req_size or "",
                "Source IP": log.src_ip or log.source_ip or "",
                "Source Port": log.src_port or "",
                "Source Site": log.src_site or "",
                "X-Forwarded-For": log.x_forwarded_for or "",
                "Domain": log.domain or "",
                "Authority": log.authority or "",
                "Original Authority": log.original_authority or "",
                "SNI": log.sni or "",
                "Country": log.country or "",
                "City": log.city or "",
                "Region": log.region or "",
                "Latitude": log.latitude or "",
                "Longitude": log.longitude or "",
                "AS Number": log.as_number or "",
                "AS Org": log.as_org or "",
                "ASN": log.asn or "",
                "Network": log.network or "",
                "User Agent": log.user_agent or "",
                "User": log.user or "",
                "Browser Type": log.browser_type or "",
                "Device Type": log.device_type or "",
                "TLS Version": log.tls_version or "",
                "TLS Cipher Suite": log.tls_cipher_suite or "",
                "TLS Fingerprint": log.tls_fingerprint or "",
                "JA4 TLS Fingerprint": log.ja4_tls_fingerprint or "",
                "mTLS": log.mtls if log.mtls is not None else "",
                "Scheme": log.scheme or "",
                "Protocol": log.protocol or "",
                "VH Name": log.vh_name or "",
                "VH Type": log.vh_type or "",
                "App": log.app or "",
                "App Type": log.app_type or "",
                "API Endpoint": log.api_endpoint or "",
                "Namespace": log.namespace or "",
                "Load Balancer": log.load_balancer or "",
                "Tenant": log.tenant or "",
                "Site": log.site or "",
                "Src Site": log.src_site or "",
                "Dst Site": log.dst_site or "",
                "Dst IP": log.dst_ip or "",
                "Dst Port": log.dst_port or "",
                "Cluster Name": log.cluster_name or "",
                "Hostname": log.hostname or "",
                "LB Port": log.lb_port or "",
                "Proxy Type": log.proxy_type or "",
                "Connection State": log.connection_state or "",
                "Security Event Type": log.sec_event_type or "",
                "Security Event Name": log.sec_event_name or "",
                "Message": log.message or "",
                "RTT Upstream (s)": log.rtt_upstream_seconds or "",
                "RTT Downstream (s)": log.rtt_downstream_seconds or "",
                "Time to Last RX Byte": log.time_to_last_rx_byte or "",
                "Time to First Upstream TX": log.time_to_first_upstream_tx_byte or "",
                "Time to Last Upstream TX": log.time_to_last_upstream_tx_byte or "",
                "Time to First Upstream RX": log.time_to_first_upstream_rx_byte or "",
                "Time to Last Upstream RX": log.time_to_last_upstream_rx_byte or "",
                "Time to First Downstream TX": log.time_to_first_downstream_tx_byte or "",
                "Time to Last Downstream TX": log.time_to_last_downstream_tx_byte or "",
                "Connected Time": log.connected_time or "",
                "Terminated Time": log.terminated_time or "",
            })

        df = pd.DataFrame(rows)
        output = io.BytesIO()

        with pd.ExcelWriter(output, engine="openpyxl") as writer:
            df.to_excel(writer, index=False, sheet_name="Logs")
            ws = writer.sheets["Logs"]

            # Header styling
            header_fill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
            header_font = Font(color="FFFFFF", bold=True)
            for cell in ws[1]:
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal="center")

            # Auto-width columns
            for col_idx, col in enumerate(df.columns, 1):
                max_len = max(df[col].astype(str).map(len).max(), len(col)) + 4
                ws.column_dimensions[get_column_letter(col_idx)].width = min(max_len, 60)

            # Freeze top row
            ws.freeze_panes = "A2"

        output.seek(0)
        filename = f"f5_logs_{request.log_type.value}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.xlsx"

        return StreamingResponse(
            output,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )

    async def send_to_elasticsearch(
        self, request: ElasticsearchSendRequest
    ) -> ElasticsearchSendResponse:
        """Fetch logs and bulk-index them into Elasticsearch."""
        from elasticsearch import AsyncElasticsearch
        from app.config.settings import settings

        token, base_url = await self._get_client(request.tenant_id)

        log_request = LogQueryRequest(
            tenant_id=request.tenant_id,
            namespace=request.namespace,
            load_balancer=request.load_balancer,
            log_type=request.log_type,
            time_range=request.time_range,
            start_time=request.start_time,
            end_time=request.end_time,
            page=1,
            page_size=10000,
        )
        response = await self.query_logs(log_request)
        logs = response.items

        if not logs:
            return ElasticsearchSendResponse(
                success=True,
                indexed_count=0,
                index_name="",
                errors=["No logs to send"],
            )

        index_name = (
            request.index_name
            or f"{settings.ELASTICSEARCH_INDEX_PREFIX}-{request.log_type.value}-{datetime.utcnow().strftime('%Y.%m.%d')}"
        )

        es = AsyncElasticsearch(
            [settings.ELASTICSEARCH_URL],
            basic_auth=(settings.ELASTICSEARCH_USERNAME, settings.ELASTICSEARCH_PASSWORD),
            verify_certs=settings.ELASTICSEARCH_VERIFY_CERTS,
        )

        errors = []
        success_count = 0

        try:
            # Build bulk body
            bulk_body = []
            for log in logs:
                doc = {
                    "@timestamp": log.timestamp.isoformat() if log.timestamp else datetime.utcnow().isoformat(),
                    "source_ip": log.source_ip,
                    "destination": log.destination,
                    "method": log.method,
                    "url": log.url,
                    "status_code": log.status_code,
                    "bytes_sent": log.bytes_sent,
                    "user_agent": log.user_agent,
                    "namespace": log.namespace,
                    "load_balancer": log.load_balancer,
                    "severity": log.severity,
                    "message": log.message,
                    "tenant_id": str(request.tenant_id),
                    "log_type": request.log_type.value,
                }
                # Remove None values
                doc = {k: v for k, v in doc.items() if v is not None}
                bulk_body.append({"index": {"_index": index_name}})
                bulk_body.append(doc)

            result = await es.bulk(operations=bulk_body, refresh=False)

            for item in result.get("items", []):
                if item.get("index", {}).get("error"):
                    errors.append(str(item["index"]["error"]))
                else:
                    success_count += 1

        except Exception as e:
            logger.error("elasticsearch_send_error", error=str(e))
            raise HTTPException(status_code=500, detail=f"Elasticsearch error: {str(e)}")
        finally:
            await es.close()

        return ElasticsearchSendResponse(
            success=len(errors) == 0,
            indexed_count=success_count,
            index_name=index_name,
            errors=errors[:10],  # limit error list
        )