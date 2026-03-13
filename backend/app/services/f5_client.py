"""
F5 Distributed Cloud API Client.
Handles all communication with the F5 API using the tenant's API token.
"""
import time
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
import httpx
from tenacity import retry, stop_after_attempt, wait_exponential
from app.config.settings import settings
from app.config.logging import logger
from app.schemas import NamespaceResponse, LoadBalancerResponse, LogEntry, LogType, TimeRange


def _resolve_time_range(
    time_range: TimeRange,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
) -> tuple[str, str]:
    """Convert TimeRange enum to ISO8601 start/end strings."""
    now = datetime.utcnow()
    if time_range == TimeRange.LAST_1H:
        start = now - timedelta(hours=1)
    elif time_range == TimeRange.LAST_6H:
        start = now - timedelta(hours=6)
    elif time_range == TimeRange.LAST_24H:
        start = now - timedelta(hours=24)
    elif time_range == TimeRange.LAST_7D:
        start = now - timedelta(days=7)
    elif time_range == TimeRange.CUSTOM:
        start = start_time or (now - timedelta(hours=1))
        end = end_time or now
        return start.isoformat() + "Z", end.isoformat() + "Z"
    else:
        start = now - timedelta(hours=1)
    return start.isoformat() + "Z", now.isoformat() + "Z"


