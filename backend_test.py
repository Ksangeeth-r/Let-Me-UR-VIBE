#!/usr/bin/env python3
"""
Comprehensive Backend API Tests for Android Autopilot System
Tests all endpoints with realistic data and proper error handling
"""

import asyncio
import aiohttp
import json
import base64
import time
from datetime import datetime, timezone
from typing import Dict, Any, List
import uuid

# Backend URL from environment
BACKEND_URL = "https://auto-tasks-2.preview.emergentagent.com/api"

class AndroidAutopilotTester:
    def __init__(self):
        self.session = None
        self.test_results = []
        
    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    def log_result(self, test_name: str, success: bool, response_time: float, details: str = ""):
        """Log test result"""
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {test_name} ({response_time:.2f}s) - {details}")
        self.test_results.append({
            "test": test_name,
            "success": success,
            "response_time": response_time,
            "details": details
        })
    
    async def test_health_endpoints(self):
        """Test health check endpoints"""
        print("\n🔍 Testing Health Endpoints...")
        
        # Test root endpoint
        start_time = time.time()
        try:
            async with self.session.get(f"{BACKEND_URL}/") as response:
                response_time = time.time() - start_time
                data = await response.json()
                
                success = (
                    response.status == 200 and
                    "message" in data and
                    "Android Autopilot" in data["message"] and
                    data.get("status") == "operational"
                )
                
                self.log_result(
                    "Root Endpoint (/api/)",
                    success,
                    response_time,
                    f"Status: {response.status}, Message: {data.get('message', 'N/A')}"
                )
        except Exception as e:
            self.log_result("Root Endpoint (/api/)", False, time.time() - start_time, f"Error: {str(e)}")
        
        # Test health endpoint
        start_time = time.time()
        try:
            async with self.session.get(f"{BACKEND_URL}/health") as response:
                response_time = time.time() - start_time
                data = await response.json()
                
                success = (
                    response.status == 200 and
                    data.get("status") == "healthy" and
                    "timestamp" in data
                )
                
                self.log_result(
                    "Health Check (/api/health)",
                    success,
                    response_time,
                    f"Status: {response.status}, Health: {data.get('status', 'N/A')}"
                )
        except Exception as e:
            self.log_result("Health Check (/api/health)", False, time.time() - start_time, f"Error: {str(e)}")
    
    async def test_generate_plan_endpoint(self):
        """Test automation plan generation - CRITICAL ENDPOINT"""
        print("\n🤖 Testing Plan Generation (CRITICAL)...")
        
        test_commands = [
            {
                "command": "Open WhatsApp and send message to John saying Hello",
                "context": {"device_type": "Android", "current_app": "Home"}
            },
            {
                "command": "Open Settings app",
                "context": None
            },
            {
                "command": "Take a screenshot and save it",
                "context": {"storage_permission": True}
            }
        ]
        
        for i, test_case in enumerate(test_commands):
            start_time = time.time()
            try:
                payload = {
                    "command": test_case["command"],
                    "context": test_case["context"]
                }
                
                async with self.session.post(
                    f"{BACKEND_URL}/generate-plan",
                    json=payload,
                    headers={"Content-Type": "application/json"}
                ) as response:
                    response_time = time.time() - start_time
                    data = await response.json()
                    
                    # Check response structure
                    success = (
                        response.status == 200 and
                        "success" in data and
                        data.get("success") is True and
                        "plan" in data and
                        data["plan"] is not None
                    )
                    
                    if success and data["plan"]:
                        plan = data["plan"]
                        # Validate plan structure
                        required_fields = ["task_id", "command", "confidence", "steps"]
                        plan_valid = all(field in plan for field in required_fields)
                        
                        if plan_valid:
                            steps_valid = (
                                isinstance(plan["steps"], list) and
                                len(plan["steps"]) > 0 and
                                all("id" in step and "action" in step for step in plan["steps"])
                            )
                            success = success and steps_valid
                    
                    details = f"Status: {response.status}"
                    if success:
                        plan = data["plan"]
                        details += f", Steps: {len(plan['steps'])}, Confidence: {plan.get('confidence', 'N/A')}"
                    elif "error" in data:
                        details += f", Error: {data['error']}"
                    
                    self.log_result(
                        f"Generate Plan Test {i+1}",
                        success,
                        response_time,
                        details
                    )
                    
            except Exception as e:
                self.log_result(
                    f"Generate Plan Test {i+1}",
                    False,
                    time.time() - start_time,
                    f"Error: {str(e)}"
                )
    
    async def test_screenshot_analysis_endpoint(self):
        """Test screenshot analysis - CRITICAL ENDPOINT"""
        print("\n📸 Testing Screenshot Analysis (CRITICAL)...")
        
        # Create a simple test image (1x1 pixel PNG in base64)
        test_image_base64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="
        
        test_cases = [
            {
                "screenshot_base64": test_image_base64,
                "task_context": "Find the Send button in WhatsApp chat",
                "target_element": "Send button"
            },
            {
                "screenshot_base64": test_image_base64,
                "task_context": "Navigate to Settings",
                "target_element": "Settings icon"
            }
        ]
        
        for i, test_case in enumerate(test_cases):
            start_time = time.time()
            try:
                async with self.session.post(
                    f"{BACKEND_URL}/analyze-screenshot",
                    json=test_case,
                    headers={"Content-Type": "application/json"}
                ) as response:
                    response_time = time.time() - start_time
                    
                    if response.status == 200:
                        data = await response.json()
                        
                        # Check response structure
                        required_fields = ["elements_found", "confidence"]
                        success = all(field in data for field in required_fields)
                        
                        details = f"Status: {response.status}, Confidence: {data.get('confidence', 'N/A')}"
                        if "elements_found" in data:
                            details += f", Elements: {len(data['elements_found'])}"
                    else:
                        success = False
                        error_text = await response.text()
                        details = f"Status: {response.status}, Error: {error_text[:100]}"
                    
                    self.log_result(
                        f"Screenshot Analysis Test {i+1}",
                        success,
                        response_time,
                        details
                    )
                    
            except Exception as e:
                self.log_result(
                    f"Screenshot Analysis Test {i+1}",
                    False,
                    time.time() - start_time,
                    f"Error: {str(e)}"
                )
    
    async def test_task_history_endpoints(self):
        """Test task history management"""
        print("\n📋 Testing Task History...")
        
        # Test GET task history
        start_time = time.time()
        try:
            async with self.session.get(f"{BACKEND_URL}/task-history?limit=10") as response:
                response_time = time.time() - start_time
                
                success = response.status == 200
                if success:
                    data = await response.json()
                    success = isinstance(data, list)
                    details = f"Status: {response.status}, Items: {len(data)}"
                else:
                    error_text = await response.text()
                    details = f"Status: {response.status}, Error: {error_text[:100]}"
                
                self.log_result(
                    "Get Task History",
                    success,
                    response_time,
                    details
                )
        except Exception as e:
            self.log_result("Get Task History", False, time.time() - start_time, f"Error: {str(e)}")
        
        # Test POST task history
        start_time = time.time()
        try:
            task_data = {
                "id": str(uuid.uuid4()),
                "task_id": str(uuid.uuid4()),
                "command": "Test automation command",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "status": "success",
                "success_rate": 0.95,
                "lessons_learned": "Test execution completed successfully"
            }
            
            async with self.session.post(
                f"{BACKEND_URL}/task-history",
                json=task_data,
                headers={"Content-Type": "application/json"}
            ) as response:
                response_time = time.time() - start_time
                
                success = response.status == 200
                if success:
                    data = await response.json()
                    success = data.get("success") is True
                    details = f"Status: {response.status}, Task ID: {data.get('task_id', 'N/A')}"
                else:
                    error_text = await response.text()
                    details = f"Status: {response.status}, Error: {error_text[:100]}"
                
                self.log_result(
                    "Save Task History",
                    success,
                    response_time,
                    details
                )
        except Exception as e:
            self.log_result("Save Task History", False, time.time() - start_time, f"Error: {str(e)}")
    
    async def test_macrodroid_webhook(self):
        """Test MacroDroid webhook integration"""
        print("\n🔗 Testing MacroDroid Webhook...")
        
        test_payloads = [
            {
                "type": "step_completed",
                "task_id": "test-123",
                "step_id": 1,
                "status": "success"
            },
            {
                "type": "step_failed",
                "task_id": "test-456",
                "step_id": 2,
                "status": "failed",
                "error": "Element not found"
            },
            {
                "type": "device_state_update",
                "device_state": {
                    "cpu_usage": 45.2,
                    "battery_level": 78,
                    "charging": False,
                    "network_connected": True,
                    "network_type": "WiFi",
                    "network_speed": "Fast",
                    "available_memory_mb": 2048,
                    "total_memory_mb": 4096,
                    "memory_usage_percent": 50.0,
                    "screen_on": True,
                    "timestamp": datetime.now(timezone.utc).isoformat()
                }
            }
        ]
        
        for i, payload in enumerate(test_payloads):
            start_time = time.time()
            try:
                async with self.session.post(
                    f"{BACKEND_URL}/webhook/macrodroid",
                    json=payload,
                    headers={"Content-Type": "application/json"}
                ) as response:
                    response_time = time.time() - start_time
                    
                    success = response.status == 200
                    if success:
                        data = await response.json()
                        success = "status" in data and data["status"] == "received"
                        details = f"Status: {response.status}, Response: {data.get('status', 'N/A')}"
                    else:
                        error_text = await response.text()
                        details = f"Status: {response.status}, Error: {error_text[:100]}"
                    
                    self.log_result(
                        f"MacroDroid Webhook Test {i+1} ({payload['type']})",
                        success,
                        response_time,
                        details
                    )
                    
            except Exception as e:
                self.log_result(
                    f"MacroDroid Webhook Test {i+1}",
                    False,
                    time.time() - start_time,
                    f"Error: {str(e)}"
                )
    
    async def test_performance_metrics_endpoint(self):
        """Test performance metrics endpoint"""
        print("\n📊 Testing Performance Metrics...")
        
        start_time = time.time()
        try:
            async with self.session.get(f"{BACKEND_URL}/performance-metrics") as response:
                response_time = time.time() - start_time
                
                success = response.status == 200
                if success:
                    data = await response.json()
                    success = isinstance(data, list)
                    details = f"Status: {response.status}, Metrics: {len(data)}"
                else:
                    error_text = await response.text()
                    details = f"Status: {response.status}, Error: {error_text[:100]}"
                
                self.log_result(
                    "Performance Metrics",
                    success,
                    response_time,
                    details
                )
        except Exception as e:
            self.log_result("Performance Metrics", False, time.time() - start_time, f"Error: {str(e)}")
    
    async def test_learning_patterns_endpoint(self):
        """Test learning patterns endpoint"""
        print("\n🧠 Testing Learning Patterns...")
        
        start_time = time.time()
        try:
            async with self.session.get(f"{BACKEND_URL}/learning-patterns") as response:
                response_time = time.time() - start_time
                
                success = response.status == 200
                if success:
                    data = await response.json()
                    success = isinstance(data, list)
                    details = f"Status: {response.status}, Patterns: {len(data)}"
                else:
                    error_text = await response.text()
                    details = f"Status: {response.status}, Error: {error_text[:100]}"
                
                self.log_result(
                    "Learning Patterns",
                    success,
                    response_time,
                    details
                )
        except Exception as e:
            self.log_result("Learning Patterns", False, time.time() - start_time, f"Error: {str(e)}")
    
    async def test_websocket_connection(self):
        """Test WebSocket connection"""
        print("\n🔌 Testing WebSocket Connection...")
        
        start_time = time.time()
        try:
            import websockets
            
            ws_url = BACKEND_URL.replace("https://", "wss://").replace("http://", "ws://") + "/ws/device-state"
            
            async with websockets.connect(ws_url) as websocket:
                # Send a test message
                await websocket.send("test connection")
                
                # Wait for response with timeout
                response = await asyncio.wait_for(websocket.recv(), timeout=5.0)
                response_time = time.time() - start_time
                
                success = True
                details = f"Connected successfully, Response: {response[:50]}"
                
                self.log_result(
                    "WebSocket Connection",
                    success,
                    response_time,
                    details
                )
                
        except ImportError:
            self.log_result(
                "WebSocket Connection",
                False,
                time.time() - start_time,
                "websockets library not available - skipping test"
            )
        except Exception as e:
            self.log_result(
                "WebSocket Connection",
                False,
                time.time() - start_time,
                f"Error: {str(e)}"
            )
    
    def print_summary(self):
        """Print test summary"""
        print("\n" + "="*60)
        print("🎯 ANDROID AUTOPILOT BACKEND TEST SUMMARY")
        print("="*60)
        
        total_tests = len(self.test_results)
        passed_tests = sum(1 for result in self.test_results if result["success"])
        failed_tests = total_tests - passed_tests
        
        print(f"Total Tests: {total_tests}")
        print(f"✅ Passed: {passed_tests}")
        print(f"❌ Failed: {failed_tests}")
        print(f"Success Rate: {(passed_tests/total_tests)*100:.1f}%")
        
        if failed_tests > 0:
            print(f"\n❌ FAILED TESTS:")
            for result in self.test_results:
                if not result["success"]:
                    print(f"  • {result['test']}: {result['details']}")
        
        # Critical endpoints analysis
        critical_endpoints = [
            "Generate Plan Test",
            "Screenshot Analysis Test",
            "Root Endpoint",
            "Health Check"
        ]
        
        critical_failures = []
        for result in self.test_results:
            if not result["success"]:
                for critical in critical_endpoints:
                    if critical in result["test"]:
                        critical_failures.append(result["test"])
        
        if critical_failures:
            print(f"\n🚨 CRITICAL FAILURES:")
            for failure in critical_failures:
                print(f"  • {failure}")
        
        print("\n" + "="*60)

async def main():
    """Run all backend tests"""
    print("🚀 Starting Android Autopilot Backend API Tests...")
    print(f"🌐 Testing Backend URL: {BACKEND_URL}")
    
    async with AndroidAutopilotTester() as tester:
        # Run all tests
        await tester.test_health_endpoints()
        await tester.test_generate_plan_endpoint()
        await tester.test_screenshot_analysis_endpoint()
        await tester.test_task_history_endpoints()
        await tester.test_macrodroid_webhook()
        await tester.test_performance_metrics_endpoint()
        await tester.test_learning_patterns_endpoint()
        await tester.test_websocket_connection()
        
        # Print summary
        tester.print_summary()

if __name__ == "__main__":
    asyncio.run(main())