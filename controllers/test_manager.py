import json
import yaml
import logging
from typing import List, Dict, Any, Optional
from pathlib import Path

from models.test_config import TestSuiteConfig, EndpointConfig, HttpMethod
from controllers.test_executor import TestExecutor


class TestManager:
    """Controller for managing test configurations and execution"""
    
    def __init__(self, logger: logging.Logger):
        self.logger = logger
        self.test_suites: Dict[str, TestSuiteConfig] = {}
    
    def load_test_suite_from_file(self, file_path: str) -> TestSuiteConfig:
        """Load test suite configuration from JSON or YAML file"""
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"Test configuration file not found: {file_path}")
        
        with open(file_path, 'r', encoding='utf-8') as f:
            if file_path.suffix.lower() in ['.yaml', '.yml']:
                config_data = yaml.safe_load(f)
            else:
                config_data = json.load(f)
        
        return self._parse_test_suite_config(config_data)
    
    def _parse_test_suite_config(self, config_data: Dict[str, Any]) -> TestSuiteConfig:
        """Parse test suite configuration from dictionary"""
        endpoints = []
        
        for endpoint_data in config_data.get('endpoints', []):
            endpoint = EndpointConfig(
                name=endpoint_data['name'],
                url=endpoint_data['url'],
                method=HttpMethod(endpoint_data.get('method', 'GET').upper()),
                headers=endpoint_data.get('headers'),
                data=endpoint_data.get('data'),
                json_data=endpoint_data.get('json_data'),
                params=endpoint_data.get('params'),
                timeout=endpoint_data.get('timeout', 30),
                expected_status_code=endpoint_data.get('expected_status_code'),
                description=endpoint_data.get('description')
            )
            endpoints.append(endpoint)
        
        return TestSuiteConfig(
            name=config_data['name'],
            base_url=config_data['base_url'],
            endpoints=endpoints,
            concurrent_requests=config_data.get('concurrent_requests', 1),
            test_duration_seconds=config_data.get('test_duration_seconds', 60),
            warmup_requests=config_data.get('warmup_requests', 5),
            description=config_data.get('description')
        )
    
    def create_test_suite_from_dict(self, config_data: Dict[str, Any]) -> TestSuiteConfig:
        """Create test suite from dictionary configuration"""
        return self._parse_test_suite_config(config_data)
    
    def add_test_suite(self, test_suite: TestSuiteConfig):
        """Add test suite to manager"""
        self.test_suites[test_suite.name] = test_suite
        self.logger.info(f"Added test suite: {test_suite.name}")
    
    def get_test_suite(self, name: str) -> Optional[TestSuiteConfig]:
        """Get test suite by name"""
        return self.test_suites.get(name)
    
    def list_test_suites(self) -> List[str]:
        """List all available test suite names"""
        return list(self.test_suites.keys())
    
    def remove_test_suite(self, name: str) -> bool:
        """Remove test suite by name"""
        if name in self.test_suites:
            del self.test_suites[name]
            self.logger.info(f"Removed test suite: {name}")
            return True
        return False
    
    async def run_test_suite(self, suite_name: str) -> Optional[Any]:
        """Run a specific test suite"""
        test_suite = self.get_test_suite(suite_name)
        if not test_suite:
            self.logger.error(f"Test suite not found: {suite_name}")
            return None
        
        self.logger.info(f"Running test suite: {suite_name}")
        
        async with TestExecutor(self.logger) as executor:
            return await executor.execute_test_suite(test_suite)
    
    async def run_all_test_suites(self) -> Dict[str, Any]:
        """Run all available test suites"""
        results = {}
        
        for suite_name in self.test_suites:
            self.logger.info(f"Running test suite: {suite_name}")
            result = await self.run_test_suite(suite_name)
            if result:
                results[suite_name] = result
        
        return results
    
    def save_test_suite_to_file(self, test_suite: TestSuiteConfig, file_path: str):
        """Save test suite configuration to file"""
        config_data = {
            'name': test_suite.name,
            'base_url': test_suite.base_url,
            'concurrent_requests': test_suite.concurrent_requests,
            'test_duration_seconds': test_suite.test_duration_seconds,
            'warmup_requests': test_suite.warmup_requests,
            'description': test_suite.description,
            'endpoints': []
        }
        
        for endpoint in test_suite.endpoints:
            endpoint_data = {
                'name': endpoint.name,
                'url': endpoint.url,
                'method': endpoint.method.value,
                'timeout': endpoint.timeout,
                'description': endpoint.description
            }
            
            if endpoint.headers:
                endpoint_data['headers'] = endpoint.headers
            if endpoint.data:
                endpoint_data['data'] = endpoint.data
            if endpoint.json_data:
                endpoint_data['json_data'] = endpoint.json_data
            if endpoint.params:
                endpoint_data['params'] = endpoint.params
            if endpoint.expected_status_code:
                endpoint_data['expected_status_code'] = endpoint.expected_status_code
            
            config_data['endpoints'].append(endpoint_data)
        
        file_path = Path(file_path)
        with open(file_path, 'w', encoding='utf-8') as f:
            if file_path.suffix.lower() in ['.yaml', '.yml']:
                yaml.dump(config_data, f, default_flow_style=False, allow_unicode=True)
            else:
                json.dump(config_data, f, indent=2, ensure_ascii=False)
        
        self.logger.info(f"Saved test suite to: {file_path}")
    
    def create_sample_config(self, file_path: str):
        """Create a sample test configuration file"""
        sample_config = {
            'name': 'Sample API Test Suite',
            'base_url': 'https://api.example.com',
            'concurrent_requests': 5,
            'test_duration_seconds': 30,
            'warmup_requests': 3,
            'description': 'Sample test suite for API endpoints',
            'endpoints': [
                {
                    'name': 'Get Users',
                    'url': '/users',
                    'method': 'GET',
                    'headers': {
                        'Authorization': 'Bearer your-token-here'
                    },
                    'expected_status_code': 200,
                    'description': 'Get list of users'
                },
                {
                    'name': 'Create User',
                    'url': '/users',
                    'method': 'POST',
                    'headers': {
                        'Authorization': 'Bearer your-token-here',
                        'Content-Type': 'application/json'
                    },
                    'json_data': {
                        'name': 'Test User',
                        'email': 'test@example.com'
                    },
                    'expected_status_code': 201,
                    'description': 'Create a new user'
                },
                {
                    'name': 'Get User by ID',
                    'url': '/users/1',
                    'method': 'GET',
                    'headers': {
                        'Authorization': 'Bearer your-token-here'
                    },
                    'expected_status_code': 200,
                    'description': 'Get specific user by ID'
                }
            ]
        }
        
        self.save_test_suite_to_file(
            self.create_test_suite_from_dict(sample_config), 
            file_path
        )
