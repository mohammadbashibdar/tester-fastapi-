import json
from typing import List, Dict, Any
from datetime import datetime
import logging

from models.test_config import TestResult, TestSuiteResult, PerformanceMetrics


class ResultDisplay:
    """View for displaying test results in various formats"""
    
    def __init__(self, logger: logging.Logger):
        self.logger = logger
    
    def display_test_result(self, result: TestResult, detailed: bool = False):
        """Display single endpoint test result"""
        print(f"\n{'='*60}")
        print(f"ENDPOINT TEST RESULT: {result.endpoint_name}")
        print(f"{'='*60}")
        
        # Basic statistics
        print(f"Total Requests: {result.total_requests}")
        print(f"Successful: {result.successful_requests}")
        print(f"Failed: {result.failed_requests}")
        print(f"Success Rate: {100 - result.error_rate:.2f}%")
        print(f"Error Rate: {result.error_rate:.2f}%")
        print(f"Requests/Second: {result.requests_per_second:.2f}")
        
        # Response time statistics
        print(f"\nResponse Time Statistics (ms):")
        print(f"  Average: {result.average_response_time_ms:.2f}")
        print(f"  Median:  {result.median_response_time_ms:.2f}")
        print(f"  Min:     {result.min_response_time_ms:.2f}")
        print(f"  Max:     {result.max_response_time_ms:.2f}")
        print(f"  95th %:  {result.p95_response_time_ms:.2f}")
        print(f"  99th %:  {result.p99_response_time_ms:.2f}")
        
        # Status code distribution
        if result.status_codes:
            print(f"\nStatus Code Distribution:")
            for status_code, count in sorted(result.status_codes.items()):
                percentage = (count / result.total_requests) * 100
                print(f"  {status_code}: {count} ({percentage:.1f}%)")
        
        # Detailed metrics if requested
        if detailed and result.performance_metrics:
            print(f"\nDetailed Performance Metrics:")
            print(f"{'Timestamp':<20} {'Response Time (ms)':<18} {'Status':<8} {'Success':<8} {'Size (bytes)':<12}")
            print("-" * 80)
            
            for metric in result.performance_metrics[:20]:  # Show first 20
                timestamp = datetime.fromtimestamp(metric.timestamp).strftime('%H:%M:%S.%f')[:-3]
                print(f"{timestamp:<20} {metric.response_time_ms:<18.2f} {metric.status_code:<8} {str(metric.success):<8} {metric.response_size_bytes:<12}")
            
            if len(result.performance_metrics) > 20:
                print(f"... and {len(result.performance_metrics) - 20} more records")
    
    def display_test_suite_result(self, result: TestSuiteResult, detailed: bool = False):
        """Display complete test suite result"""
        print(f"\n{'='*80}")
        print(f"TEST SUITE RESULT: {result.suite_name}")
        print(f"{'='*80}")
        
        # Overall statistics
        print(f"Test Duration: {result.total_duration_seconds:.2f} seconds")
        print(f"Total Requests: {result.total_requests}")
        print(f"Successful Requests: {result.total_successful_requests}")
        print(f"Failed Requests: {result.total_failed_requests}")
        print(f"Overall Success Rate: {100 - result.overall_error_rate:.2f}%")
        print(f"Overall Error Rate: {result.overall_error_rate:.2f}%")
        print(f"Overall RPS: {result.overall_requests_per_second:.2f}")
        
        # Individual endpoint results
        print(f"\nIndividual Endpoint Results:")
        print(f"{'Endpoint':<25} {'Requests':<10} {'Success%':<10} {'Avg Time (ms)':<15} {'RPS':<10}")
        print("-" * 80)
        
        for endpoint_result in result.endpoint_results:
            success_rate = 100 - endpoint_result.error_rate
            print(f"{endpoint_result.endpoint_name:<25} {endpoint_result.total_requests:<10} {success_rate:<10.1f} {endpoint_result.average_response_time_ms:<15.2f} {endpoint_result.requests_per_second:<10.2f}")
        
        # Detailed results for each endpoint
        if detailed:
            for endpoint_result in result.endpoint_results:
                self.display_test_result(endpoint_result, detailed=True)
    
    def display_performance_summary(self, results: List[TestResult]):
        """Display performance summary for multiple test results"""
        if not results:
            print("No test results to display")
            return
        
        print(f"\n{'='*80}")
        print("PERFORMANCE SUMMARY")
        print(f"{'='*80}")
        
        # Calculate overall statistics
        total_requests = sum(r.total_requests for r in results)
        total_successful = sum(r.successful_requests for r in results)
        total_failed = sum(r.failed_requests for r in results)
        overall_error_rate = (total_failed / total_requests * 100) if total_requests > 0 else 0
        overall_rps = sum(r.requests_per_second for r in results)
        
        print(f"Total Endpoints Tested: {len(results)}")
        print(f"Total Requests: {total_requests}")
        print(f"Overall Success Rate: {100 - overall_error_rate:.2f}%")
        print(f"Overall RPS: {overall_rps:.2f}")
        
        # Performance ranking
        print(f"\nPerformance Ranking (by Average Response Time):")
        sorted_results = sorted(results, key=lambda x: x.average_response_time_ms)
        
        print(f"{'Rank':<5} {'Endpoint':<25} {'Avg Time (ms)':<15} {'RPS':<10} {'Success%':<10}")
        print("-" * 80)
        
        for i, result in enumerate(sorted_results, 1):
            success_rate = 100 - result.error_rate
            print(f"{i:<5} {result.endpoint_name:<25} {result.average_response_time_ms:<15.2f} {result.requests_per_second:<10.2f} {success_rate:<10.1f}")
    
    def export_results_to_json(self, result: TestSuiteResult, file_path: str):
        """Export test results to JSON file"""
        export_data = {
            'suite_name': result.suite_name,
            'start_time': result.start_time,
            'end_time': result.end_time,
            'total_duration_seconds': result.total_duration_seconds,
            'overall_requests_per_second': result.overall_requests_per_second,
            'overall_error_rate': result.overall_error_rate,
            'total_requests': result.total_requests,
            'total_successful_requests': result.total_successful_requests,
            'total_failed_requests': result.total_failed_requests,
            'endpoint_results': []
        }
        
        for endpoint_result in result.endpoint_results:
            endpoint_data = {
                'endpoint_name': endpoint_result.endpoint_name,
                'total_requests': endpoint_result.total_requests,
                'successful_requests': endpoint_result.successful_requests,
                'failed_requests': endpoint_result.failed_requests,
                'average_response_time_ms': endpoint_result.average_response_time_ms,
                'min_response_time_ms': endpoint_result.min_response_time_ms,
                'max_response_time_ms': endpoint_result.max_response_time_ms,
                'median_response_time_ms': endpoint_result.median_response_time_ms,
                'p95_response_time_ms': endpoint_result.p95_response_time_ms,
                'p99_response_time_ms': endpoint_result.p99_response_time_ms,
                'requests_per_second': endpoint_result.requests_per_second,
                'error_rate': endpoint_result.error_rate,
                'status_codes': endpoint_result.status_codes,
                'performance_metrics': [
                    {
                        'timestamp': metric.timestamp,
                        'response_time_ms': metric.response_time_ms,
                        'status_code': metric.status_code,
                        'success': metric.success,
                        'error_message': metric.error_message,
                        'response_size_bytes': metric.response_size_bytes
                    }
                    for metric in endpoint_result.performance_metrics
                ]
            }
            export_data['endpoint_results'].append(endpoint_data)
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, indent=2, ensure_ascii=False)
        
        self.logger.info(f"Results exported to: {file_path}")
    
    def export_results_to_csv(self, result: TestSuiteResult, file_path: str):
        """Export test results to CSV file"""
        import csv
        
        with open(file_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            
            # Write header
            writer.writerow([
                'Suite Name', 'Endpoint Name', 'Total Requests', 'Successful Requests',
                'Failed Requests', 'Success Rate %', 'Error Rate %', 'Avg Response Time (ms)',
                'Min Response Time (ms)', 'Max Response Time (ms)', 'Median Response Time (ms)',
                '95th Percentile (ms)', '99th Percentile (ms)', 'Requests/Second'
            ])
            
            # Write data
            for endpoint_result in result.endpoint_results:
                success_rate = 100 - endpoint_result.error_rate
                writer.writerow([
                    result.suite_name,
                    endpoint_result.endpoint_name,
                    endpoint_result.total_requests,
                    endpoint_result.successful_requests,
                    endpoint_result.failed_requests,
                    f"{success_rate:.2f}",
                    f"{endpoint_result.error_rate:.2f}",
                    f"{endpoint_result.average_response_time_ms:.2f}",
                    f"{endpoint_result.min_response_time_ms:.2f}",
                    f"{endpoint_result.max_response_time_ms:.2f}",
                    f"{endpoint_result.median_response_time_ms:.2f}",
                    f"{endpoint_result.p95_response_time_ms:.2f}",
                    f"{endpoint_result.p99_response_time_ms:.2f}",
                    f"{endpoint_result.requests_per_second:.2f}"
                ])
        
        self.logger.info(f"Results exported to CSV: {file_path}")
    
    def generate_performance_report(self, result: TestSuiteResult) -> str:
        """Generate a detailed performance report"""
        report = []
        report.append(f"# Performance Test Report: {result.suite_name}")
        report.append(f"Generated at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("")
        
        # Executive Summary
        report.append("## Executive Summary")
        report.append(f"- **Test Duration**: {result.total_duration_seconds:.2f} seconds")
        report.append(f"- **Total Requests**: {result.total_requests}")
        report.append(f"- **Success Rate**: {100 - result.overall_error_rate:.2f}%")
        report.append(f"- **Overall RPS**: {result.overall_requests_per_second:.2f}")
        report.append("")
        
        # Detailed Results
        report.append("## Detailed Results")
        for endpoint_result in result.endpoint_results:
            report.append(f"### {endpoint_result.endpoint_name}")
            report.append(f"- **Requests**: {endpoint_result.total_requests}")
            report.append(f"- **Success Rate**: {100 - endpoint_result.error_rate:.2f}%")
            report.append(f"- **Average Response Time**: {endpoint_result.average_response_time_ms:.2f} ms")
            report.append(f"- **95th Percentile**: {endpoint_result.p95_response_time_ms:.2f} ms")
            report.append(f"- **99th Percentile**: {endpoint_result.p99_response_time_ms:.2f} ms")
            report.append(f"- **RPS**: {endpoint_result.requests_per_second:.2f}")
            report.append("")
        
        return "\n".join(report)
