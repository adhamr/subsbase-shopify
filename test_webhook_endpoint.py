# test_webhook_endpoint.py
import requests
import json
import os

print("🔗 Testing Webhook Endpoint...\n")

try:
    # Load the sample webhook payload
    with open('sample_webhook_payload.json', 'r') as f:
        payload_data = json.load(f)
    
    # Use the populated example from the payload
    test_payload = payload_data['populated_example']
    
    # Webhook endpoint URL
    webhook_url = 'http://localhost:5000/webhook/subbase'
    
    # Headers
    headers = {
        'Content-Type': 'application/json',
        'X-Subbase-Signature': 'test_signature_123'
    }
    
    print("1. Testing webhook endpoint with subscription.activated event...")
    print(f"   📡 Sending POST request to: {webhook_url}")
    print(f"   📦 Payload event: {test_payload['event']}")
    
    # Send the webhook request
    response = requests.post(webhook_url, json=test_payload, headers=headers, timeout=10)
    
    print(f"   📊 Response Status: {response.status_code}")
    print(f"   📄 Response Headers: {dict(response.headers)}")
    
    if response.text:
        print(f"   📝 Response Body: {response.text}")
    
    if response.status_code == 200:
        print("   ✅ Webhook processed successfully!")
    elif response.status_code == 400:
        print("   ⚠️ Bad request - check payload format")
    elif response.status_code == 401:
        print("   🔒 Unauthorized - check signature")
    elif response.status_code == 500:
        print("   ❌ Server error - check webhook service logs")
    else:
        print(f"   ❓ Unexpected status code: {response.status_code}")
    
    print("\n2. Testing health check endpoint...")
    health_response = requests.get('http://localhost:5000/health', timeout=5)
    print(f"   📊 Health Status: {health_response.status_code}")
    if health_response.text:
        print(f"   📄 Health Response: {health_response.text}")
    
    print("\n3. Testing webhook tester page...")
    tester_response = requests.get('http://localhost:5000/', timeout=5)
    print(f"   📊 Tester Page Status: {tester_response.status_code}")
    print(f"   📏 Tester Page Size: {len(tester_response.text)} characters")
    
    print("\n🎉 Webhook endpoint testing completed!")
    
except requests.exceptions.ConnectionError:
    print("❌ Connection failed - make sure webhook service is running on port 5000")
except requests.exceptions.Timeout:
    print("❌ Request timeout - webhook service may be unresponsive")
except FileNotFoundError:
    print("❌ sample_webhook_payload.json not found")
except json.JSONDecodeError as e:
    print(f"❌ JSON decode error: {e}")
except Exception as e:
    print(f"❌ Webhook test failed: {e}")
    import traceback
    traceback.print_exc()