import asyncio
import aiohttp
import time
import statistics
from typing import List, Dict, Any
from concurrent.futures import ThreadPoolExecutor
import logging

from models.test_config import (
    EndpointConfig, TestSuiteConfig, PerformanceMetrics, 
    TestResult, TestSuiteResult, HttpMethod
)


class TestExecutor:
    """Controller for executing endpoint tests and collecting performance metrics"""
    
    def __init__(self, logger: logging.Logger):
        self.logger = logger
        self.session = None
    
    async def __aenter__(self):
        """Async context manager entry"""
        self.session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self.session:
            await self.session.close()
    
    async def execute_single_request(self, endpoint: EndpointConfig) -> PerformanceMetrics:
        """Execute a single request and return performance metrics"""
        start_time = time.time()
        timestamp = start_time
        
        try:
            # Prepare request parameters
            kwargs = {
                'timeout': aiohttp.ClientTimeout(total=endpoint.timeout),
                'headers': endpoint.headers or {}
            }
            
            if endpoint.data:
                kwargs['data'] = endpoint.data
            elif endpoint.json_data:
                kwargs['json'] = endpoint.json_data
            
            if endpoint.params:
                kwargs['params'] = endpoint.params
            
            # Execute request
            request_kwargs = {
                'method': endpoint.method.value,
                'url': endpoint.url
            }
            
            # Add optional parameters only if they exist and are not empty
            if 'timeout' in kwargs:
                request_kwargs['timeout'] = kwargs['timeout']
            
            # Check headers - only add if not empty and not just empty objects
            if 'headers' in kwargs and kwargs['headers']:
                # Filter out empty values
                filtered_headers = {k: v for k, v in kwargs['headers'].items() 
                                  if v and v != "string" and v != {}}
                if filtered_headers:
                    request_kwargs['headers'] = filtered_headers
            
            # Check data - only add if not empty and not just empty objects
            if 'data' in kwargs and kwargs['data']:
                # Filter out empty values
                filtered_data = {k: v for k, v in kwargs['data'].items() 
                               if v and v != "string" and v != {}}
                if filtered_data:
                    request_kwargs['data'] = filtered_data
            
            # Check json_data - only add if not empty and not just empty objects
            if 'json' in kwargs and kwargs['json']:
                # Filter out empty values
                filtered_json = {k: v for k, v in kwargs['json'].items() 
                               if v and v != "string" and v != {}}
                if filtered_json:
                    request_kwargs['json'] = filtered_json
            
            # Check params - only add if not empty and not just empty objects
            if 'params' in kwargs and kwargs['params']:
                # Filter out empty values
                filtered_params = {k: v for k, v in kwargs['params'].items() 
                                 if v and v != "string" and v != {}}
                if filtered_params:
                    request_kwargs['params'] = filtered_params
            
            async with self.session.request(**request_kwargs) as response:
                response_time = (time.time() - start_time) * 1000  # Convert to milliseconds
                
                # Read response content to get size
                content = await response.read()
                response_size = len(content)
                
                success = (
                    response.status == endpoint.expected_status_code 
                    if endpoint.expected_status_code 
                    else 200 <= response.status < 400
                )
                
                return PerformanceMetrics(
                    endpoint_name=endpoint.name,
                    response_time_ms=response_time,
                    status_code=response.status,
                    success=success,
                    timestamp=timestamp,
                    response_size_bytes=response_size
                )
                
        except Exception as e:
            response_time = (time.time() - start_time) * 1000
            self.logger.error(f"Error executing request to {endpoint.name}: {str(e)}")
            
            return PerformanceMetrics(
                endpoint_name=endpoint.name,
                response_time_ms=response_time,
                status_code=0,
                success=False,
                error_message=str(e),
                timestamp=timestamp
            )
    
    async def execute_endpoint_test(self, endpoint: EndpointConfig, 
                                  concurrent_requests: int, 
                                  test_duration_seconds: int,
                                  warmup_requests: int = 5) -> TestResult:
        """Execute load test for a single endpoint"""
        self.logger.info(f"Starting test for endpoint: {endpoint.name}")
        
        metrics = []
        start_time = time.time()
        end_time = start_time + test_duration_seconds
        
        # Warmup requests
        self.logger.info(f"Running {warmup_requests} warmup requests for {endpoint.name}")
        warmup_tasks = [
            self.execute_single_request(endpoint) 
            for _ in range(warmup_requests)
        ]
        warmup_results = await asyncio.gather(*warmup_tasks, return_exceptions=True)
        
        # Main test execution
        self.logger.info(f"Starting main test for {endpoint.name} for {test_duration_seconds} seconds")
        
        while time.time() < end_time:
            # Create batch of concurrent requests
            batch_tasks = [
                self.execute_single_request(endpoint) 
                for _ in range(concurrent_requests)
            ]
            
            batch_results = await asyncio.gather(*batch_tasks, return_exceptions=True)
            
            # Process results
            for result in batch_results:
                if isinstance(result, PerformanceMetrics):
                    metrics.append(result)
                elif isinstance(result, Exception):
                    self.logger.error(f"Exception in batch: {str(result)}")
                    metrics.append(PerformanceMetrics(
                        endpoint_name=endpoint.name,
                        response_time_ms=0,
                        status_code=0,
                        success=False,
                        error_message=str(result),
                        timestamp=time.time()
                    ))
        
        return self._calculate_test_result(endpoint.name, metrics)
    
    def _calculate_test_result(self, endpoint_name: str, metrics: List[PerformanceMetrics]) -> TestResult:
        """Calculate test result statistics from performance metrics"""
        if not metrics:
            return TestResult(
                endpoint_name=endpoint_name,
                total_requests=0,
                successful_requests=0,
                failed_requests=0,
                average_response_time_ms=0,
                min_response_time_ms=0,
                max_response_time_ms=0,
                median_response_time_ms=0,
                p95_response_time_ms=0,
                p99_response_time_ms=0,
                requests_per_second=0,
                error_rate=0,
                status_codes={},
                performance_metrics=metrics
            )
        
        # Basic statistics
        total_requests = len(metrics)
        successful_requests = sum(1 for m in metrics if m.success)
        failed_requests = total_requests - successful_requests
        
        # Response time statistics
        response_times = [m.response_time_ms for m in metrics if m.success]
        
        if response_times:
            average_response_time = statistics.mean(response_times)
            min_response_time = min(response_times)
            max_response_time = max(response_times)
            median_response_time = statistics.median(response_times)
            
            # Calculate percentiles
            sorted_times = sorted(response_times)
            p95_index = int(len(sorted_times) * 0.95)
            p99_index = int(len(sorted_times) * 0.99)
            
            p95_response_time = sorted_times[p95_index] if p95_index < len(sorted_times) else max_response_time
            p99_response_time = sorted_times[p99_index] if p99_index < len(sorted_times) else max_response_time
        else:
            average_response_time = min_response_time = max_response_time = 0
            median_response_time = p95_response_time = p99_response_time = 0
        
        # Calculate requests per second
        if metrics:
            time_span = max(m.timestamp for m in metrics) - min(m.timestamp for m in metrics)
            requests_per_second = total_requests / (time_span / 1000) if time_span > 0 else 0
        else:
            requests_per_second = 0
        
        # Error rate
        error_rate = (failed_requests / total_requests) * 100 if total_requests > 0 else 0
        
        # Status code distribution
        status_codes = {}
        for metric in metrics:
            status_code = metric.status_code
            status_codes[status_code] = status_codes.get(status_code, 0) + 1
        
        return TestResult(
            endpoint_name=endpoint_name,
            total_requests=total_requests,
            successful_requests=successful_requests,
            failed_requests=failed_requests,
            average_response_time_ms=average_response_time,
            min_response_time_ms=min_response_time,
            max_response_time_ms=max_response_time,
            median_response_time_ms=median_response_time,
            p95_response_time_ms=p95_response_time,
            p99_response_time_ms=p99_response_time,
            requests_per_second=requests_per_second,
            error_rate=error_rate,
            status_codes=status_codes,
            performance_metrics=metrics
        )
    
    async def execute_test_suite(self, test_suite: TestSuiteConfig) -> TestSuiteResult:
        """Execute complete test suite"""
        self.logger.info(f"Starting test suite: {test_suite.name}")
        
        start_time = time.time()
        endpoint_results = []
        
        # Execute tests for each endpoint
        for endpoint in test_suite.endpoints:
            # Update endpoint URL with base URL if needed
            if not endpoint.url.startswith('http'):
                endpoint.url = test_suite.base_url.rstrip('/') + '/' + endpoint.url.lstrip('/')
            
            result = await self.execute_endpoint_test(
                endpoint, 
                test_suite.concurrent_requests, 
                test_suite.test_duration_seconds,
                test_suite.warmup_requests
            )
            endpoint_results.append(result)
        
        end_time = time.time()
        total_duration = end_time - start_time
        
        # Calculate overall statistics
        total_requests = sum(r.total_requests for r in endpoint_results)
        total_successful = sum(r.successful_requests for r in endpoint_results)
        total_failed = sum(r.failed_requests for r in endpoint_results)
        
        overall_rps = sum(r.requests_per_second for r in endpoint_results)
        overall_error_rate = (total_failed / total_requests * 100) if total_requests > 0 else 0
        
        return TestSuiteResult(
            suite_name=test_suite.name,
            start_time=start_time,
            end_time=end_time,
            total_duration_seconds=total_duration,
            endpoint_results=endpoint_results,
            overall_requests_per_second=overall_rps,
            overall_error_rate=overall_error_rate,
            total_requests=total_requests,
            total_successful_requests=total_successful,
            total_failed_requests=total_failed
        )
