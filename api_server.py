#!/usr/bin/env python3
"""
FastAPI Server for Endpoint Testing
A web API for testing any API endpoints with performance metrics
"""

import asyncio
import json
import os
from datetime import datetime
from typing import List, Dict, Any, Optional
from pathlib import Path

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
import uvicorn

from config.logging_config import LoggingConfig, PerformanceLogger
from controllers.test_manager import TestManager
from controllers.test_executor import TestExecutor
from views.result_display import ResultDisplay
from models.test_config import TestSuiteConfig, EndpointConfig, HttpMethod, TestSuiteResult


# Pydantic models for API
class EndpointRequest(BaseModel):
    name: str
    url: str
    method: str = "GET"
    headers: Optional[Dict[str, str]] = None
    data: Optional[Dict[str, Any]] = None
    json_data: Optional[Dict[str, Any]] = None
    params: Optional[Dict[str, Any]] = None
    timeout: int = 30
    expected_status_code: Optional[int] = None
    description: Optional[str] = None


class TestSuiteRequest(BaseModel):
    name: str
    base_url: str
    endpoints: List[EndpointRequest]
    concurrent_requests: int = Field(default=1, ge=1, le=100)
    test_duration_seconds: int = Field(default=60, ge=1, le=3600)
    warmup_requests: int = Field(default=5, ge=0, le=100)
    description: Optional[str] = None
    generate_files: bool = Field(default=True, description="Generate output files or not")


class TestResponse(BaseModel):
    success: bool
    message: str
    test_id: Optional[str] = None
    results: Optional[Dict[str, Any]] = None


class QuickTestRequest(BaseModel):
    url: str
    method: str = "GET"
    headers: Optional[Dict[str, str]] = None
    data: Optional[Dict[str, Any]] = None
    json_data: Optional[Dict[str, Any]] = None
    params: Optional[Dict[str, Any]] = None
    concurrent_requests: int = Field(default=1, ge=1, le=50)
    test_duration_seconds: int = Field(default=10, ge=1, le=300)
    warmup_requests: int = Field(default=2, ge=0, le=20)
    generate_files: bool = Field(default=False)


