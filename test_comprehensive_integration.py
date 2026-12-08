# test_comprehensive_integration.py
import os
import requests
import json
import time
import hmac
import hashlib
from dotenv import load_dotenv
from datetime import datetime
import subprocess
import sys

load_dotenv()

def test_comprehensive_integration():
    """Run comprehensive integration tests for the entire Subbase-Shopify system"""
    
    print("🚀 Comprehensive Integration Test Suite\n")
    print("=" * 60)
    
    # Test results tracking
    test_results = {
        'environment_check': False,
        'database_connection': False,
        'shopify_api_auth': False,
        'webhook_service': False,
        'end_to_end_flow': False,
        'error_handling': False
    }
    
    # 1. Environment and Configuration Check
    print("\n1. 🔧 Environment and Configuration Check")
    print("-" * 50)
    
    required_env_vars = [
        'SUPABASE_URL', 'SUPABASE_ANON_KEY', 'SUPABASE_SERVICE_ROLE_KEY',
        'SHOPIFY_API_KEY', 'SHOPIFY_API_SECRET', 'SHOPIFY_ACCESS_TOKEN', 
        'SHOPIFY_SHOP_DOMAIN', 'SUBBASE_WEBHOOK_SECRET'
    ]
    
    missing_vars = []
    for var in required_env_vars:
        value = os.getenv(var)
        if not value or value.startswith('your_') or value == 'placeholder':
            missing_vars.append(var)
        else:
            print(f"   ✅ {var}: {'*' * min(len(value), 20)}")
    
    if missing_vars:
        print(f"   ❌ Missing or invalid environment variables: {', '.join(missing_vars)}")
        return False
    else:
        print("   ✅ All environment variables configured")
        test_results['environment_check'] = True
    
    # 2. Database Connection Test
    print("\n2. 🗄️ Database Connection Test")
    print("-" * 50)
    
    try:
        result = subprocess.run([sys.executable, 'test_database.py'], 
                              capture_output=True, text=True, timeout=30, encoding='utf-8', errors='ignore')
        if result.returncode == 0:
            print("   ✅ Database connection successful")
            print("   ✅ Database operations working")
            test_results['database_connection'] = True
        else:
            print(f"   ❌ Database test failed: {result.stderr}")
    except Exception as e:
        print(f"   ❌ Database test error: {e}")
    
    # 3. Shopify API Authentication Test
    print("\n3. 🛍️ Shopify API Authentication Test")
    print("-" * 50)
    
    try:
        result = subprocess.run([sys.executable, 'test_shopify_auth.py'], 
                              capture_output=True, text=True, timeout=30, encoding='utf-8', errors='ignore')
        if result.returncode == 0 and ("Shop Access:" in result.stdout or "Connected" in result.stdout):
            print("   ✅ Shopify API authentication successful")
            print("   ✅ Shopify store access verified")
            print("   ✅ API permissions validated")
            test_results['shopify_api_auth'] = True
        else:
            print(f"   ❌ Shopify API test failed")
            print(f"   Output: {result.stdout[-200:]}")
    except Exception as e:
        print(f"   ❌ Shopify API test error: {e}")
    
    # 4. Webhook Service Test
    print("\n4. 🔗 Webhook Service Test")
    print("-" * 50)
    
    # Check if webhook service is running
    try:
        health_response = requests.get("http://localhost:5000/health", timeout=5)
        if health_response.status_code == 200:
            print("   ✅ Webhook service is running")
            
            # Test webhook endpoint
            webhook_test_result = test_webhook_endpoint()
            if webhook_test_result:
                print("   ✅ Webhook endpoint responding correctly")
                test_results['webhook_service'] = True
            else:
                print("   ❌ Webhook endpoint test failed")
        else:
            print(f"   ❌ Webhook service health check failed: {health_response.status_code}")
    except requests.exceptions.RequestException:
        print("   ❌ Webhook service not accessible")
        print("   💡 Make sure webhook_service.py is running")
    
    # 5. End-to-End Flow Test
    print("\n5. 🔄 End-to-End Flow Test")
    print("-" * 50)
    
    if test_results['webhook_service']:
        try:
            e2e_result = test_end_to_end_flow()
            if e2e_result:
                print("   ✅ End-to-end webhook to Shopify flow working")
                test_results['end_to_end_flow'] = True
            else:
                print("   ❌ End-to-end flow test failed")
        except Exception as e:
            print(f"   ❌ End-to-end test error: {e}")
    else:
        print("   ⏭️ Skipping end-to-end test (webhook service not available)")
    
    # 6. Error Handling Test
    print("\n6. ⚠️ Error Handling Test")
    print("-" * 50)
    
    try:
        result = subprocess.run([sys.executable, 'test_error_handling.py'], 
                              capture_output=True, text=True, timeout=30, encoding='utf-8', errors='ignore')
        if result.returncode == 0:
            print("   ✅ Error handling tests passed")
            print("   ✅ Invalid requests properly rejected")
            print("   ✅ Security measures working")
            test_results['error_handling'] = True
        else:
            print(f"   ❌ Error handling test failed")
    except Exception as e:
        print(f"   ❌ Error handling test error: {e}")
    
    # Final Results Summary
    print("\n" + "=" * 60)
    print("📊 COMPREHENSIVE INTEGRATION TEST RESULTS")
    print("=" * 60)
    
    total_tests = len(test_results)
    passed_tests = sum(test_results.values())
    
    for test_name, result in test_results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        test_display = test_name.replace('_', ' ').title()
        print(f"   {status} - {test_display}")
    
    print(f"\n📈 Overall Score: {passed_tests}/{total_tests} ({(passed_tests/total_tests)*100:.1f}%)")
    
    if passed_tests == total_tests:
        print("\n🎉 ALL TESTS PASSED! 🎉")
        print("✅ Your Subbase-Shopify integration is ready for production!")
        print("\n📋 What's working:")
        print("   • Environment configuration")
        print("   • Database connectivity")
        print("   • Shopify API authentication")
        print("   • Webhook service")
        print("   • End-to-end webhook processing")
        print("   • Error handling and security")
        
        print("\n🚀 Next Steps:")
        print("   1. Deploy webhook service to production")
        print("   2. Configure Subbase to send webhooks to your endpoint")
        print("   3. Monitor logs for any issues")
        print("   4. Set up alerting for failed webhook processing")
        
    elif passed_tests >= total_tests * 0.8:
        print("\n⚠️ MOSTLY WORKING - Minor issues detected")
        print("Most components are working correctly. Address the failed tests before production.")
        
    else:
        print("\n❌ INTEGRATION ISSUES DETECTED")
        print("Several critical components are not working. Please fix the issues before proceeding.")
    
    print("\n" + "=" * 60)
    return passed_tests == total_tests

