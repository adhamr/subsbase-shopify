-- Create table for storing Subsbase payment confirmations
-- This table will store all payment data received from Subsbase webhooks

CREATE TABLE IF NOT EXISTS subsbase_payments (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    payment_id VARCHAR(255) UNIQUE NOT NULL,
    customer_email VARCHAR(255) NOT NULL,
    customer_name VARCHAR(255),
    amount DECIMAL(10,2) NOT NULL,
    currency VARCHAR(3) NOT NULL DEFAULT 'USD',
    subscription_plan VARCHAR(255) NOT NULL,
    payment_status VARCHAR(50) NOT NULL,
    shopify_order_id BIGINT,
    billing_address JSONB,
    metadata JSONB,
    payment_timestamp TIMESTAMPTZ,
    webhook_received_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    order_created_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Create indexes for better performance
CREATE INDEX IF NOT EXISTS idx_subsbase_payments_payment_id ON subsbase_payments(payment_id);
CREATE INDEX IF NOT EXISTS idx_subsbase_payments_customer_email ON subsbase_payments(customer_email);
CREATE INDEX IF NOT EXISTS idx_subsbase_payments_shopify_order_id ON subsbase_payments(shopify_order_id);
CREATE INDEX IF NOT EXISTS idx_subsbase_payments_created_at ON subsbase_payments(created_at);
CREATE INDEX IF NOT EXISTS idx_subsbase_payments_payment_status ON subsbase_payments(payment_status);

-- Create a function to automatically update the updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Create trigger to automatically update updated_at
DROP TRIGGER IF EXISTS update_subsbase_payments_updated_at ON subsbase_payments;
CREATE TRIGGER update_subsbase_payments_updated_at
    BEFORE UPDATE ON subsbase_payments
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Add comments for documentation
COMMENT ON TABLE subsbase_payments IS 'Stores payment confirmations received from Subsbase webhooks';
COMMENT ON COLUMN subsbase_payments.payment_id IS 'Unique payment identifier from Subsbase';
COMMENT ON COLUMN subsbase_payments.customer_email IS 'Customer email address';
COMMENT ON COLUMN subsbase_payments.customer_name IS 'Customer full name';
COMMENT ON COLUMN subsbase_payments.amount IS 'Payment amount';
COMMENT ON COLUMN subsbase_payments.currency IS 'Payment currency (ISO 4217 code)';
COMMENT ON COLUMN subsbase_payments.subscription_plan IS 'Name of the subscription plan purchased';
COMMENT ON COLUMN subsbase_payments.payment_status IS 'Status of the payment (confirmed, completed, paid)';
COMMENT ON COLUMN subsbase_payments.shopify_order_id IS 'Shopify order ID created for this payment';
COMMENT ON COLUMN subsbase_payments.billing_address IS 'Customer billing address in JSON format';
COMMENT ON COLUMN subsbase_payments.metadata IS 'Additional metadata from Subsbase in JSON format';
COMMENT ON COLUMN subsbase_payments.payment_timestamp IS 'Timestamp when payment was made in Subsbase';
COMMENT ON COLUMN subsbase_payments.webhook_received_at IS 'Timestamp when webhook was received';
COMMENT ON COLUMN subsbase_payments.order_created_at IS 'Timestamp when Shopify order was created';

-- Create a view for easy reporting
CREATE OR REPLACE VIEW subsbase_payment_summary AS
SELECT 
    payment_id,
    customer_email,
    customer_name,
    amount,
    currency,
    subscription_plan,
    payment_status,
    shopify_order_id,
    CASE 
        WHEN shopify_order_id IS NOT NULL THEN 'Order Created'
        ELSE 'Pending Order Creation'
    END as order_status,
    payment_timestamp,
    webhook_received_at,
    order_created_at,
    EXTRACT(EPOCH FROM (order_created_at - webhook_received_at)) as processing_time_seconds
FROM subsbase_payments
ORDER BY webhook_received_at DESC;

COMMENT ON VIEW subsbase_payment_summary IS 'Summary view of Subsbase payments with order status and processing times';

-- Insert some sample data for testing (optional)
-- Uncomment the following lines if you want to insert test data

/*
INSERT INTO subsbase_payments (
    payment_id,
    customer_email,
    customer_name,
    amount,
    currency,
    subscription_plan,
    payment_status,
    billing_address,
    metadata,
    payment_timestamp
) VALUES 
(
    'test_payment_001',
    'john.doe@example.com',
    'John Doe',
    29.99,
    'USD',
    'Premium Plan',
    'confirmed',
    '{"first_name": "John", "last_name": "Doe", "address1": "123 Main St", "city": "New York", "province": "NY", "country": "US", "zip": "10001"}',
    '{"source": "test", "campaign": "summer2024"}',
    NOW() - INTERVAL '5 minutes'
),
(
    'test_payment_002',
    'jane.smith@example.com',
    'Jane Smith',
    19.99,
    'USD',
    'Pro Plan',
    'completed',
    '{"first_name": "Jane", "last_name": "Smith", "address1": "456 Oak Ave", "city": "Los Angeles", "province": "CA", "country": "US", "zip": "90210"}',
    '{"source": "organic"}',
    NOW() - INTERVAL '10 minutes'
);
*/

-- Grant necessary permissions (adjust as needed for your setup)
-- GRANT SELECT, INSERT, UPDATE ON subsbase_payments TO your_app_user;
-- GRANT SELECT ON subsbase_payment_summary TO your_app_user;

-- Display table structure
SELECT 
    column_name,
    data_type,
    is_nullable,
    column_default
FROM information_schema.columns 
WHERE table_name = 'subsbase_payments'
ORDER BY ordinal_position;