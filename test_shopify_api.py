# test_shopify_api.py
import os
import shopify
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()

# Get Shopify credentials from environment
shop_domain = os.getenv('SHOPIFY_SHOP_DOMAIN')
access_token = os.getenv('SHOPIFY_ACCESS_TOKEN')

print("🛍️ Testing Shopify API Connection...\n")

try:
    # Initialize Shopify session
    if not shop_domain or not access_token:
        raise ValueError("Missing Shopify credentials in environment variables")
    
    # Set up Shopify session
    shopify.ShopifyResource.set_site(f"https://{access_token}@{shop_domain}")
    
    print("1. Testing shop information retrieval...")
    shop = shopify.Shop.current()
    print(f"   ✅ Connected to shop: {shop.name}")
    print(f"   📧 Shop email: {shop.email}")
    print(f"   🌍 Shop domain: {shop.domain}")
    print(f"   💰 Currency: {shop.currency}")
    
    print("\n2. Testing product retrieval...")
    products = shopify.Product.find(limit=5)
    print(f"   📦 Found {len(products)} products (showing first 5)")
    for product in products:
        print(f"      - {product.title} (ID: {product.id})")
    
    print("\n3. Testing customer retrieval...")
    customers = shopify.Customer.find(limit=3)
    print(f"   👥 Found {len(customers)} customers (showing first 3)")
    for customer in customers:
        print(f"      - {customer.first_name} {customer.last_name} ({customer.email})")
    
    print("\n4. Testing order retrieval...")
    orders = shopify.Order.find(limit=3, status='any')
    print(f"   📋 Found {len(orders)} orders (showing first 3)")
    for order in orders:
        print(f"      - Order #{order.order_number} - {order.financial_status} - ${order.total_price}")
    
    print("\n5. Testing webhook endpoints...")
    webhooks = shopify.Webhook.find()
    print(f"   🔗 Found {len(webhooks)} configured webhooks")
    for webhook in webhooks:
        print(f"      - {webhook.topic} -> {webhook.address}")
    
    print("\n🎉 All Shopify API tests completed successfully!")
    print("\n📋 Summary:")
    print(f"   - Shop: {shop.name}")
    print(f"   - Products available: {len(products)}")
    print(f"   - Customers available: {len(customers)}")
    print(f"   - Orders available: {len(orders)}")
    print(f"   - Webhooks configured: {len(webhooks)}")
    
except Exception as e:
    print(f"❌ Shopify API test failed: {e}")
    import traceback
    traceback.print_exc()