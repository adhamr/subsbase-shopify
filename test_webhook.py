#!/usr/bin/env python3
"""
Test script for Subbase-Shopify webhook service
This script simulates Subbase webhook calls to test the service functionality
"""

import json
import requests
import hashlib
import hmac
import time
import os
from typing import Dict, Any
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class WebhookTester:
    """Test class for webhook service"""
    
    def __init__(self, webhook_url: str, webhook_secret: str):
        self.webhook_url = webhook_url
        self.webhook_secret = webhook_secret.encode('utf-8')
    
    def generate_signature(self, payload: str) -> str:
        """Generate webhook signature for testing"""
        signature = hmac.new(
            self.webhook_secret,
            payload.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
        return f"sha256={signature}"
    
    def send_webhook(self, payload: Dict[str, Any]) -> requests.Response:
        """Send test webhook to service"""
        payload_str = json.dumps(payload, separators=(',', ':'))
        signature = self.generate_signature(payload_str)
        
        headers = {
            'Content-Type': 'application/json',
            'X-Subbase-Signature': signature
        }
        
        response = requests.post(
            self.webhook_url,
            data=payload_str,
            headers=headers,
            timeout=30
        )
        
        return response
    
    def test_health_check(self) -> bool:
        """Test health check endpoint"""
        try:
            health_url = self.webhook_url.replace('/webhook/subbase', '/health')
            response = requests.get(health_url, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Health check passed: {data.get('status')}")
                return True
            else:
                print(f"❌ Health check failed: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ Health check error: {e}")
            return False
    
    def test_subscription_created(self) -> bool:
        """Test subscription.created webhook"""
        payload = {
            "event_type": "subscription.created",
            "data": {
                "customer_id": "cust_test_123",
                "customer_email": "test@example.com",
                "customer_first_name": "John",
                "customer_last_name": "Doe",
                "customer_phone": "+1234567890",
                "subscription_id": "sub_test_456",
                "amount": 29.99,
                "currency": "USD",
                "product_name": "Premium Plan",
                "product_id": "prod_789",
                "plan_id": "plan_premium",
                "plan_name": "Premium Monthly",
                "billing_address": "123 Test St",
                "billing_city": "Test City",
                "billing_state": "CA",
                "billing_country": "US",
                "billing_zip": "12345"
            },
            "timestamp": int(time.time())
        }
        
        try:
            response = self.send_webhook(payload)
            
            if response.status_code == 202:
                data = response.json()
                print(f"✅ Subscription created test passed: {data.get('message')}")
                return True
            else:
                print(f"❌ Subscription created test failed: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Subscription created test error: {e}")
            return False
    
    def test_payment_succeeded(self) -> bool:
        """Test payment.succeeded webhook"""
        payload = {
            "event_type": "payment.succeeded",
            "data": {
                "customer_id": "cust_test_456",
                "customer_email": "payment@example.com",
                "customer_first_name": "Jane",
                "customer_last_name": "Smith",
                "subscription_id": "sub_test_789",
                "amount": 49.99,
                "currency": "USD",
                "product_name": "Enterprise Plan",
                "product_id": "prod_enterprise",
                "plan_id": "plan_enterprise",
                "plan_name": "Enterprise Monthly",
                "payment_id": "pay_test_123",
                "invoice_id": "inv_test_456"
            },
            "timestamp": int(time.time())
        }
        
        try:
            response = self.send_webhook(payload)
            
            if response.status_code == 202:
                data = response.json()
                print(f"✅ Payment succeeded test passed: {data.get('message')}")
                return True
            else:
                print(f"❌ Payment succeeded test failed: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Payment succeeded test error: {e}")
            return False
    
    def test_invalid_signature(self) -> bool:
        """Test invalid signature handling"""
        payload = {
            "event_type": "subscription.created",
            "data": {
                "customer_id": "cust_invalid",
                "customer_email": "invalid@example.com"
            },
            "timestamp": int(time.time())
        }
        
        try:
            payload_str = json.dumps(payload, separators=(',', ':'))
            
            headers = {
                'Content-Type': 'application/json',
                'X-Subbase-Signature': 'sha256=invalid_signature'
            }
            
            response = requests.post(
                self.webhook_url,
                data=payload_str,
                headers=headers,
                timeout=30
            )
            
            if response.status_code == 401:
                print("✅ Invalid signature test passed: Correctly rejected")
                return True
            else:
                print(f"❌ Invalid signature test failed: Expected 401, got {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ Invalid signature test error: {e}")
            return False
    
    def test_invalid_json(self) -> bool:
        """Test invalid JSON handling"""
        try:
            invalid_payload = "{ invalid json }"
            signature = self.generate_signature(invalid_payload)
            
            headers = {
                'Content-Type': 'application/json',
                'X-Subbase-Signature': signature
            }
            
            response = requests.post(
                self.webhook_url,
                data=invalid_payload,
                headers=headers,
                timeout=30
            )
            
            if response.status_code == 400:
                print("✅ Invalid JSON test passed: Correctly rejected")
                return True
            else:
                print(f"❌ Invalid JSON test failed: Expected 400, got {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ Invalid JSON test error: {e}")
            return False
    
    def test_unsupported_event(self) -> bool:
        """Test unsupported event type handling"""
        payload = {
            "event_type": "unsupported.event",
            "data": {
                "customer_id": "cust_test",
                "some_data": "value"
            },
            "timestamp": int(time.time())
        }
        
        try:
            response = self.send_webhook(payload)
            
            if response.status_code == 400:
                print("✅ Unsupported event test passed: Correctly rejected")
                return True
            else:
                print(f"❌ Unsupported event test failed: Expected 400, got {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ Unsupported event test error: {e}")
            return False
    
    def run_all_tests(self) -> Dict[str, bool]:
        """Run all tests and return results"""
        print("🚀 Starting webhook service tests...\n")
        
        tests = {
            "health_check": self.test_health_check,
            "subscription_created": self.test_subscription_created,
            "payment_succeeded": self.test_payment_succeeded,
            "invalid_signature": self.test_invalid_signature,
            "invalid_json": self.test_invalid_json,
            "unsupported_event": self.test_unsupported_event
        }
        
        results = {}
        
        for test_name, test_func in tests.items():
            print(f"\n🧪 Running {test_name} test...")
            results[test_name] = test_func()
            time.sleep(1)  # Brief pause between tests
        
        # Summary
        print("\n" + "="*50)
        print("📊 TEST RESULTS SUMMARY")
        print("="*50)
        
        passed = sum(results.values())
        total = len(results)
        
        for test_name, result in results.items():
            status = "✅ PASS" if result else "❌ FAIL"
            print(f"{test_name:<20} {status}")
        
        print(f"\nOverall: {passed}/{total} tests passed")
        
        if passed == total:
            print("🎉 All tests passed! Webhook service is working correctly.")
        else:
            print("⚠️  Some tests failed. Please check the service configuration.")
        
        return results

def main():
    """Main test function"""
    import os
    
    # Configuration
    webhook_url = os.getenv('WEBHOOK_URL', 'http://localhost:5000/webhook/subbase')
    webhook_secret = os.getenv('SUBBASE_WEBHOOK_SECRET', 'test_secret_key')
    
    print(f"Testing webhook service at: {webhook_url}")
    print(f"Using webhook secret: {'*' * len(webhook_secret)}")
    
    # Create tester and run tests
    tester = WebhookTester(webhook_url, webhook_secret)
    results = tester.run_all_tests()
    
    # Exit with appropriate code
    if all(results.values()):
        exit(0)
    else:
        exit(1)

if __name__ == "__main__":
    main()