# test_data_transformation.py
import json
import sys
import os
from datetime import datetime

# Add the current directory to Python path to import our modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from webhook_service import SubbasePayloadParser, ShopifyOrderTransformer

print("🔄 Testing Data Transformation Pipeline...\n")

try:
    # Load the sample webhook payload
    with open('sample_webhook_payload.json', 'r') as f:
        payload_data = json.load(f)
    
    # Use the populated example from the payload
    test_payload = payload_data['data']['populated_example']
    
    print("1. Testing Subbase payload parsing...")
    parser = SubbasePayloadParser()
    parsed_data = parser.parse_payload(payload_data)
    
    if parsed_data:
        print("   ✅ Payload parsed successfully!")
        print(f"   📦 Event Type: {parsed_data.get('event_type')}")
        print(f"   👤 Customer: {parsed_data.get('customer_email')}")
        print(f"   💰 Amount: {parsed_data.get('amount')} {parsed_data.get('currency')}")
        print(f"   📋 Plan: {parsed_data.get('plan_name')}")
    else:
        print("   ❌ Failed to parse payload")
        sys.exit(1)
    
    print("\n2. Testing Shopify order transformation...")
    transformer = ShopifyOrderTransformer()
    
    # Transform the parsed data to Shopify order format
    shopify_order = transformer.transform_to_shopify_order(parsed_data)
    
    if shopify_order:
        print("   ✅ Order transformation successful!")
        
        # Validate order structure
        order_data = shopify_order.get('order', {})
        print(f"   📧 Customer Email: {order_data.get('email')}")
        print(f"   💵 Total Price: {order_data.get('total_price')}")
        print(f"   🏷️ Tags: {order_data.get('tags')}")
        print(f"   📦 Line Items: {len(order_data.get('line_items', []))}")
        
        # Check line items
        line_items = order_data.get('line_items', [])
        if line_items:
            for i, item in enumerate(line_items):
                print(f"      Item {i+1}: {item.get('title')} - ${item.get('price')} x {item.get('quantity')}")
        
        # Check customer data
        customer = order_data.get('customer', {})
        if customer:
            print(f"   👤 Customer Name: {customer.get('first_name')} {customer.get('last_name')}")
            print(f"   📞 Customer Phone: {customer.get('phone')}")
        
        # Check billing address
        billing = order_data.get('billing_address', {})
        if billing:
            print(f"   🏠 Billing: {billing.get('address1')}, {billing.get('city')}, {billing.get('province')}")
        
    else:
        print("   ❌ Failed to transform order")
        sys.exit(1)
    
    print("\n3. Testing order validation...")
    
    # Validate required fields
    required_fields = ['email', 'line_items', 'total_price', 'currency']
    missing_fields = []
    
    for field in required_fields:
        if not order_data.get(field):
            missing_fields.append(field)
    
    if missing_fields:
        print(f"   ⚠️ Missing required fields: {missing_fields}")
    else:
        print("   ✅ All required fields present")
    
    # Validate line items structure
    line_items = order_data.get('line_items', [])
    if line_items:
        for i, item in enumerate(line_items):
            item_required = ['title', 'quantity', 'price']
            item_missing = [f for f in item_required if not item.get(f)]
            if item_missing:
                print(f"   ⚠️ Line item {i+1} missing: {item_missing}")
            else:
                print(f"   ✅ Line item {i+1} valid")
    
    print("\n4. Testing error handling...")
    
    # Test with invalid payload
    invalid_payload = {'invalid': 'data'}
    parsed_invalid = parser.parse_payload(invalid_payload)
    
    if not parsed_invalid:
        print("   ✅ Invalid payload correctly rejected")
    else:
        print("   ⚠️ Invalid payload was accepted (unexpected)")
    
    # Test with empty payload
    empty_parsed = parser.parse_payload({})
    if not empty_parsed:
        print("   ✅ Empty payload correctly rejected")
    else:
        print("   ⚠️ Empty payload was accepted (unexpected)")
    
    print("\n5. Testing data type conversions...")
    
    # Check numeric conversions
    total_price = order_data.get('total_price')
    if isinstance(total_price, (int, float, str)):
        try:
            float(total_price)
            print("   ✅ Total price is numeric")
        except (ValueError, TypeError):
            print("   ❌ Total price is not numeric")
    
    # Check quantity conversions
    for i, item in enumerate(line_items):
        quantity = item.get('quantity')
        if isinstance(quantity, (int, str)):
            try:
                int(quantity)
                print(f"   ✅ Line item {i+1} quantity is numeric")
            except (ValueError, TypeError):
                print(f"   ❌ Line item {i+1} quantity is not numeric")
    
    print("\n🎉 Data transformation testing completed successfully!")
    
    print("\n📋 Summary:")
    print(f"   - Event Type: {parsed_data.get('event_type')}")
    print(f"   - Customer: {parsed_data.get('customer_email')}")
    print(f"   - Order Total: ${order_data.get('total_price')} {order_data.get('currency')}")
    print(f"   - Line Items: {len(line_items)}")
    print(f"   - Required Fields: {'✅ Complete' if not missing_fields else '⚠️ Missing: ' + ', '.join(missing_fields)}")
    
    # Output the transformed order for inspection
    print("\n📄 Transformed Shopify Order (first 500 chars):")
    order_json = json.dumps(shopify_order, indent=2)
    print(order_json[:500] + ('...' if len(order_json) > 500 else ''))
    
except FileNotFoundError:
    print("❌ sample_webhook_payload.json not found")
except json.JSONDecodeError as e:
    print(f"❌ JSON decode error: {e}")
except ImportError as e:
    print(f"❌ Import error: {e}")
    print("   Make sure webhook_service.py is in the same directory")
except Exception as e:
    print(f"❌ Data transformation test failed: {e}")
    import traceback
    traceback.print_exc()