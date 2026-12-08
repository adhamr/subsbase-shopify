# test_shopify_auth.py
import os
import requests
import json
from dotenv import load_dotenv

load_dotenv()

def test_shopify_authentication():
    """Comprehensive Shopify API authentication and connection test"""
    
    print("🛍️ Shopify API Authentication & Integration Test\n")
    
    # Get credentials from environment
    shop_domain = os.getenv('SHOPIFY_SHOP_DOMAIN')
    access_token = os.getenv('SHOPIFY_ACCESS_TOKEN')
    api_key = os.getenv('SHOPIFY_API_KEY')
    api_secret = os.getenv('SHOPIFY_API_SECRET')
    
    print("1. Checking environment configuration...")
    print(f"   Shop Domain: {shop_domain}")
    print(f"   Access Token: {'*' * 20 + access_token[-10:] if access_token else 'Not set'}")
    print(f"   API Key: {'*' * 20 + api_key[-10:] if api_key else 'Not set'}")
    print(f"   API Secret: {'*' * 20 + api_secret[-10:] if api_secret else 'Not set'}")
    
    if not all([shop_domain, access_token]):
        print("   ❌ Missing required Shopify credentials")
        return False
    
    # Test 1: Basic shop information
    print("\n2. Testing shop information access...")
    try:
        url = f"https://{shop_domain}/admin/api/2023-10/shop.json"
        headers = {
            'X-Shopify-Access-Token': access_token,
            'Content-Type': 'application/json'
        }
        
        response = requests.get(url, headers=headers, timeout=10)
        print(f"   Status Code: {response.status_code}")
        
        if response.status_code == 200:
            shop_data = response.json()
            shop = shop_data['shop']
            print(f"   ✅ Shop Name: {shop['name']}")
            print(f"   📧 Shop Email: {shop['email']}")
            print(f"   🌍 Domain: {shop['domain']}")
            print(f"   💰 Currency: {shop['currency']}")
            print(f"   📍 Country: {shop['country_name']}")
        elif response.status_code == 401:
            print("   ❌ Unauthorized - Invalid access token")
            print(f"   Response: {response.text}")
            return False
        else:
            print(f"   ❌ Error: {response.status_code} - {response.text}")
            return False
            
    except Exception as e:
        print(f"   ❌ Connection error: {e}")
        return False
    
    # Test 2: API permissions check
    print("\n3. Testing API permissions...")
    endpoints_to_test = [
        ('products', 'products.json?limit=1'),
        ('customers', 'customers.json?limit=1'),
        ('orders', 'orders.json?limit=1'),
        ('webhooks', 'webhooks.json')
    ]
    
    permissions = {}
    for endpoint_name, endpoint_path in endpoints_to_test:
        try:
            url = f"https://{shop_domain}/admin/api/2023-10/{endpoint_path}"
            response = requests.get(url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                count = len(data.get(endpoint_name, []))
                permissions[endpoint_name] = True
                print(f"   ✅ {endpoint_name.capitalize()}: Access granted ({count} items)")
            elif response.status_code == 403:
                permissions[endpoint_name] = False
                print(f"   ⚠️ {endpoint_name.capitalize()}: Access denied (insufficient permissions)")
            else:
                permissions[endpoint_name] = False
                print(f"   ❌ {endpoint_name.capitalize()}: Error {response.status_code}")
                
        except Exception as e:
            permissions[endpoint_name] = False
            print(f"   ❌ {endpoint_name.capitalize()}: Connection error - {e}")
    
    # Test 3: Order creation test (dry run)
    print("\n4. Testing order creation capability...")
    try:
        test_order = {
            "order": {
                "line_items": [
                    {
                        "title": "Test Product",
                        "price": "10.00",
                        "quantity": 1
                    }
                ],
                "customer": {
                    "first_name": "Test",
                    "last_name": "Customer",
                    "email": "test@example.com"
                },
                "financial_status": "pending",
                "test": True  # This makes it a test order
            }
        }
        
        url = f"https://{shop_domain}/admin/api/2023-10/orders.json"
        response = requests.post(url, headers=headers, json=test_order, timeout=10)
        
        if response.status_code == 201:
            order_data = response.json()
            order_id = order_data['order']['id']
            print(f"   ✅ Test order created successfully (ID: {order_id})")
            
            # Clean up test order
            delete_url = f"https://{shop_domain}/admin/api/2023-10/orders/{order_id}.json"
            delete_response = requests.delete(delete_url, headers=headers, timeout=10)
            if delete_response.status_code == 200:
                print(f"   🗑️ Test order cleaned up successfully")
            
        elif response.status_code == 403:
            print("   ⚠️ Order creation: Access denied (insufficient permissions)")
        else:
            print(f"   ❌ Order creation failed: {response.status_code} - {response.text}")
            
    except Exception as e:
        print(f"   ❌ Order creation test error: {e}")
    
    # Test 4: Webhook configuration check
    print("\n5. Checking webhook configuration...")
    try:
        url = f"https://{shop_domain}/admin/api/2023-10/webhooks.json"
        response = requests.get(url, headers=headers, timeout=10)
        
        if response.status_code == 200:
            webhooks_data = response.json()
            webhooks = webhooks_data.get('webhooks', [])
            print(f"   📡 Found {len(webhooks)} configured webhooks:")
            
            for webhook in webhooks:
                print(f"      - {webhook['topic']} -> {webhook['address']}")
                print(f"        Format: {webhook['format']}, Created: {webhook['created_at']}")
                
        else:
            print(f"   ❌ Webhook check failed: {response.status_code}")
            
    except Exception as e:
        print(f"   ❌ Webhook check error: {e}")
    
    # Summary
    print("\n🎉 Shopify Authentication Test Complete!")
    print("\n📋 Summary:")
    print(f"   - Shop Access: ✅ Connected")
    print(f"   - Products Access: {'✅' if permissions.get('products') else '❌'}")
    print(f"   - Customers Access: {'✅' if permissions.get('customers') else '❌'}")
    print(f"   - Orders Access: {'✅' if permissions.get('orders') else '❌'}")
    print(f"   - Webhooks Access: {'✅' if permissions.get('webhooks') else '❌'}")
    
    return True

if __name__ == "__main__":
    test_shopify_authentication()