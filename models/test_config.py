from dataclasses import dataclass
from typing import Dict, Any, Optional, List
from enum import Enum


class HttpMethod(Enum):
    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    DELETE = "DELETE"
    PATCH = "PATCH"


@dataclass
class EndpointConfig:
    """Configuration for a single endpoint test"""
    name: str
    url: str
    method: HttpMethod
    headers: Optional[Dict[str, str]] = None
    data: Optional[Dict[str, Any]] = None
    json_data: Optional[Dict[str, Any]] = None
    params: Optional[Dict[str, Any]] = None
    timeout: int = 30
    expected_status_code: Optional[int] = None
    description: Optional[str] = None


@dataclass
class TestSuiteConfig:
    """Configuration for a complete test suite"""
    name: str
    base_url: str
    endpoints: List[EndpointConfig]
    concurrent_requests: int = 1
    test_duration_seconds: int = 60
    warmup_requests: int = 5
    description: Optional[str] = None


@dataclass
class PerformanceMetrics:
    """Performance metrics for a single request"""
    endpoint_name: str
    response_time_ms: float
    status_code: int
    success: bool
    error_message: Optional[str] = None
    timestamp: float = 0.0
    response_size_bytes: int = 0


@dataclass
class TestResult:
    """Complete test result for an endpoint"""
    endpoint_name: str
    total_requests: int
    successful_requests: int
    failed_requests: int
    average_response_time_ms: float
    min_response_time_ms: float
    max_response_time_ms: float
    median_response_time_ms: float
    p95_response_time_ms: float
    p99_response_time_ms: float
    requests_per_second: float
    error_rate: float
    status_codes: Dict[int, int]
    performance_metrics: List[PerformanceMetrics]


@dataclass
class TestSuiteResult:
    """Complete test suite results"""
    suite_name: str
    start_time: float
    end_time: float
    total_duration_seconds: float
    endpoint_results: List[TestResult]
    overall_requests_per_second: float
    overall_error_rate: float
    total_requests: int
    total_successful_requests: int
    total_failed_requests: int
