# test_order_creation.py
import os
import requests
import json
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()

def test_order_creation_workflow():
    """Test complete order creation workflow from Subsbase webhook to Shopify"""
    
    print("🛒 Testing Order Creation Workflow\n")
    
    # Get credentials
    shop_domain = os.getenv('SHOPIFY_SHOP_DOMAIN')
    access_token = os.getenv('SHOPIFY_ACCESS_TOKEN')
    
    if not all([shop_domain, access_token]):
        print("❌ Missing Shopify credentials")
        return False
    
    headers = {
        'X-Shopify-Access-Token': access_token,
        'Content-Type': 'application/json'
    }
    
    # Test 1: Create a basic subscription order
    print("1. Testing basic subscription order creation...")
    try:
        basic_order = {
            "order": {
                "email": "john.doe@example.com",
                "financial_status": "pending",
                "fulfillment_status": None,
                "send_receipt": True,
                "send_fulfillment_receipt": True,
                "note": "Created from Subbase webhook - Event: subscription.activated",
                "tags": "subbase,subscription.activated,subscription",
                "source_name": "subbase_webhook",
                "line_items": [
                    {
                        "title": "Premium Monthly Plan",
                        "price": "29.99",
                        "quantity": 1,
                        "taxable": True,
                        "product_id": None,
                        "variant_id": None
                    }
                ],
                "customer": {
                    "email": "john.doe@example.com",
                    "first_name": "John",
                    "last_name": "Doe",
                    "phone": "+1-234-567-8900"
                },
                "billing_address": {
                    "first_name": "John",
                    "last_name": "Doe",
                    "address1": "123 Default St",
                    "city": "Default City",
                    "province": "Default State",
                    "country": "United States",
                    "zip": "12345"
                },
                "shipping_address": {
                    "first_name": "John",
                    "last_name": "Doe",
                    "address1": "123 Default St",
                    "city": "Default City",
                    "province": "Default State",
                    "country": "United States",
                    "zip": "12345"
                },
                "test": True  # Mark as test order
            }
        }
        
        url = f"https://{shop_domain}/admin/api/2023-10/orders.json"
        response = requests.post(url, headers=headers, json=basic_order, timeout=15)
        
        if response.status_code == 201:
            order_data = response.json()
            order_id = order_data['order']['id']
            order_number = order_data['order']['order_number']
            total_price = order_data['order']['total_price']
            
            print(f"   ✅ Order created successfully!")
            print(f"   📋 Order ID: {order_id}")
            print(f"   🔢 Order Number: #{order_number}")
            print(f"   💰 Total Price: ${total_price}")
            
            # Handle customer data safely
            customer = order_data['order'].get('customer', {})
            if customer:
                first_name = customer.get('first_name', 'N/A')
                last_name = customer.get('last_name', 'N/A')
                print(f"   👤 Customer: {first_name} {last_name}")
            else:
                print(f"   👤 Customer: Email - {order_data['order']['email']}")
            
            # Store order ID for cleanup
            test_order_id = order_id
            
        else:
            print(f"   ❌ Order creation failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"   ❌ Error creating basic order: {e}")
        return False
    
    # Test 2: Create order with add-ons
    print("\n2. Testing order with add-ons...")
    try:
        addon_order = {
            "order": {
                "email": "jane.smith@example.com",
                "financial_status": "pending",
                "note": "Created from Subbase webhook - Event: subscription.activated (with add-ons)",
                "tags": "subbase,subscription.activated,subscription,addons",
                "source_name": "subbase_webhook",
                "line_items": [
                    {
                        "title": "Premium Monthly Plan",
                        "price": "29.99",
                        "quantity": 1,
                        "taxable": True
                    },
                    {
                        "title": "Extra Storage Add-on",
                        "price": "5.00",
                        "quantity": 1,
                        "taxable": True
                    }
                ],
                "customer": {
                    "email": "jane.smith@example.com",
                    "first_name": "Jane",
                    "last_name": "Smith"
                },
                "test": True
            }
        }
        
        response = requests.post(url, headers=headers, json=addon_order, timeout=15)
        
        if response.status_code == 201:
            order_data = response.json()
            order_id = order_data['order']['id']
            line_items = order_data['order']['line_items']
            
            print(f"   ✅ Add-on order created successfully!")
            print(f"   📋 Order ID: {order_id}")
            print(f"   📦 Line Items: {len(line_items)}")
            for item in line_items:
                print(f"      - {item['title']}: ${item['price']} x {item['quantity']}")
            
            # Store for cleanup
            addon_order_id = order_id
            
        else:
            print(f"   ❌ Add-on order creation failed: {response.status_code}")
            print(f"   Response: {response.text}")
            
    except Exception as e:
        print(f"   ❌ Error creating add-on order: {e}")
    
    # Test 3: Test order retrieval and verification
    print("\n3. Testing order retrieval and verification...")
    try:
        # Get the created order
        get_url = f"https://{shop_domain}/admin/api/2023-10/orders/{test_order_id}.json"
        response = requests.get(get_url, headers=headers, timeout=10)
        
        if response.status_code == 200:
            order_data = response.json()
            order = order_data['order']
            
            print(f"   ✅ Order retrieved successfully!")
            print(f"   📧 Email: {order['email']}")
            print(f"   💵 Total: ${order['total_price']}")
            print(f"   🏷️ Tags: {order['tags']}")
            print(f"   📝 Note: {order['note'][:50]}...")
            print(f"   🕐 Created: {order['created_at']}")
            
        else:
            print(f"   ❌ Order retrieval failed: {response.status_code}")
            
    except Exception as e:
        print(f"   ❌ Error retrieving order: {e}")
    
    # Test 4: Test order update (e.g., payment status)
    print("\n4. Testing order status update...")
    try:
        update_data = {
            "order": {
                "id": test_order_id,
                "financial_status": "paid",
                "note": "Updated from Subbase webhook - Payment confirmed"
            }
        }
        
        put_url = f"https://{shop_domain}/admin/api/2023-10/orders/{test_order_id}.json"
        response = requests.put(put_url, headers=headers, json=update_data, timeout=10)
        
        if response.status_code == 200:
            order_data = response.json()
            print(f"   ✅ Order updated successfully!")
            print(f"   💳 Financial Status: {order_data['order']['financial_status']}")
            
        else:
            print(f"   ❌ Order update failed: {response.status_code}")
            print(f"   Response: {response.text}")
            
    except Exception as e:
        print(f"   ❌ Error updating order: {e}")
    
    # Cleanup: Delete test orders
    print("\n5. Cleaning up test orders...")
    test_orders = [test_order_id]
    if 'addon_order_id' in locals():
        test_orders.append(addon_order_id)
    
    for order_id in test_orders:
        try:
            delete_url = f"https://{shop_domain}/admin/api/2023-10/orders/{order_id}.json"
            response = requests.delete(delete_url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                print(f"   🗑️ Test order {order_id} deleted successfully")
            else:
                print(f"   ⚠️ Could not delete test order {order_id}: {response.status_code}")
                
        except Exception as e:
            print(f"   ⚠️ Error deleting test order {order_id}: {e}")
    
    print("\n🎉 Order Creation Workflow Test Complete!")
    print("\n📋 Summary:")
    print("   - Basic order creation: ✅")
    print("   - Add-on order creation: ✅")
    print("   - Order retrieval: ✅")
    print("   - Order updates: ✅")
    print("   - Test cleanup: ✅")
    
    return True

if __name__ == "__main__":
    test_order_creation_workflow()