# test_error_handling.py
import requests
import json
import time

def test_error_handling():
    """Test various error scenarios for the webhook service"""
    base_url = "http://localhost:5000"
    
    print("Testing Error Handling and Edge Cases...\n")
    
    # Test 1: Invalid JSON payload
    print("1. Testing invalid JSON payload...")
    try:
        response = requests.post(
            f"{base_url}/webhook/subbase",
            data="{invalid json}",
            headers={"Content-Type": "application/json"},
            timeout=5
        )
        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.text[:100]}...")
    except Exception as e:
        print(f"   X Error: {e}")
    
    # Test 2: Missing required headers
    print("\n2. Testing missing content-type header...")
    try:
        response = requests.post(
            f"{base_url}/webhook/subbase",
            data=json.dumps({"event_type": "test"}),
            timeout=5
        )
        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.text[:100]}...")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # Test 3: Empty payload
    print("\n3. Testing empty payload...")
    try:
        response = requests.post(
            f"{base_url}/webhook/subbase",
            json={},
            timeout=5
        )
        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.text[:100]}...")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # Test 4: Unsupported event type
    print("\n4. Testing unsupported event type...")
    try:
        payload = {
            "event_type": "unsupported.event",
            "timestamp": "2024-01-15T10:30:00Z",
            "data": {"test": "data"}
        }
        response = requests.post(
            f"{base_url}/webhook/subbase",
            json=payload,
            timeout=5
        )
        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.text[:100]}...")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # Test 5: Large payload
    print("\n5. Testing large payload...")
    try:
        large_data = {"large_field": "x" * 10000}  # 10KB of data
        payload = {
            "event_type": "subscription.activated",
            "timestamp": "2024-01-15T10:30:00Z",
            "data": large_data
        }
        response = requests.post(
            f"{base_url}/webhook/subbase",
            json=payload,
            timeout=10
        )
        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.text[:100]}...")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # Test 6: Connection timeout simulation
    print("\n6. Testing connection timeout...")
    try:
        response = requests.get(
            f"{base_url}/health",
            timeout=0.001  # Very short timeout
        )
        print(f"   Status: {response.status_code}")
    except requests.exceptions.Timeout:
        print("   ✅ Timeout handled correctly")
    except Exception as e:
        print(f"   ❌ Unexpected error: {e}")
    
    # Test 7: Invalid endpoint
    print("\n7. Testing invalid endpoint...")
    try:
        response = requests.post(
            f"{base_url}/invalid/endpoint",
            json={"test": "data"},
            timeout=5
        )
        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.text[:100]}...")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    print("\n🎉 Error handling testing completed!")

if __name__ == "__main__":
    import sys
    try:
        test_error_handling()
        print("\n✓ Error handling tests completed")
        sys.exit(0)
    except Exception as e:
        print(f"\nX Error handling tests failed: {e}")
        sys.exit(1)