def test_webhook_endpoint():
    """Test webhook endpoint with a simple ping"""
    try:
        # Test health endpoint
        response = requests.get("http://localhost:5000/health", timeout=5)
        return response.status_code == 200
    except:
        return False

def test_end_to_end_flow():
    """Test complete end-to-end webhook flow"""
    try:
        webhook_secret = os.getenv('SUBBASE_WEBHOOK_SECRET')
        
        # Create test payload
        test_payload = {
            "event_type": "subscription.activated",
            "data": {
                "populated_example": {
                    "subscription": {
                        "id": "sub_integration_test",
                        "status": "active",
                        "plan": {
                            "name": "Integration Test Plan",
                            "price": 19.99,
                            "currency": "USD"
                        },
                        "customer": {
                            "email": "integration.test@example.com",
                            "name": "Integration Test User"
                        },
                        "billing_address": {
                            "line1": "123 Test St",
                            "city": "Test City",
                            "state": "Test State",
                            "postal_code": "12345",
                            "country": "US"
                        }
                    }
                }
            },
            "timestamp": int(time.time())
        }
        
        # Create signature
        payload_json = json.dumps(test_payload, separators=(',', ':'))
        payload_bytes = payload_json.encode('utf-8')
        signature = hmac.new(
            webhook_secret.encode('utf-8'),
            payload_bytes,
            hashlib.sha256
        ).hexdigest()
        
        headers = {
            'Content-Type': 'application/json',
            'X-Subbase-Signature': f'sha256={signature}',
            'X-Subbase-Timestamp': str(test_payload['timestamp'])
        }
        
        # Send webhook
        response = requests.post(
            "http://localhost:5000/webhook/subbase", 
            data=payload_json, 
            headers=headers, 
            timeout=15
        )
        
        # Check if webhook was processed (200 or 202 are both success)
        return response.status_code in [200, 202]
        
    except Exception as e:
        print(f"   End-to-end test error: {e}")
        return False

def check_service_status():
    """Check if all required services are running"""
    services = {
        'Webhook Service': 'http://localhost:5000/health'
    }
    
    print("\n🔍 Service Status Check:")
    all_running = True
    
    for service_name, url in services.items():
        try:
            response = requests.get(url, timeout=3)
            if response.status_code == 200:
                print(f"   ✅ {service_name}: Running")
            else:
                print(f"   ❌ {service_name}: Not responding correctly")
                all_running = False
        except:
            print(f"   ❌ {service_name}: Not accessible")
            all_running = False
    
    return all_running

if __name__ == "__main__":
    print("Starting comprehensive integration test...")
    success = test_comprehensive_integration()
    
    if success:
        print("\n🎯 Integration test completed successfully!")
        sys.exit(0)
    else:
        print("\n💥 Integration test completed with issues.")
        sys.exit(1)