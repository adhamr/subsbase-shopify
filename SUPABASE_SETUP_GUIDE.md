# Supabase Setup Guide for Shopify Integration

This guide walks you through setting up Supabase for your subscription management and webhook integration with Shopify.

## Table of Contents

1. [Account Creation](#1-account-creation)
2. [Project Setup](#2-project-setup)
3. [Database Configuration](#3-database-configuration)
4. [Authentication Setup](#4-authentication-setup)
5. [Webhook Configuration](#5-webhook-configuration)
6. [API Keys and Security](#6-api-keys-and-security)
7. [Testing the Integration](#7-testing-the-integration)
8. [Troubleshooting](#8-troubleshooting)

---

## 1. Account Creation

### Step 1: Sign Up for Supabase

1. **Visit:** [https://supabase.com](https://supabase.com)
2. **Click:** "Start your project" or "Sign Up"
3. **Choose sign-up method:**
   - GitHub (recommended for developers)
   - Google
   - Email/Password

### Step 2: Verify Your Account

1. **Check your email** for verification link
2. **Click the verification link**
3. **Complete your profile** if prompted

---

## 2. Project Setup

### Step 1: Create a New Project

1. **Go to:** [Supabase Dashboard](https://app.supabase.com)
2. **Click:** "New Project"
3. **Fill in project details:**
   - **Name:** `Shopify Subscription Manager`
   - **Database Password:** Create a strong password (save this!)
   - **Region:** Choose closest to your users
   - **Pricing Plan:** Start with "Free" for development

4. **Click:** "Create new project"
5. **Wait 2-3 minutes** for project initialization

### Step 2: Access Your Project

1. **Note your project details:**
   - **Project URL:** `https://your-project-id.supabase.co`
   - **Project ID:** Found in project settings
   - **API URL:** `https://your-project-id.supabase.co/rest/v1`

---

## 3. Database Configuration

### Step 1: Create Subscription Tables

1. **Go to:** Database → SQL Editor
2. **Create the following tables:**

```sql
-- Customers table
CREATE TABLE customers (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    shopify_customer_id VARCHAR(255),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Subscription plans table
CREATE TABLE subscription_plans (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    price DECIMAL(10,2) NOT NULL,
    currency VARCHAR(3) DEFAULT 'USD',
    interval_type VARCHAR(20) NOT NULL, -- 'monthly', 'yearly', etc.
    interval_count INTEGER DEFAULT 1,
    shopify_product_id VARCHAR(255),
    shopify_variant_id VARCHAR(255),
    active BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Subscriptions table
CREATE TABLE subscriptions (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    customer_id UUID REFERENCES customers(id) ON DELETE CASCADE,
    plan_id UUID REFERENCES subscription_plans(id),
    status VARCHAR(20) NOT NULL DEFAULT 'active', -- 'active', 'cancelled', 'paused', 'expired'
    current_period_start TIMESTAMP WITH TIME ZONE,
    current_period_end TIMESTAMP WITH TIME ZONE,
    cancel_at_period_end BOOLEAN DEFAULT false,
    cancelled_at TIMESTAMP WITH TIME ZONE,
    shopify_order_id VARCHAR(255),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Payments table
CREATE TABLE payments (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    subscription_id UUID REFERENCES subscriptions(id) ON DELETE CASCADE,
    amount DECIMAL(10,2) NOT NULL,
    currency VARCHAR(3) DEFAULT 'USD',
    status VARCHAR(20) NOT NULL, -- 'pending', 'succeeded', 'failed', 'refunded'
    payment_method VARCHAR(50),
    transaction_id VARCHAR(255),
    shopify_order_id VARCHAR(255),
    processed_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Webhook events table (for logging)
CREATE TABLE webhook_events (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    event_type VARCHAR(100) NOT NULL,
    event_data JSONB NOT NULL,
    processed BOOLEAN DEFAULT false,
    processed_at TIMESTAMP WITH TIME ZONE,
    error_message TEXT,
    shopify_order_created BOOLEAN DEFAULT false,
    shopify_order_id VARCHAR(255),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

3. **Click:** "Run" to execute the SQL

### Step 2: Set Up Row Level Security (RLS)

1. **Enable RLS on all tables:**

```sql
-- Enable RLS
ALTER TABLE customers ENABLE ROW LEVEL SECURITY;
ALTER TABLE subscription_plans ENABLE ROW LEVEL SECURITY;
ALTER TABLE subscriptions ENABLE ROW LEVEL SECURITY;
ALTER TABLE payments ENABLE ROW LEVEL SECURITY;
ALTER TABLE webhook_events ENABLE ROW LEVEL SECURITY;

-- Create policies (adjust based on your needs)
CREATE POLICY "Allow service role full access" ON customers
    FOR ALL USING (auth.role() = 'service_role');

CREATE POLICY "Allow service role full access" ON subscription_plans
    FOR ALL USING (auth.role() = 'service_role');

CREATE POLICY "Allow service role full access" ON subscriptions
    FOR ALL USING (auth.role() = 'service_role');

CREATE POLICY "Allow service role full access" ON payments
    FOR ALL USING (auth.role() = 'service_role');

CREATE POLICY "Allow service role full access" ON webhook_events
    FOR ALL USING (auth.role() = 'service_role');
```

### Step 3: Create Sample Data

```sql
-- Insert sample subscription plans
INSERT INTO subscription_plans (name, description, price, currency, interval_type) VALUES
('Basic Monthly', 'Basic subscription plan billed monthly', 9.99, 'USD', 'monthly'),
('Premium Monthly', 'Premium subscription plan billed monthly', 19.99, 'USD', 'monthly'),
('Basic Yearly', 'Basic subscription plan billed yearly', 99.99, 'USD', 'yearly'),
('Premium Yearly', 'Premium subscription plan billed yearly', 199.99, 'USD', 'yearly');
```

---

## 4. Authentication Setup

### Step 1: Configure Authentication

1. **Go to:** Authentication → Settings
2. **Configure:**
   - **Site URL:** `http://localhost:3000` (for development)
   - **Redirect URLs:** Add your production URLs later

### Step 2: Set Up Service Role (for webhook service)

1. **Go to:** Settings → API
2. **Copy the following keys:**
   - **Project URL:** `https://your-project-id.supabase.co`
   - **Anon Public Key:** `eyJ...` (for client-side)
   - **Service Role Key:** `eyJ...` (for server-side/webhooks)

⚠️ **Important:** Keep the Service Role key secret!

---

## 5. Webhook Configuration

### Step 1: Create Database Functions for Webhooks

1. **Go to:** Database → Functions
2. **Create webhook trigger functions:**

```sql
-- Function to trigger webhooks on subscription changes
CREATE OR REPLACE FUNCTION notify_subscription_change()
RETURNS TRIGGER AS $$
BEGIN
    -- This function can be used to trigger webhooks
    -- For now, we'll just log the change
    INSERT INTO webhook_events (event_type, event_data)
    VALUES (
        TG_OP || '_subscription',
        row_to_json(NEW)
    );
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Create triggers
CREATE TRIGGER subscription_change_trigger
    AFTER INSERT OR UPDATE OR DELETE ON subscriptions
    FOR EACH ROW EXECUTE FUNCTION notify_subscription_change();
```

### Step 2: Set Up Webhook Endpoints

1. **Go to:** Database → Webhooks
2. **Click:** "Create a new hook"
3. **Configure webhook:**
   - **Name:** `Shopify Integration Webhook`
   - **Table:** `subscriptions` (or choose specific tables)
   - **Events:** Select `Insert`, `Update`, `Delete`
   - **Type:** `HTTP Request`
   - **Method:** `POST`
   - **URL:** `https://your-ngrok-url.ngrok.io/webhook` (for development)
   - **HTTP Headers:**
     ```
     Content-Type: application/json
     Authorization: Bearer your-webhook-secret
     ```

### Step 3: Configure Webhook Secret

1. **Generate a webhook secret:**
   ```bash
   openssl rand -hex 32
   ```

2. **Update your .env file:**
   ```env
   SUBBASE_WEBHOOK_SECRET=your-generated-secret
   SUPABASE_URL=https://your-project-id.supabase.co
   SUPABASE_SERVICE_ROLE_KEY=your-service-role-key
   ```

---

## 6. API Keys and Security

### Step 1: Environment Variables Setup

**Update your `.env` file with Supabase credentials:**

```env
# Supabase Configuration
SUPABASE_URL=https://your-project-id.supabase.co
SUPABASE_ANON_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
SUPABASE_SERVICE_ROLE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
SUPABASE_DB_PASSWORD=your-database-password

# Webhook Configuration
SUBBASE_WEBHOOK_SECRET=your-webhook-secret
SUPABASE_WEBHOOK_URL=https://your-ngrok-url.ngrok.io/webhook

# Existing Shopify Configuration
SHOPIFY_API_KEY=your-shopify-api-key
SHOPIFY_API_SECRET=your-shopify-api-secret
SHOPIFY_ACCESS_TOKEN=your-shopify-access-token
SHOPIFY_SHOP_DOMAIN=your-shop.myshopify.com
```

### Step 2: Security Best Practices

1. **Never commit API keys to version control**
2. **Use different projects for development/production**
3. **Regularly rotate your service role keys**
4. **Enable database backups**
5. **Monitor API usage in Supabase dashboard**

---

## 7. Testing the Integration

### Step 1: Test Database Connection

1. **Create a test script:**

```python
# test_supabase_connection.py
import os
from supabase import create_client, Client
from dotenv import load_dotenv

load_dotenv()

url = os.getenv('SUPABASE_URL')
key = os.getenv('SUPABASE_SERVICE_ROLE_KEY')

supabase: Client = create_client(url, key)

# Test connection
try:
    result = supabase.table('subscription_plans').select('*').execute()
    print(f"✅ Connected to Supabase! Found {len(result.data)} subscription plans.")
except Exception as e:
    print(f"❌ Connection failed: {e}")
```

2. **Run the test:**
   ```bash
   python test_supabase_connection.py
   ```

### Step 2: Test Webhook Delivery

1. **Start your webhook service:**
   ```bash
   python webhook_service.py
   ```

2. **Start ngrok:**
   ```bash
   ngrok http 5000
   ```

3. **Update webhook URL in Supabase dashboard**

4. **Test webhook by inserting data:**
   ```sql
   INSERT INTO subscriptions (customer_id, plan_id, status)
   VALUES (
       (SELECT id FROM customers LIMIT 1),
       (SELECT id FROM subscription_plans LIMIT 1),
       'active'
   );
   ```

5. **Check webhook logs** in your service

---

## 8. Troubleshooting

### Common Issues

#### 1. Connection Refused
**Problem:** Can't connect to Supabase
**Solution:**
- Check your project URL and API keys
- Verify your internet connection
- Check Supabase service status

#### 2. Authentication Errors
**Problem:** 401 Unauthorized errors
**Solution:**
- Verify you're using the correct API key
- Check if RLS policies are blocking access
- Ensure service role key is used for server-side operations

#### 3. Webhook Not Receiving
**Problem:** Webhooks not being delivered
**Solution:**
- Check webhook URL is publicly accessible
- Verify ngrok is running and URL is correct
- Check webhook logs in Supabase dashboard
- Ensure webhook secret matches

#### 4. Database Permission Errors
**Problem:** Can't insert/update data
**Solution:**
- Check RLS policies
- Verify table permissions
- Use service role key for backend operations

### Getting Help

1. **Supabase Documentation:** [https://supabase.com/docs](https://supabase.com/docs)
2. **Supabase Discord:** [https://discord.supabase.com](https://discord.supabase.com)
3. **GitHub Issues:** [https://github.com/supabase/supabase](https://github.com/supabase/supabase)

---

## Next Steps

1. **Set up your subscription management logic**
2. **Configure customer portal**
3. **Set up payment processing**
4. **Deploy to production**
5. **Monitor and scale**

---

## Production Deployment Checklist

- [ ] Create production Supabase project
- [ ] Set up production database
- [ ] Configure production webhooks
- [ ] Update environment variables
- [ ] Set up monitoring and logging
- [ ] Configure backups
- [ ] Test end-to-end flow
- [ ] Set up alerting

**Your Supabase setup is now complete! 🎉**

Your webhook service will now receive events from Supabase and create corresponding orders in Shopify automatically.