class F5ApiClient:
    """
    Client for the F5 Distributed Cloud API.
    Each instance is scoped to a single tenant/token.

    F5 API reference: https://docs.cloud.f5.com/docs/api
    """

    def __init__(self, api_token: str, base_url: Optional[str] = None):
        self.api_token = api_token
        self.base_url = (base_url or settings.F5_API_BASE_URL).rstrip("/")
        self._client: Optional[httpx.AsyncClient] = None

    async def __aenter__(self):
        self._client = httpx.AsyncClient(
            base_url=self.base_url,
            headers={
                "Authorization": f"APIToken {self.api_token}",
                "Content-Type": "application/json",
            },
            timeout=settings.F5_API_TIMEOUT,
            verify=settings.F5_API_VERIFY_SSL,
        )
        return self

    async def __aexit__(self, *args):
        if self._client:
            await self._client.aclose()

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    async def _get(self, path: str, params: Optional[dict] = None) -> Dict[str, Any]:
        response = await self._client.get(path, params=params)
        if not response.is_success:
            logger.error("f5_api_error", method="GET", path=path, status=response.status_code, body=response.text[:500])
        response.raise_for_status()
        return response.json()

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    async def _post(self, path: str, payload: dict) -> Dict[str, Any]:
        response = await self._client.post(path, json=payload)
        if not response.is_success:
            logger.error("f5_api_error", method="POST", path=path, status=response.status_code, body=response.text[:500])
        response.raise_for_status()
        return response.json()

    # ── Namespaces ──────────────────────────────────────────────────────────

    async def get_namespaces(self) -> List[NamespaceResponse]:
        """
        GET /api/web/namespaces
        Returns list of namespaces for this tenant.
        """
        try:
            data = await self._get("/api/web/namespaces")
            namespaces = []
            for ns in data.get("items", []):
                namespaces.append(NamespaceResponse(
                    name=ns.get("name", ""),
                    display_name=(ns.get("system_metadata") or {}).get("display_name"),
                ))
            return namespaces
        except Exception as e:
            logger.error("f5_get_namespaces_error", error=str(e))
            raise

    # ── Load Balancers ───────────────────────────────────────────────────────

    async def get_load_balancers(self, namespace: str) -> List[LoadBalancerResponse]:
        """
        GET /api/config/namespaces/{namespace}/http_loadbalancers
        Returns HTTP load balancers for a given namespace.
        """
        try:
            data = await self._get(
                f"/api/config/namespaces/{namespace}/http_loadbalancers"
            )
            lbs = []
            for lb in data.get("items", []):
                lbs.append(LoadBalancerResponse(
                    name=lb.get("name", ""),
                    namespace=namespace,
                    type="http",
                ))
            return lbs
        except Exception as e:
            logger.error("f5_get_load_balancers_error", namespace=namespace, error=str(e))
            raise

    # ── Logs ─────────────────────────────────────────────────────────────────

    async def get_access_logs(
        self,
        namespace: str,
        load_balancer: Optional[str] = None,
        time_range: TimeRange = TimeRange.LAST_1H,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        max_results: int = 500,
    ) -> List[LogEntry]:
        """
        POST /api/data/namespaces/{namespace}/access_logs
        Uses scroll for pagination.
        """
        import time as time_module
        import json as json_module

        now_ts = int(datetime.utcnow().timestamp())
        if time_range == TimeRange.LAST_1H:
            start_ts = now_ts - 3600
        elif time_range == TimeRange.LAST_6H:
            start_ts = now_ts - 21600
        elif time_range == TimeRange.LAST_24H:
            start_ts = now_ts - 86400
        elif time_range == TimeRange.LAST_7D:
            start_ts = now_ts - 604800
        elif time_range == TimeRange.CUSTOM and start_time and end_time:
            start_ts = int(start_time.timestamp())
            now_ts = int(end_time.timestamp())
        else:
            start_ts = now_ts - 3600

        query = f'{{vh_name="ves-io-http-loadbalancer-{load_balancer}"}}' if load_balancer else ""

        payload: Dict[str, Any] = {
            "aggs": {},
            "end_time": str(now_ts),
            "limit": 0,
            "namespace": namespace,
            "query": query,
            "sort": "DESCENDING",
            "start_time": str(start_ts),
            "scroll": True,
        }

        all_logs: List[LogEntry] = []

        try:
            data = await self._post(f"/api/data/namespaces/{namespace}/access_logs", payload)

            if "logs" in data:
                all_logs.extend(self._parse_access_logs(data["logs"], namespace, load_balancer))

            # Scroll pagination
            while data.get("scroll_id", "") != "":
                scroll_payload = {
                    "namespace": namespace,
                    "scroll_id": data["scroll_id"],
                }
                data = await self._post(
                    f"/api/data/namespaces/{namespace}/access_logs/scroll",
                    scroll_payload,
                )
                if "logs" in data:
                    all_logs.extend(self._parse_access_logs(data["logs"], namespace, load_balancer))
                if len(all_logs) >= max_results:
                    break

            return all_logs[:max_results]

        except Exception as e:
            logger.error("f5_get_access_logs_error", namespace=namespace, error=str(e))
            raise

    async def get_audit_logs(
        self,
        namespace: str,
        time_range: TimeRange = TimeRange.LAST_1H,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        max_results: int = 500,
    ) -> List[LogEntry]:
        """
        POST /api/data/namespaces/{namespace}/audit_logs
        Iterates in 24h windows like the original script.
        """
        import json as json_module

        now_ts = int(datetime.utcnow().timestamp())
        if time_range == TimeRange.LAST_1H:
            total_seconds = 3600
        elif time_range == TimeRange.LAST_6H:
            total_seconds = 21600
        elif time_range == TimeRange.LAST_24H:
            total_seconds = 86400
        elif time_range == TimeRange.LAST_7D:
            total_seconds = 604800
        elif time_range == TimeRange.CUSTOM and start_time and end_time:
            total_seconds = int((end_time - start_time).total_seconds())
            now_ts = int(end_time.timestamp())
        else:
            total_seconds = 3600

        all_logs: List[LogEntry] = []
        remaining = total_seconds
        mid_time = now_ts

        while remaining > 0:
            end_ts = mid_time
            if remaining < 86400:
                start_ts = now_ts - total_seconds
            else:
                start_ts = end_ts - 86400

            payload: Dict[str, Any] = {
                "aggs": {},
                "end_time": str(end_ts),
                "limit": 0,
                "namespace": namespace,
                "sort": "DESCENDING",
                "start_time": str(start_ts),
                "scroll": True,
            }

            try:
                data = await self._post(f"/api/data/namespaces/{namespace}/audit_logs", payload)

                if "logs" in data:
                    all_logs.extend(self._parse_audit_logs(data["logs"], namespace))

                    while data.get("scroll_id", "") != "":
                        scroll_payload = {
                            "namespace": namespace,
                            "scroll_id": data["scroll_id"],
                        }
                        data = await self._post(
                            f"/api/data/namespaces/{namespace}/audit_logs/scroll",
                            scroll_payload,
                        )
                        if "logs" in data:
                            all_logs.extend(self._parse_audit_logs(data["logs"], namespace))
                        if len(all_logs) >= max_results:
                            return all_logs[:max_results]

            except Exception as e:
                logger.error("f5_get_audit_logs_error", namespace=namespace, error=str(e))

            remaining -= 86400
            mid_time = start_ts

        return all_logs[:max_results]

    async def get_security_events(
        self,
        namespace: str,
        load_balancer: Optional[str] = None,
        time_range: TimeRange = TimeRange.LAST_1H,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        max_results: int = 500,
    ) -> List[LogEntry]:
        """
        POST /api/data/namespaces/{namespace}/app_security/events
        Iterates in 24h windows with scroll pagination.
        """
        import json as json_module

        now_ts = int(datetime.utcnow().timestamp())
        if time_range == TimeRange.LAST_1H:
            total_seconds = 3600
        elif time_range == TimeRange.LAST_6H:
            total_seconds = 21600
        elif time_range == TimeRange.LAST_24H:
            total_seconds = 86400
        elif time_range == TimeRange.LAST_7D:
            total_seconds = 604800
        elif time_range == TimeRange.CUSTOM and start_time and end_time:
            total_seconds = int((end_time - start_time).total_seconds())
            now_ts = int(end_time.timestamp())
        else:
            total_seconds = 3600

        query = f'{{vh_name="ves-io-http-loadbalancer-{load_balancer}"}}' if load_balancer else ""

        all_logs: List[LogEntry] = []
        remaining = total_seconds
        mid_time = now_ts

        while remaining > 0:
            end_ts = mid_time
            if remaining < 86400:
                start_ts = now_ts - total_seconds
            else:
                start_ts = end_ts - 86400

            payload: Dict[str, Any] = {
                "aggs": {},
                "end_time": str(end_ts),
                "limit": 0,
                "namespace": namespace,
                "query": query,
                "sort": "DESCENDING",
                "start_time": str(start_ts),
                "scroll": True,
            }

            try:
                data = await self._post(
                    f"/api/data/namespaces/{namespace}/app_security/events", payload
                )

                if "events" in data:
                    all_logs.extend(self._parse_security_events(data["events"], namespace, load_balancer))

                    while data.get("scroll_id", "") != "":
                        scroll_payload = {
                            "namespace": namespace,
                            "scroll_id": data["scroll_id"],
                            "scroll": True,
                        }
                        data = await self._post(
                            f"/api/data/namespaces/{namespace}/app_security/events/scroll",
                            scroll_payload,
                        )
                        if "events" in data:
                            all_logs.extend(self._parse_security_events(data["events"], namespace, load_balancer))
                        if len(all_logs) >= max_results:
                            return all_logs[:max_results]

            except Exception as e:
                logger.error("f5_get_security_events_error", namespace=namespace, error=str(e))

            remaining -= 86400
            mid_time = start_ts

        return all_logs[:max_results]

    # ── Parsers ──────────────────────────────────────────────────────────────

    def _parse_access_logs(
        self, logs: list, namespace: str, load_balancer: Optional[str]
    ) -> List[LogEntry]:
        import json as json_module
        result = []
        for raw in logs:
            try:
                log = json_module.loads(raw) if isinstance(raw, str) else raw
                result.append(LogEntry(
                    # Core
                    timestamp=self._parse_ts(log.get("time") or log.get("@timestamp")),
                    time=log.get("time"),
                    # Request
                    method=log.get("method"),
                    url=log.get("req_path") or log.get("path"),
                    req_path=log.get("req_path"),
                    original_path=log.get("original_path"),
                    scheme=log.get("scheme"),
                    protocol=log.get("protocol"),
                    req_size=log.get("req_size"),
                    req_body=log.get("req_body"),
                    req_id=log.get("req_id"),
                    # Response
                    status_code=str(log.get("rsp_code")) if log.get("rsp_code") else None,
                    rsp_code=str(log.get("rsp_code")) if log.get("rsp_code") else None,
                    rsp_code_class=log.get("rsp_code_class"),
                    rsp_code_details=log.get("rsp_code_details"),
                    rsp_size=log.get("rsp_size"),
                    rsp_body=log.get("rsp_body"),
                    rsp_headers=log.get("rsp_headers"),
                    # Source
                    source_ip=log.get("src_ip"),
                    src_ip=log.get("src_ip"),
                    src_port=log.get("src_port"),
                    src_site=log.get("src_site"),
                    src_instance=log.get("src_instance"),
                    src=log.get("src"),
                    x_forwarded_for=log.get("x_forwarded_for"),
                    # Destination
                    destination=log.get("domain") or log.get("original_authority"),
                    dst_ip=log.get("dst_ip"),
                    dst_port=log.get("dst_port"),
                    dst_site=log.get("dst_site"),
                    dst_instance=log.get("dst_instance"),
                    dst=log.get("dst"),
                    # Domain
                    domain=log.get("domain"),
                    authority=log.get("authority"),
                    original_authority=log.get("original_authority"),
                    sni=log.get("sni"),
                    # TLS
                    tls_version=log.get("tls_version"),
                    tls_cipher_suite=log.get("tls_cipher_suite"),
                    tls_fingerprint=log.get("tls_fingerprint"),
                    ja4_tls_fingerprint=log.get("ja4_tls_fingerprint"),
                    mtls=log.get("mtls"),
                    # User / Client
                    user_agent=log.get("user_agent"),
                    user=log.get("user"),
                    browser_type=log.get("browser_type"),
                    device_type=log.get("device_type"),
                    # Geo
                    country=log.get("country"),
                    city=log.get("city"),
                    region=log.get("region"),
                    latitude=log.get("latitude"),
                    longitude=log.get("longitude"),
                    # ASN
                    as_number=log.get("as_number"),
                    as_org=log.get("as_org"),
                    asn=log.get("asn"),
                    network=log.get("network"),
                    # Security
                    action=log.get("action"),
                    message=log.get("message"),
                    sec_event_type=log.get("sec_event_type"),
                    sec_event_name=log.get("sec_event_name"),
                    policy_hits=log.get("policy_hits"),
                    # App / LB
                    namespace=log.get("namespace") or namespace,
                    load_balancer=load_balancer,
                    vh_name=log.get("vh_name"),
                    vh_type=log.get("vh_type"),
                    app=log.get("app"),
                    app_type=log.get("app_type"),
                    api_endpoint=log.get("api_endpoint"),
                    # Infrastructure
                    site=log.get("site"),
                    cluster_name=log.get("cluster_name"),
                    hostname=log.get("hostname"),
                    node_id=log.get("node_id"),
                    proxy_type=log.get("proxy_type"),
                    lb_port=log.get("lb_port"),
                    tenant=log.get("tenant"),
                    stream=log.get("stream"),
                    connection_state=log.get("connection_state"),
                    # Timing
                    rtt_upstream_seconds=log.get("rtt_upstream_seconds"),
                    rtt_downstream_seconds=log.get("rtt_downstream_seconds"),
                    duration_with_data_tx_delay=log.get("duration_with_data_tx_delay"),
                    duration_with_no_data_tx_delay=log.get("duration_with_no_data_tx_delay"),
                    time_to_first_upstream_tx_byte=log.get("time_to_first_upstream_tx_byte"),
                    time_to_last_upstream_tx_byte=log.get("time_to_last_upstream_tx_byte"),
                    time_to_first_upstream_rx_byte=log.get("time_to_first_upstream_rx_byte"),
                    time_to_last_upstream_rx_byte=log.get("time_to_last_upstream_rx_byte"),
                    time_to_first_downstream_tx_byte=log.get("time_to_first_downstream_tx_byte"),
                    time_to_last_downstream_tx_byte=log.get("time_to_last_downstream_tx_byte"),
                    time_to_last_rx_byte=log.get("time_to_last_rx_byte"),
                    connected_time=log.get("connected_time"),
                    terminated_time=log.get("terminated_time"),
                    # Misc
                    message_key=log.get("message_key"),
                    messageid=log.get("messageid"),
                    timeseries_enabled=log.get("timeseries_enabled"),
                    raw=log,
                ))
            except Exception as e:
                logger.warning("f5_parse_log_error", error=str(e))
                continue
        return result

    def _parse_audit_logs(self, logs: list, namespace: str) -> List[LogEntry]:
        import json as json_module
        result = []
        for raw in logs:
            try:
                log = json_module.loads(raw) if isinstance(raw, str) else raw
                # Find user_message field dynamically
                user_message = next((log[k] for k in log if k.endswith('user_message')), '')
                result.append(LogEntry(
                    timestamp=self._parse_ts(log.get("time")),
                    time=log.get("time"),
                    user=log.get("user"),
                    namespace=log.get("namespace") or namespace,
                    method=log.get("method"),
                    url=log.get("req_path", "").split("?")[0] if log.get("req_path") else None,
                    req_path=log.get("req_path", "").split("?")[0] if log.get("req_path") else None,
                    message=user_message or log.get("message"),
                    src_ip=log.get("src_ip"),
                    source_ip=log.get("src_ip"),
                    raw=log,
                ))
            except Exception as e:
                logger.warning("f5_parse_audit_log_error", error=str(e))
                continue
        return result

    def _parse_security_events(
        self, events: list, namespace: str, load_balancer: Optional[str]
    ) -> List[LogEntry]:
        import json as json_module
        result = []
        for raw in events:
            try:
                log = json_module.loads(raw) if isinstance(raw, str) else raw
                result.append(LogEntry(
                    timestamp=self._parse_ts(log.get("time")),
                    time=log.get("time"),
                    req_id=log.get("req_id"),
                    sec_event_name=log.get("sec_event_name"),
                    sec_event_type=log.get("sec_event_type"),
                    source_ip=log.get("src_ip"),
                    src_ip=log.get("src_ip"),
                    x_forwarded_for=log.get("x_forwarded_for"),
                    country=log.get("country"),
                    city=log.get("city"),
                    browser_type=log.get("browser_type"),
                    device_type=log.get("device_type"),
                    domain=log.get("domain"),
                    original_authority=log.get("original_authority"),
                    method=log.get("method"),
                    url=log.get("req_path"),
                    req_path=log.get("req_path"),
                    status_code=str(log.get("rsp_code")) if log.get("rsp_code") else None,
                    rsp_code=str(log.get("rsp_code")) if log.get("rsp_code") else None,
                    rsp_code_class=log.get("rsp_code_class"),
                    rsp_code_details=log.get("rsp_code_details"),
                    action=log.get("action"),
                    message=log.get("message"),
                    severity=log.get("severity"),
                    user_agent=log.get("user_agent"),
                    user=log.get("user"),
                    tls_version=log.get("tls_version"),
                    tls_fingerprint=log.get("tls_fingerprint"),
                    ja4_tls_fingerprint=log.get("ja4_tls_fingerprint"),
                    namespace=log.get("namespace") or namespace,
                    load_balancer=load_balancer,
                    vh_name=log.get("vh_name"),
                    app_type=log.get("app_type"),
                    site=log.get("site"),
                    src_site=log.get("src_site"),
                    as_number=log.get("as_number"),
                    as_org=log.get("as_org"),
                    asn=log.get("asn"),
                    network=log.get("network"),
                    latitude=log.get("latitude"),
                    longitude=log.get("longitude"),
                    region=log.get("region"),
                    policy_hits=log.get("policy_hits"),
                    raw=log,
                ))
            except Exception as e:
                logger.warning("f5_parse_security_event_error", error=str(e))
                continue
        return result

    @staticmethod
    def _parse_ts(ts_str: Optional[str]) -> Optional[datetime]:
        if not ts_str:
            return None
        try:
            return datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
        except Exception:
            return None