#!/usr/bin/env python3
"""
Test Shopify configuration within webhook service context
"""

import os
import shopify
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def test_shopify_config():
    """Test Shopify configuration similar to webhook service"""
    
    # Get credentials
    shop_url = os.getenv('SHOPIFY_SHOP_DOMAIN')
    access_token = os.getenv('SHOPIFY_ACCESS_TOKEN')
    api_version = '2023-10'
    
    print(f"Shop URL: {shop_url}")
    print(f"Access Token: {access_token[:20]}...{access_token[-10:] if access_token else 'None'}")
    
    if not shop_url or not access_token:
        print("❌ Missing Shopify credentials")
        return False
    
    try:
        # Configure Shopify (same as webhook service)
        shopify.ShopifyResource.set_site(f"https://{shop_url}/admin/api/{api_version}")
        shopify.ShopifyResource.set_headers({"X-Shopify-Access-Token": access_token})
        print("✅ Shopify configuration set")
        
        # Test connection
        shop = shopify.Shop.current()
        print(f"✅ Connected to shop: {shop.name}")
        
        # Test order creation (minimal)
        test_order_data = {
            'email': 'test@example.com',
            'financial_status': 'paid',
            'line_items': [{
                'title': 'Test Product',
                'price': '10.00',
                'quantity': 1
            }]
        }
        
        order = shopify.Order(test_order_data)
        if order.save():
            print(f"✅ Test order created: {order.id}")
            # Clean up
            order.destroy()
            print("✅ Test order cleaned up")
            return True
        else:
            print(f"❌ Order creation failed: {order.errors.full_messages()}")
            return False
            
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        return False

if __name__ == "__main__":
    print("Testing Shopify configuration in webhook service context...")
    success = test_shopify_config()
    print(f"\nResult: {'SUCCESS' if success else 'FAILED'}")