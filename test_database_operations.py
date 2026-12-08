# test_database_operations.py
import os
from supabase import create_client, Client
from dotenv import load_dotenv
import json
from datetime import datetime

load_dotenv()

url = os.getenv('SUPABASE_URL')
key = os.getenv('SUPABASE_SERVICE_ROLE_KEY')

supabase: Client = create_client(url, key)

print("🧪 Testing Supabase Database Operations...\n")

try:
    # Test 1: Insert a customer
    print("1. Testing customer insertion...")
    # Use timestamp to ensure unique identifiers
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    customer_data = {
        "shopify_customer_id": f"test_customer_{timestamp}",
        "email": f"test_{timestamp}@example.com",
        "first_name": "John",
        "last_name": "Doe"
    }
    
    customer_result = supabase.table('customers').insert(customer_data).execute()
    customer_id = customer_result.data[0]['id']
    print(f"   ✅ Customer created with ID: {customer_id}")
    
    # Test 2: Insert a subscription plan
    print("\n2. Testing subscription plan insertion...")
    plan_data = {
        "name": "Test Monthly Plan",
        "description": "A test monthly subscription plan",
        "price": 29.99,
        "currency": "USD",
        "interval_type": "monthly"
    }
    
    plan_result = supabase.table('subscription_plans').insert(plan_data).execute()
    plan_id = plan_result.data[0]['id']
    print(f"   ✅ Subscription plan created with ID: {plan_id}")
    
    # Test 3: Insert a subscription
    print("\n3. Testing subscription insertion...")
    subscription_data = {
        "customer_id": customer_id,
        "plan_id": plan_id,
        "status": "active",
        "current_period_start": datetime.now().isoformat(),
        "current_period_end": "2025-02-15T00:00:00Z"
    }
    
    subscription_result = supabase.table('subscriptions').insert(subscription_data).execute()
    subscription_id = subscription_result.data[0]['id']
    print(f"   ✅ Subscription created with ID: {subscription_id}")
    
    # Test 4: Insert a payment
    print("\n4. Testing payment insertion...")
    payment_data = {
        "subscription_id": subscription_id,
        "amount": 29.99,
        "currency": "USD",
        "status": "succeeded",
        "payment_method": "credit_card"
    }
    
    payment_result = supabase.table('payments').insert(payment_data).execute()
    payment_id = payment_result.data[0]['id']
    print(f"   ✅ Payment created with ID: {payment_id}")
    
    # Test 5: Query all data
    print("\n5. Testing data retrieval...")
    customers = supabase.table('customers').select('*').execute()
    plans = supabase.table('subscription_plans').select('*').execute()
    subscriptions = supabase.table('subscriptions').select('*').execute()
    payments = supabase.table('payments').select('*').execute()
    
    print(f"   📊 Found {len(customers.data)} customers")
    print(f"   📊 Found {len(plans.data)} subscription plans")
    print(f"   📊 Found {len(subscriptions.data)} subscriptions")
    print(f"   📊 Found {len(payments.data)} payments")
    
    # Test 6: Test webhook events table
    print("\n6. Testing webhook events insertion...")
    webhook_data = {
        "event_type": "subscription_created",
        "event_data": json.dumps({"subscription_id": subscription_id, "test": True}),
        "processed": False
    }
    
    webhook_result = supabase.table('webhook_events').insert(webhook_data).execute()
    webhook_id = webhook_result.data[0]['id']
    print(f"   ✅ Webhook event created with ID: {webhook_id}")
    
    print("\n🎉 All database operations completed successfully!")
    print("\n📋 Summary:")
    print(f"   - Customer ID: {customer_id}")
    print(f"   - Plan ID: {plan_id}")
    print(f"   - Subscription ID: {subscription_id}")
    print(f"   - Payment ID: {payment_id}")
    print(f"   - Webhook Event ID: {webhook_id}")
    
except Exception as e:
    print(f"❌ Database operation failed: {e}")
    import traceback
    traceback.print_exc()