# Initialize FastAPI app
app = FastAPI(
    title="Endpoint Performance Tester API",
    description="A powerful API for testing endpoint performance with detailed metrics",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Initialize components
logging_config = LoggingConfig()
logger = logging_config.setup_logger("api_server")
performance_logger = PerformanceLogger(logging_config.setup_performance_logger())
test_manager = TestManager(logger)
result_display = ResultDisplay(logger)

# Store for active tests
active_tests: Dict[str, Any] = {}
test_results: Dict[str, TestSuiteResult] = {}


@app.get("/")
async def root():
    """Root endpoint - redirect to docs"""
    return {
        "message": "🚀 Endpoint Performance Tester API",
        "docs": "/docs",
        "redoc": "/redoc",
        "health": "/api/health",
        "quick_test": "/api/quick-test",
        "test_suite": "/api/test-suite"
    }


@app.post("/api/quick-test", response_model=TestResponse)
async def quick_test(request: QuickTestRequest):
    """Run a quick test on a single endpoint"""
    try:
        # Create endpoint config
        endpoint = EndpointConfig(
            name=f"Quick Test - {request.method}",
            url=request.url,
            method=HttpMethod(request.method.upper()),
            headers=request.headers,
            data=request.data,
            json_data=request.json_data,
            params=request.params,
            timeout=30
        )
        
        # Create test suite config
        test_suite = TestSuiteConfig(
            name=f"Quick Test - {datetime.now().strftime('%Y%m%d_%H%M%S')}",
            base_url="",
            endpoints=[endpoint],
            concurrent_requests=request.concurrent_requests,
            test_duration_seconds=request.test_duration_seconds,
            warmup_requests=request.warmup_requests
        )
        
        # Run test
        async with TestExecutor(logger) as executor:
            result = await executor.execute_test_suite(test_suite)
        
        # Store result
        test_id = f"quick_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        test_results[test_id] = result
        
        # Generate files if requested
        if request.generate_files:
            result_display.export_results_to_json(result, f"quick_test_{test_id}.json")
            result_display.export_results_to_csv(result, f"quick_test_{test_id}.csv")
        
        # Convert result to dict for JSON response
        result_dict = {
            "suite_name": result.suite_name,
            "total_duration_seconds": result.total_duration_seconds,
            "total_requests": result.total_requests,
            "total_successful_requests": result.total_successful_requests,
            "total_failed_requests": result.total_failed_requests,
            "overall_requests_per_second": result.overall_requests_per_second,
            "overall_error_rate": result.overall_error_rate,
            "endpoint_results": []
        }
        
        for endpoint_result in result.endpoint_results:
            endpoint_dict = {
                "endpoint_name": endpoint_result.endpoint_name,
                "total_requests": endpoint_result.total_requests,
                "successful_requests": endpoint_result.successful_requests,
                "failed_requests": endpoint_result.failed_requests,
                "average_response_time_ms": endpoint_result.average_response_time_ms,
                "min_response_time_ms": endpoint_result.min_response_time_ms,
                "max_response_time_ms": endpoint_result.max_response_time_ms,
                "median_response_time_ms": endpoint_result.median_response_time_ms,
                "p95_response_time_ms": endpoint_result.p95_response_time_ms,
                "p99_response_time_ms": endpoint_result.p99_response_time_ms,
                "requests_per_second": endpoint_result.requests_per_second,
                "error_rate": endpoint_result.error_rate,
                "status_codes": endpoint_result.status_codes
            }
            result_dict["endpoint_results"].append(endpoint_dict)
        
        return TestResponse(
            success=True,
            message="Quick test completed successfully",
            test_id=test_id,
            results=result_dict
        )
        
    except Exception as e:
        logger.error(f"Error in quick test: {str(e)}")
        return TestResponse(
            success=False,
            message=f"Error running quick test: {str(e)}"
        )


@app.post("/api/test-suite", response_model=TestResponse)
async def run_test_suite(request: TestSuiteRequest):
    """Run a comprehensive test suite"""
    try:
        # Convert endpoints
        endpoints = []
        for ep in request.endpoints:
            endpoint = EndpointConfig(
                name=ep.name,
                url=ep.url,
                method=HttpMethod(ep.method.upper()),
                headers=ep.headers,
                data=ep.data,
                json_data=ep.json_data,
                params=ep.params,
                timeout=ep.timeout,
                expected_status_code=ep.expected_status_code,
                description=ep.description
            )
            endpoints.append(endpoint)
        
        # Create test suite
        test_suite = TestSuiteConfig(
            name=request.name,
            base_url=request.base_url,
            endpoints=endpoints,
            concurrent_requests=request.concurrent_requests,
            test_duration_seconds=request.test_duration_seconds,
            warmup_requests=request.warmup_requests,
            description=request.description
        )
        
        # Run test
        async with TestExecutor(logger) as executor:
            result = await executor.execute_test_suite(test_suite)
        
        # Store result
        test_id = f"suite_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        test_results[test_id] = result
        
        # Generate files if requested
        if request.generate_files:
            result_display.export_results_to_json(result, f"test_suite_{test_id}.json")
            result_display.export_results_to_csv(result, f"test_suite_{test_id}.csv")
            report = result_display.generate_performance_report(result)
            with open(f"test_report_{test_id}.md", 'w', encoding='utf-8') as f:
                f.write(report)
        
        # Convert result to dict for JSON response
        result_dict = {
            "suite_name": result.suite_name,
            "total_duration_seconds": result.total_duration_seconds,
            "total_requests": result.total_requests,
            "total_successful_requests": result.total_successful_requests,
            "total_failed_requests": result.total_failed_requests,
            "overall_requests_per_second": result.overall_requests_per_second,
            "overall_error_rate": result.overall_error_rate,
            "endpoint_results": []
        }
        
        for endpoint_result in result.endpoint_results:
            endpoint_dict = {
                "endpoint_name": endpoint_result.endpoint_name,
                "total_requests": endpoint_result.total_requests,
                "successful_requests": endpoint_result.successful_requests,
                "failed_requests": endpoint_result.failed_requests,
                "average_response_time_ms": endpoint_result.average_response_time_ms,
                "min_response_time_ms": endpoint_result.min_response_time_ms,
                "max_response_time_ms": endpoint_result.max_response_time_ms,
                "median_response_time_ms": endpoint_result.median_response_time_ms,
                "p95_response_time_ms": endpoint_result.p95_response_time_ms,
                "p99_response_time_ms": endpoint_result.p99_response_time_ms,
                "requests_per_second": endpoint_result.requests_per_second,
                "error_rate": endpoint_result.error_rate,
                "status_codes": endpoint_result.status_codes
            }
            result_dict["endpoint_results"].append(endpoint_dict)
        
        return TestResponse(
            success=True,
            message="Test suite completed successfully",
            test_id=test_id,
            results=result_dict
        )
        
    except Exception as e:
        logger.error(f"Error in test suite: {str(e)}")
        return TestResponse(
            success=False,
            message=f"Error running test suite: {str(e)}"
        )


@app.get("/api/test-history")
async def get_test_history():
    """Get test history"""
    history = []
    for test_id, result in test_results.items():
        history.append({
            "test_id": test_id,
            "suite_name": result.suite_name,
            "start_time": result.start_time,
            "total_requests": result.total_requests,
            "overall_requests_per_second": result.overall_requests_per_second,
            "overall_error_rate": result.overall_error_rate
        })
    
    # Sort by start time (newest first)
    history.sort(key=lambda x: x["start_time"], reverse=True)
    return history[:20]  # Return last 20 tests


@app.get("/api/test/{test_id}")
async def get_test_result(test_id: str):
    """Get specific test result"""
    if test_id not in test_results:
        raise HTTPException(status_code=404, detail="Test not found")
    
    result = test_results[test_id]
    return result


@app.delete("/api/test/{test_id}")
async def delete_test_result(test_id: str):
    """Delete test result"""
    if test_id not in test_results:
        raise HTTPException(status_code=404, detail="Test not found")
    
    del test_results[test_id]
    return {"message": "Test result deleted successfully"}


@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "active_tests": len(active_tests),
        "total_test_results": len(test_results)
    }


if __name__ == "__main__":
    # Create logs directory
    os.makedirs("logs", exist_ok=True)
    
    # Run the server
    uvicorn.run(
        "api_server:app",
        host="0.0.0.0",
        port=3000,
        reload=True,
        log_level="info"
    )
