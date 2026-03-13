import uuid
from datetime import datetime
from typing import Optional, List, Any, Dict
from pydantic import BaseModel, EmailStr, field_validator, ConfigDict
from enum import Enum


# ─── Auth ─────────────────────────────────────────────────────────────────────

class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class TokenData(BaseModel):
    sub: Optional[str] = None
    is_superuser: bool = False


# ─── Users ────────────────────────────────────────────────────────────────────

class UserBase(BaseModel):
    username: str
    email: EmailStr
    full_name: Optional[str] = None
    is_active: bool = True
    is_superuser: bool = False


class UserCreate(UserBase):
    password: str

    @field_validator("password")
    @classmethod
    def password_strength(cls, v):
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        return v


class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None
    is_active: Optional[bool] = None
    password: Optional[str] = None


class UserResponse(UserBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime


# ─── Tenants ──────────────────────────────────────────────────────────────────

class TenantStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    ERROR = "error"

    def __str__(self):
        return self.value


class TenantBase(BaseModel):
    name: str
    description: Optional[str] = None
    f5_base_url: Optional[str] = None
    status: TenantStatus = TenantStatus.ACTIVE


class TenantCreate(TenantBase):
    api_token: str


class TenantUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    f5_base_url: Optional[str] = None
    status: Optional[TenantStatus] = None
    api_token: Optional[str] = None


class TenantResponse(TenantBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    # NOTE: api_token is intentionally excluded from response


class TenantListResponse(BaseModel):
    items: List[TenantResponse]
    total: int
    page: int
    page_size: int


# ─── F5 Namespace / Load Balancer ─────────────────────────────────────────────

class NamespaceResponse(BaseModel):
    name: str
    display_name: Optional[str] = None


class LoadBalancerResponse(BaseModel):
    name: str
    namespace: str
    type: Optional[str] = None


# ─── Logs ─────────────────────────────────────────────────────────────────────

class LogType(str, Enum):
    ACCESS = "access"
    AUDIT = "audit"
    SECURITY = "security"


class TimeRange(str, Enum):
    LAST_1H = "1h"
    LAST_6H = "6h"
    LAST_24H = "24h"
    LAST_7D = "7d"
    CUSTOM = "custom"


class LogQueryRequest(BaseModel):
    tenant_id: uuid.UUID
    namespace: Optional[str] = None
    load_balancer: Optional[str] = None
    log_type: LogType = LogType.ACCESS
    time_range: TimeRange = TimeRange.LAST_1H
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    page: int = 1
    page_size: int = 100

    @field_validator("start_time", "end_time")
    @classmethod
    def validate_custom_range(cls, v, info):
        if info.data.get("time_range") == TimeRange.CUSTOM and v is None:
            raise ValueError("start_time and end_time required for custom range")
        return v


class LogEntry(BaseModel):
    # Core
    timestamp: Optional[datetime] = None
    time: Optional[str] = None

    # Request
    method: Optional[str] = None
    url: Optional[str] = None
    req_path: Optional[str] = None
    original_path: Optional[str] = None
    scheme: Optional[str] = None
    protocol: Optional[str] = None
    req_size: Optional[str] = None
    req_body: Optional[str] = None
    req_id: Optional[str] = None

    # Response
    status_code: Optional[str] = None
    rsp_code: Optional[str] = None
    rsp_code_class: Optional[str] = None
    rsp_code_details: Optional[str] = None
    rsp_size: Optional[str] = None
    rsp_body: Optional[str] = None
    rsp_headers: Optional[str] = None

    # Source
    source_ip: Optional[str] = None
    src_ip: Optional[str] = None
    src_port: Optional[str] = None
    src_site: Optional[str] = None
    src_instance: Optional[str] = None
    src: Optional[str] = None
    x_forwarded_for: Optional[str] = None

    # Destination
    destination: Optional[str] = None
    dst_ip: Optional[str] = None
    dst_port: Optional[str] = None
    dst_site: Optional[str] = None
    dst_instance: Optional[str] = None
    dst: Optional[str] = None

    # Domain / Authority
    domain: Optional[str] = None
    authority: Optional[str] = None
    original_authority: Optional[str] = None
    sni: Optional[str] = None

    # TLS
    tls_version: Optional[str] = None
    tls_cipher_suite: Optional[str] = None
    tls_fingerprint: Optional[str] = None
    ja4_tls_fingerprint: Optional[str] = None
    mtls: Optional[bool] = None

    # User / Client
    user_agent: Optional[str] = None
    user: Optional[str] = None
    browser_type: Optional[str] = None
    device_type: Optional[str] = None

    # Geo
    country: Optional[str] = None
    city: Optional[str] = None
    region: Optional[str] = None
    latitude: Optional[str] = None
    longitude: Optional[str] = None

    # ASN
    as_number: Optional[str] = None
    as_org: Optional[str] = None
    asn: Optional[str] = None
    network: Optional[str] = None

    # Security
    action: Optional[str] = None
    message: Optional[str] = None
    severity: Optional[str] = None
    sec_event_type: Optional[str] = None
    sec_event_name: Optional[str] = None
    policy_hits: Optional[Dict[str, Any]] = None

    # App / LB
    namespace: Optional[str] = None
    load_balancer: Optional[str] = None
    vh_name: Optional[str] = None
    vh_type: Optional[str] = None
    app: Optional[str] = None
    app_type: Optional[str] = None
    api_endpoint: Optional[str] = None

    # Infrastructure
    site: Optional[str] = None
    cluster_name: Optional[str] = None
    hostname: Optional[str] = None
    node_id: Optional[str] = None
    proxy_type: Optional[str] = None
    lb_port: Optional[str] = None
    tenant: Optional[str] = None
    stream: Optional[str] = None
    connection_state: Optional[str] = None

    # Timing
    rtt_upstream_seconds: Optional[str] = None
    rtt_downstream_seconds: Optional[str] = None
    duration_with_data_tx_delay: Optional[str] = None
    duration_with_no_data_tx_delay: Optional[str] = None
    time_to_first_upstream_tx_byte: Optional[float] = None
    time_to_last_upstream_tx_byte: Optional[float] = None
    time_to_first_upstream_rx_byte: Optional[float] = None
    time_to_last_upstream_rx_byte: Optional[float] = None
    time_to_first_downstream_tx_byte: Optional[float] = None
    time_to_last_downstream_tx_byte: Optional[float] = None
    time_to_last_rx_byte: Optional[float] = None
    connected_time: Optional[str] = None
    terminated_time: Optional[str] = None

    # Misc
    bytes_sent: Optional[int] = None
    message_key: Optional[str] = None
    messageid: Optional[str] = None
    timeseries_enabled: Optional[bool] = None

    # Raw
    raw: Optional[Dict[str, Any]] = None


class LogQueryResponse(BaseModel):
    items: List[LogEntry]
    total: int
    page: int
    page_size: int
    tenant_id: uuid.UUID
    log_type: LogType
    query_time_ms: Optional[int] = None


# ─── Elasticsearch ────────────────────────────────────────────────────────────

class ElasticsearchSendRequest(BaseModel):
    tenant_id: uuid.UUID
    namespace: Optional[str] = None
    load_balancer: Optional[str] = None
    log_type: LogType = LogType.ACCESS
    time_range: TimeRange = TimeRange.LAST_1H
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    index_name: Optional[str] = None


class ElasticsearchSendResponse(BaseModel):
    success: bool
    indexed_count: int
    index_name: str
    errors: List[str] = []


# ─── Common ───────────────────────────────────────────────────────────────────

class MessageResponse(BaseModel):
    message: str
    success: bool = True


class ErrorResponse(BaseModel):
    detail: str
    code: Optional[str] = None