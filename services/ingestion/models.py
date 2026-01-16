from datetime import datetime
from enum import Enum
from typing import Optional, Dict, Any
from pydantic import BaseModel


class TelemetryType(str, Enum):
    LOG = "log"
    TRACE = "trace"
    METRIC = "metric"


class Severity(str, Enum):
    DEBUG = "debug"
    INFO = "info"
    WARN = "warn"
    ERROR = "error"
    CRITICAL = "critical"


class TelemetryContext(BaseModel):
    trace_id: Optional[str] = None
    span_id: Optional[str] = None
    service_version: Optional[str] = None
    environment: Optional[str] = None


class Telemetry(BaseModel):
    timestamp: datetime
    source: str
    type: TelemetryType
    severity: Severity
    content: Dict[str, Any]
    context: TelemetryContext
