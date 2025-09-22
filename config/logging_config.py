import logging
import logging.handlers
from pathlib import Path
from datetime import datetime
import os


class LoggingConfig:
    """Configuration for logging system"""
    
    def __init__(self, log_dir: str = "logs"):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(exist_ok=True)
    
    def setup_logger(self, name: str = "endpoint_tester", level: int = logging.INFO) -> logging.Logger:
        """Setup logger with file and console handlers"""
        logger = logging.getLogger(name)
        logger.setLevel(level)
        
        # Clear existing handlers
        logger.handlers.clear()
        
        # Create formatters
        detailed_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        simple_formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%H:%M:%S'
        )
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(simple_formatter)
        logger.addHandler(console_handler)
        
        # File handler for all logs
        log_file = self.log_dir / f"{name}_{datetime.now().strftime('%Y%m%d')}.log"
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(detailed_formatter)
        logger.addHandler(file_handler)
        
        # Performance log handler
        perf_log_file = self.log_dir / f"performance_{datetime.now().strftime('%Y%m%d')}.log"
        perf_handler = logging.FileHandler(perf_log_file, encoding='utf-8')
        perf_handler.setLevel(logging.INFO)
        perf_handler.setFormatter(detailed_formatter)
        
        # Add filter to only log performance-related messages
        perf_filter = PerformanceLogFilter()
        perf_handler.addFilter(perf_filter)
        logger.addHandler(perf_handler)
        
        # Error log handler
        error_log_file = self.log_dir / f"errors_{datetime.now().strftime('%Y%m%d')}.log"
        error_handler = logging.FileHandler(error_log_file, encoding='utf-8')
        error_handler.setLevel(logging.ERROR)
        error_handler.setFormatter(detailed_formatter)
        logger.addHandler(error_handler)
        
        return logger
    
    def setup_performance_logger(self, name: str = "performance") -> logging.Logger:
        """Setup dedicated performance logger"""
        logger = logging.getLogger(name)
        logger.setLevel(logging.INFO)
        
        # Clear existing handlers
        logger.handlers.clear()
        
        # Performance log file with rotation
        perf_log_file = self.log_dir / "performance.log"
        handler = logging.handlers.RotatingFileHandler(
            perf_log_file, 
            maxBytes=10*1024*1024,  # 10MB
            backupCount=5,
            encoding='utf-8'
        )
        
        formatter = logging.Formatter(
            '%(asctime)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S.%f'
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        
        return logger


class PerformanceLogFilter(logging.Filter):
    """Filter to only log performance-related messages"""
    
    def filter(self, record):
        return (
            'performance' in record.getMessage().lower() or
            'response_time' in record.getMessage().lower() or
            'rps' in record.getMessage().lower() or
            'requests_per_second' in record.getMessage().lower() or
            'latency' in record.getMessage().lower()
        )


class PerformanceLogger:
    """Specialized logger for performance metrics"""
    
    def __init__(self, logger: logging.Logger):
        self.logger = logger
    
    def log_request_metrics(self, endpoint_name: str, response_time_ms: float, 
                          status_code: int, success: bool, response_size: int = 0):
        """Log individual request metrics"""
        self.logger.info(
            f"PERF: {endpoint_name} | "
            f"Time: {response_time_ms:.2f}ms | "
            f"Status: {status_code} | "
            f"Success: {success} | "
            f"Size: {response_size} bytes"
        )
    
    def log_endpoint_summary(self, endpoint_name: str, total_requests: int,
                           successful_requests: int, avg_response_time: float,
                           rps: float, error_rate: float):
        """Log endpoint test summary"""
        self.logger.info(
            f"ENDPOINT_SUMMARY: {endpoint_name} | "
            f"Total: {total_requests} | "
            f"Success: {successful_requests} | "
            f"Avg Time: {avg_response_time:.2f}ms | "
            f"RPS: {rps:.2f} | "
            f"Error Rate: {error_rate:.2f}%"
        )
    
    def log_suite_summary(self, suite_name: str, total_requests: int,
                         total_successful: int, overall_rps: float,
                         overall_error_rate: float, duration: float):
        """Log test suite summary"""
        self.logger.info(
            f"SUITE_SUMMARY: {suite_name} | "
            f"Duration: {duration:.2f}s | "
            f"Total: {total_requests} | "
            f"Success: {total_successful} | "
            f"RPS: {overall_rps:.2f} | "
            f"Error Rate: {overall_error_rate:.2f}%"
        )
    
    def log_test_start(self, test_name: str, duration: int, concurrent_requests: int):
        """Log test start information"""
        self.logger.info(
            f"TEST_START: {test_name} | "
            f"Duration: {duration}s | "
            f"Concurrent: {concurrent_requests}"
        )
    
    def log_test_end(self, test_name: str, duration: float):
        """Log test end information"""
        self.logger.info(f"TEST_END: {test_name} | Duration: {duration:.2f}s")
