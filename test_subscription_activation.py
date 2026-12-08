#!/usr/bin/env python3
"""
Test script for Subsbase subscription activation webhook endpoint

This script tests the subscription activation webhook endpoint by sending
test subscription data and validating the response.

Usage:
    python test_subscription_activation.py

Requirements:
    - Webhook service running on localhost:5001
    - Valid API key in .env file
    - Supabase and Shopify credentials configured
"""

import os
import sys
import json
import requests
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class SubscriptionActivationTester:
    def __init__(self):
        self.base_url = "http://localhost:5001"
        self.api_key = os.getenv('SUBSBASE_API_KEY', 'test-api-key-123')
        self.webhook_url = f"{self.base_url}/webhook/subsbase/subscription-activated"
        
    def generate_test_subscription_data(self, subscription_id=None):
        """Generate test subscription activation data"""
        if not subscription_id:
            subscription_id = f"sub_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
        return {
            "subscription_id": subscription_id,
            "customer_email": "test.customer@example.com",
            "customer_name": "John Doe",
            "plan_name": "Premium Monthly Plan",
            "plan_price": 29.99,
            "currency": "USD",
            "activated_at": datetime.now().isoformat(),
            "billing_address": {
                "address1": "123 Main St",
                "city": "New York",
                "state": "NY",
                "zip": "10001",
                "country": "US",
                "phone": "+1-555-123-4567"
            },
            "metadata": {
                "source": "test_script",
                "test_run": True,
                "plan_features": ["feature1", "feature2", "feature3"]
            }
        }
    
    def send_subscription_webhook(self, subscription_data):
        """Send subscription activation webhook"""
        headers = {
            'Content-Type': 'application/json',
            'X-API-Key': self.api_key,
            'User-Agent': 'Subsbase-Test-Client/1.0'
        }
        
        try:
            print(f"🚀 Sending subscription activation webhook...")
            print(f"   Subscription ID: {subscription_data['subscription_id']}")
            print(f"   Customer: {subscription_data['customer_email']}")
            print(f"   Plan: {subscription_data['plan_name']} (${subscription_data['plan_price']})")
            
            response = requests.post(
                self.webhook_url,
                json=subscription_data,
                headers=headers,
                timeout=30
            )
            
            return {
                'status_code': response.status_code,
                'response_data': response.json() if response.content else {},
                'headers': dict(response.headers)
            }
            
        except requests.exceptions.RequestException as e:
            return {
                'error': str(e),
                'status_code': None
            }
    
    def test_valid_subscription(self):
        """Test with valid subscription data"""
        print("\n=== Test 1: Valid Subscription Activation ===")
        
        subscription_data = self.generate_test_subscription_data()
        result = self.send_subscription_webhook(subscription_data)
        
        if result.get('error'):
            print(f"❌ Request failed: {result['error']}")
            return False
        
        status_code = result['status_code']
        response_data = result['response_data']
        
        print(f"📊 Response Status: {status_code}")
        print(f"📋 Response Data: {json.dumps(response_data, indent=2)}")
        
        if status_code == 201:
            print("✅ Test passed: Subscription processed successfully")
            if 'verification_token' in response_data:
                print(f"🔐 Verification token received: {response_data['verification_token'][:20]}...")
            return True
        else:
            print(f"❌ Test failed: Expected status 201, got {status_code}")
            return False
    
    def test_duplicate_subscription(self):
        """Test duplicate subscription detection"""
        print("\n=== Test 2: Duplicate Subscription Detection ===")
        
        # Use the same subscription ID twice
        subscription_id = f"duplicate_test_{datetime.now().strftime('%H%M%S')}"
        subscription_data = self.generate_test_subscription_data(subscription_id)
        
        # First request
        print("📤 Sending first subscription...")
        result1 = self.send_subscription_webhook(subscription_data)
        
        if result1.get('error') or result1['status_code'] != 201:
            print(f"❌ First request failed: {result1}")
            return False
        
        print("✅ First subscription processed")
        
        # Second request (duplicate)
        print("📤 Sending duplicate subscription...")
        result2 = self.send_subscription_webhook(subscription_data)
        
        if result2.get('error'):
            print(f"❌ Request failed: {result2['error']}")
            return False
        
        status_code = result2['status_code']
        response_data = result2['response_data']
        
        print(f"📊 Response Status: {status_code}")
        print(f"📋 Response Data: {json.dumps(response_data, indent=2)}")
        
        if status_code == 409:
            print("✅ Test passed: Duplicate subscription detected")
            return True
        else:
            print(f"❌ Test failed: Expected status 409, got {status_code}")
            return False
    
    def test_invalid_payload(self):
        """Test with invalid payload"""
        print("\n=== Test 3: Invalid Payload Validation ===")
        
        # Missing required fields
        invalid_data = {
            "subscription_id": "invalid_test",
            "customer_email": "invalid-email",  # Invalid email
            "plan_price": -10  # Invalid price
            # Missing required fields: plan_name, currency
        }
        
        result = self.send_subscription_webhook(invalid_data)
        
        if result.get('error'):
            print(f"❌ Request failed: {result['error']}")
            return False
        
        status_code = result['status_code']
        response_data = result['response_data']
        
        print(f"📊 Response Status: {status_code}")
        print(f"📋 Response Data: {json.dumps(response_data, indent=2)}")
        
        if status_code == 400:
            print("✅ Test passed: Invalid payload rejected")
            return True
        else:
            print(f"❌ Test failed: Expected status 400, got {status_code}")
            return False
    
    def test_unauthorized_access(self):
        """Test unauthorized access"""
        print("\n=== Test 4: Unauthorized Access ===")
        
        subscription_data = self.generate_test_subscription_data()
        
        headers = {
            'Content-Type': 'application/json',
            'X-API-Key': 'invalid-api-key',  # Invalid API key
            'User-Agent': 'Subsbase-Test-Client/1.0'
        }
        
        try:
            response = requests.post(
                self.webhook_url,
                json=subscription_data,
                headers=headers,
                timeout=30
            )
            
            status_code = response.status_code
            response_data = response.json() if response.content else {}
            
            print(f"📊 Response Status: {status_code}")
            print(f"📋 Response Data: {json.dumps(response_data, indent=2)}")
            
            if status_code == 401:
                print("✅ Test passed: Unauthorized access rejected")
                return True
            else:
                print(f"❌ Test failed: Expected status 401, got {status_code}")
                return False
                
        except requests.exceptions.RequestException as e:
            print(f"❌ Request failed: {e}")
            return False
    
    def check_service_health(self):
        """Check if the webhook service is running"""
        try:
            response = requests.get(f"{self.base_url}/health", timeout=5)
            return response.status_code == 200
        except:
            return False
    
    def run_all_tests(self):
        """Run all tests"""
        print("🧪 Subsbase Subscription Activation Webhook Tests")
        print("=" * 50)
        
        # Check service health
        if not self.check_service_health():
            print("❌ Webhook service is not running on localhost:5001")
            print("   Please start the service first: python subsbase_webhook_service.py")
            return
        
        print("✅ Webhook service is running")
        
        # Run tests
        tests = [
            self.test_valid_subscription,
            self.test_duplicate_subscription,
            self.test_invalid_payload,
            self.test_unauthorized_access
        ]
        
        passed = 0
        total = len(tests)
        
        for test in tests:
            try:
                if test():
                    passed += 1
            except Exception as e:
                print(f"❌ Test failed with exception: {e}")
        
        print("\n" + "=" * 50)
        print(f"📊 Test Results: {passed}/{total} tests passed")
        
        if passed == total:
            print("🎉 All tests passed! Subscription activation webhook is working correctly.")
        else:
            print(f"⚠️  {total - passed} test(s) failed. Please check the implementation.")
        
        print("\n💡 Next steps:")
        print("   1. Configure the webhook URL in Subsbase admin panel")
        print(f"   2. Use this endpoint: {self.webhook_url}")
        print("   3. Monitor the webhook logs for production traffic")

if __name__ == '__main__':
    tester = SubscriptionActivationTester()
    tester.run_all_tests()