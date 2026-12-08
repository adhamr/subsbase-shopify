# Subsbase-Shopify Checkout Process Integration Guide

## Overview

This guide provides comprehensive documentation for the Subsbase-Shopify checkout process integration, which automatically creates Shopify orders when payments are confirmed in Subsbase.

## Table of Contents

1. [Quick Start](#quick-start)
2. [Architecture Overview](#architecture-overview)
3. [Prerequisites](#prerequisites)
4. [Environment Setup](#environment-setup)
5. [Component Overview](#component-overview)
6. [Testing the Integration](#testing-the-integration)
7. [Validation and Monitoring](#validation-and-monitoring)
8. [Troubleshooting](#troubleshooting)
9. [Production Deployment](#production-deployment)
10. [API Reference](#api-reference)

## 🚀 Quick Start

### 1. Start the Webhook Service

```bash
cd SUBSBASE_SHOPIFY
python subsbase_webhook_service.py
```

The service will start on `http://localhost:5001`

### 2. Configure Subsbase Webhooks

In your Subsbase admin panel:
1. Navigate to Webhook Settings
2. Configure webhook URLs:
   - **Payment Confirmations**: `http://localhost:5001/webhook/subsbase/payment-confirmed`
   - **Subscription Activations**: `http://localhost:5001/webhook/subsbase/subscription-activated`
3. Enable the following events:
   - Payment confirmation events
   - Subscription activation events
4. Save configuration

### 3. Test the Integration

**Manual Testing**:
Open `manual_checkout_tester.html` in your browser and use the testing interface with tabs for both payment and subscription testing.

**Automated Testing**:
```bash
# Test payment confirmations
python validate_checkout_process.py

# Test subscription activations
python test_subscription_activation.py
```

## 🏗️ Architecture Overview

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Subsbase      │    │   Webhook        │    │    Shopify      │
│   Payment &     │───▶│   Service        │───▶│    Store        │
│   Subscription  │    │   (Flask)        │    │                 │
└─────────────────┘    └──────────────────┘    └─────────────────┘
                                │
                                ▼
                       ┌──────────────────┐
                       │    Supabase      │
                       │    Database      │
                       └──────────────────┘
```

### Core Components
1. **Webhook Service** (`subsbase_webhook_service.py`)
   - Secure Flask-based webhook receiver
   - Handles payment confirmations from Subsbase
   - **NEW**: Handles subscription activation events from Subsbase
   - Creates corresponding orders in Shopify
   - Stores transaction data in Supabase

2. **Database Schema** (`create_subsbase_payments_table.sql`)
   - Supabase table for storing payment confirmations and subscriptions
   - Includes indexes for performance
   - Automatic timestamp management
   - Supports both payment and subscription data

3. **Testing Interface** (`manual_checkout_tester.html`)
   - Web-based testing tool with multiple tabs
   - Manual webhook simulation for payments and subscriptions
   - Response validation and configuration management

4. **Validation Scripts**
   - `validate_checkout_process.py` - Payment confirmation testing
   - `test_subscription_activation.py` - Subscription activation testing
   - Automated testing suites
   - End-to-end validation
   - Performance monitoring

### Data Flow

1. **Payment Confirmation**: Subsbase sends payment confirmation data to webhook endpoint
2. **Subscription Activation**: Subsbase sends subscription activation events to webhook endpoint
3. **Data Processing**: Webhook service validates and processes payment/subscription data
4. **Order Creation**: Service creates corresponding order in Shopify
5. **Data Storage**: Payment and subscription details are stored in Supabase
6. **Validation**: System validates data consistency across platforms

## Prerequisites

### Required Accounts and Access

- **Shopify Store**: Admin access with API permissions
- **Supabase Project**: Database access with table creation permissions
- **Subsbase Account**: Webhook configuration access
- **Development Environment**: Python 3.8+ with pip

### Required API Keys

- Shopify Admin API Access Token
- Supabase Project URL and Anon Key
- Subsbase API Key (for webhook authentication)

## Environment Setup

### 1. Clone and Navigate to Project

```bash
cd SUBSBASE_SHOPIFY
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Environment Configuration

Create a `.env` file in the project root:

```env
# Shopify Configuration
SHOPIFY_SHOP_URL=your-shop.myshopify.com
SHOPIFY_ACCESS_TOKEN=your_shopify_access_token

# Supabase Configuration
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_ANON_KEY=your_supabase_anon_key

# Subsbase Configuration
SUBSBASE_API_KEY=your_subsbase_api_key
SUBSBASE_WEBHOOK_SECRET=your_webhook_secret

# Flask Configuration
FLASK_ENV=development
FLASK_DEBUG=True
```

### 4. Database Setup

Run the SQL script to create the required table:

```bash
# Execute the SQL file in your Supabase dashboard or via CLI
psql -h your-supabase-host -U postgres -d postgres -f create_subsbase_payments_table.sql
```

## Component Overview

### Core Files

| File | Purpose | Description |
|------|---------|-------------|
| `subsbase_webhook_service.py` | Webhook Service | Main Flask application handling payment confirmations |
| `test_checkout_environment.py` | Test Environment | Comprehensive testing setup with simulation endpoints |
| `validate_checkout_process.py` | Validation Script | Automated validation of the entire checkout process |
| `manual_checkout_tester.html` | Manual Testing UI | Web interface for manual testing and simulation |
| `create_subsbase_payments_table.sql` | Database Schema | SQL script for creating the payments table |

### Key Components

#### 1. Webhook Service (`subsbase_webhook_service.py`)

**Purpose**: Receives and processes payment confirmations from Subsbase

**Key Features**:
- Signature verification for security
- JWT authentication support
- Automatic Shopify order creation
- Supabase data storage
- Comprehensive error handling
- Duplicate payment prevention

**Endpoints**:
- `POST /webhook/subsbase/payment-confirmed` - Payment confirmation webhook endpoint
- `POST /webhook/subsbase/subscription-activated` - **NEW**: Subscription activation webhook endpoint
- `GET /health` - Health check endpoint
- `GET /webhook/status` - Service status endpoint

#### 2. Test Environment (`test_checkout_environment.py`)

**Purpose**: Provides a complete testing environment for the checkout process

**Key Features**:
- Payment simulation endpoints
- Order retrieval and validation
- Test data generation
- Integration testing support

**Endpoints**:
- `POST /test/simulate-payment` - Simulate payment confirmation
- `GET /test/orders` - Retrieve test orders
- `GET /test/payments` - Retrieve payment records

#### 3. Validation Script (`validate_checkout_process.py`)

**Purpose**: Automated validation of the entire checkout process

**Key Features**:
- Multiple test case scenarios
- End-to-end validation
- Data consistency checks
- Detailed reporting
- Performance metrics

## Testing the Integration

### 1. Start the Services

#### Start Webhook Service

```bash
python subsbase_webhook_service.py
```

Service will start on `http://localhost:5001`

#### Start Test Environment (Optional)

```bash
python test_checkout_environment.py
```

Test environment will start on `http://localhost:5000`

### 2. Manual Testing with Web Interface

1. Open `manual_checkout_tester.html` in your browser
2. Fill in the payment details form
3. Configure webhook URL: `http://localhost:5001/webhook/subsbase/payment-confirmed`
4. Click "Send Test Payment" to simulate a payment
5. Review the results in the interface

### 3. Automated Testing with Validation Script

```bash
python validate_checkout_process.py
```

This will run comprehensive tests including:
- Basic payment processing
- High amount transactions
- International payments
- Minimal data scenarios
- Special character handling

### 4. API Testing with cURL

```bash
# Test payment confirmation
curl -X POST http://localhost:5001/webhook/subsbase/payment-confirmed \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your_api_key" \
  -d '{
    "payment_id": "test_payment_123",
    "customer_email": "test@example.com",
    "customer_name": "Test User",
    "amount": 29.99,
    "currency": "USD",
    "subscription_plan": "Premium Plan",
    "payment_status": "confirmed",
    "timestamp": "2024-01-15T10:30:00Z"
  }'
```

## Validation and Monitoring

### Automated Validation

The validation script performs these checks:

1. **Webhook Processing**: Verifies webhook receives and processes data correctly
2. **Payment Storage**: Confirms payment data is stored in Supabase
3. **Order Creation**: Validates Shopify order creation
4. **Data Consistency**: Ensures data matches across systems
5. **Error Handling**: Tests various error scenarios

### Manual Validation Checklist

- [ ] Webhook endpoint responds correctly
- [ ] Payment data is stored in Supabase
- [ ] Shopify order is created with correct details
- [ ] Customer email matches
- [ ] Amount and currency are correct
- [ ] Order status is "paid"
- [ ] Billing address is populated (if provided)
- [ ] Tags include "subsbase"

### Monitoring

#### Log Files

- `webhook_service.log` - Webhook service logs
- `checkout_validation.log` - Validation script logs
- `checkout_validation_results_*.json` - Detailed test results
- `checkout_validation_report_*.txt` - Human-readable reports

#### Key Metrics to Monitor

- Webhook response time
- Order creation success rate
- Data consistency rate
- Error frequency
- Payment processing volume

## Troubleshooting

### Common Issues

#### 1. Webhook Not Receiving Requests

**Symptoms**: No logs in webhook service, payments not processed

**Solutions**:
- Check if service is running on correct port (5001)
- Verify firewall settings
- Confirm webhook URL in Subsbase configuration
- Check network connectivity

#### 2. Shopify API Errors

**Symptoms**: Orders not created, API authentication errors

**Solutions**:
- Verify Shopify access token is valid
- Check API permissions (orders, customers, products)
- Confirm shop URL format (without https://)
- Review Shopify API rate limits

#### 3. Supabase Connection Issues

**Symptoms**: Payment data not stored, database errors

**Solutions**:
- Verify Supabase URL and API key
- Check table exists and has correct schema
- Confirm network access to Supabase
- Review database permissions

#### 4. Data Validation Failures

**Symptoms**: Validation script reports inconsistencies

**Solutions**:
- Check data mapping between systems
- Verify currency and amount formatting
- Confirm email address validation
- Review timestamp handling

### Debug Mode

Enable debug mode for detailed logging:

```bash
export FLASK_DEBUG=True
python subsbase_webhook_service.py
```

### Testing Connectivity

```bash
# Test Shopify connection
curl -H "X-Shopify-Access-Token: your_token" \
  https://your-shop.myshopify.com/admin/api/2023-10/shop.json

# Test Supabase connection
curl -H "apikey: your_key" \
  -H "Authorization: Bearer your_key" \
  https://your-project.supabase.co/rest/v1/subsbase_payments?select=*&limit=1
```

## Production Deployment

### 1. Environment Configuration

Update your production `.env` file:

```env
# Production Supabase
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-production-anon-key
SUPABASE_SERVICE_ROLE_KEY=your-production-service-role-key

# Production Shopify
SHOPIFY_API_KEY=your-production-api-key
SHOPIFY_API_SECRET=your-production-api-secret
SHOPIFY_ACCESS_TOKEN=your-production-access-token
SHOPIFY_SHOP_DOMAIN=your-shop.myshopify.com

# Production Service
FLASK_ENV=production
SERVICE_PORT=5001
SERVICE_HOST=0.0.0.0
```

### 2. Update Webhook URLs

In your Subsbase admin panel, update the webhook URLs to your production domain:
- **Payment Confirmations**: `https://your-domain.com/webhook/subsbase/payment-confirmed`
- **Subscription Activations**: `https://your-domain.com/webhook/subsbase/subscription-activated`

### 3. Deploy Service

Deploy your webhook service to your preferred hosting platform (AWS, Google Cloud, Heroku, etc.).

### 4. SSL Certificate

Ensure your production webhook endpoints have valid SSL certificates for secure communication.

### 5. Monitoring

Set up monitoring and alerting for:
- Webhook endpoint availability
- Payment processing errors
- Subscription activation errors
- Database connection issues
- Shopify API rate limits
- Duplicate transaction detection

### Security Considerations

1. **HTTPS Only**: Use SSL/TLS for all communications
2. **API Key Security**: Store API keys securely (environment variables, secrets manager)
3. **Webhook Verification**: Always verify webhook signatures
4. **Rate Limiting**: Implement rate limiting on webhook endpoints
5. **Input Validation**: Validate all incoming data
6. **Logging**: Log security events and access attempts

### Deployment Checklist

- [ ] Environment variables configured
- [ ] Database tables created
- [ ] SSL certificates installed
- [ ] Webhook URLs updated in Subsbase
- [ ] Monitoring and alerting configured
- [ ] Backup procedures established
- [ ] Error handling tested
- [ ] Performance testing completed

### Recommended Infrastructure

- **Web Server**: Nginx or Apache with reverse proxy
- **Application Server**: Gunicorn or uWSGI
- **Process Manager**: Supervisor or systemd
- **Monitoring**: Application monitoring (New Relic, DataDog)
- **Logging**: Centralized logging (ELK stack, CloudWatch)

### Environment Variables for Production

```env
# Production Configuration
FLASK_ENV=production
FLASK_DEBUG=False

# Security
SECRET_KEY=your_secret_key
WEBHOOK_SIGNATURE_SECRET=your_signature_secret

# Database
DATABASE_URL=postgresql://user:pass@host:port/db

# Monitoring
SENTRY_DSN=your_sentry_dsn
LOG_LEVEL=INFO
```

## API Reference

### Webhook Endpoints

#### POST /webhook/subsbase/payment-confirmed

Receives payment confirmation from Subsbase and creates corresponding Shopify order.

**Headers**:
- `Content-Type: application/json`
- `X-API-Key: string` (required)
- `X-Signature: string` (optional, for signature verification)

**Request Body**:

```json
{
  "payment_id": "string",
  "customer_email": "string",
  "customer_name": "string",
  "amount": "number",
  "currency": "string",
  "subscription_plan": "string",
  "payment_status": "confirmed",
  "billing_address": {
    "first_name": "string",
    "last_name": "string",
    "address1": "string",
    "city": "string",
    "province": "string",
    "country": "string",
    "zip": "string"
  },
  "metadata": {},
  "timestamp": "string (ISO 8601)"
}
```

**Response**:

```json
{
  "success": true,
  "message": "Order created successfully",
  "shopify_order_id": 123456789,
  "payment_id": "string",
  "timestamp": "string"
}
```

#### POST /webhook/subsbase/subscription-activated

**NEW**: Receives subscription activation from Subsbase and creates corresponding Shopify order.

**Headers**:
- `Content-Type: application/json`
- `X-API-Key: string` (required)
- `X-Signature: string` (optional, for signature verification)

**Request Body**:

```json
{
  "subscription_id": "string",
  "customer_email": "string",
  "customer_name": "string",
  "plan_name": "string",
  "plan_price": "number",
  "currency": "string",
  "billing_cycle": "string",
  "activation_date": "string (ISO 8601)",
  "next_billing_date": "string (ISO 8601)",
  "billing_address": {
    "first_name": "string",
    "last_name": "string",
    "address1": "string",
    "city": "string",
    "province": "string",
    "country": "string",
    "zip": "string"
  },
  "metadata": {},
  "timestamp": "string (ISO 8601)"
}
```

**Response**:

```json
{
  "success": true,
  "message": "Subscription order created successfully",
  "shopify_order_id": 123456789,
  "subscription_id": "string",
  "timestamp": "string"
}
```

**Error Response** (for both endpoints):

```json
{
  "success": false,
  "error": "Error description",
  "details": {},
  "timestamp": "string"
}
```

### Status Endpoints

#### GET /health

Health check endpoint.

**Response**:

```json
{
  "status": "healthy",
  "timestamp": "string",
  "version": "1.0.0"
}
```

#### GET /webhook/status

Webhook service status with connection checks.

**Response**:

```json
{
  "status": "operational",
  "connections": {
    "shopify": "connected",
    "supabase": "connected"
  },
  "timestamp": "string"
}
```

## Support and Maintenance

### Regular Maintenance Tasks

1. **Monitor Logs**: Review logs for errors and performance issues
2. **Update Dependencies**: Keep Python packages updated
3. **Backup Database**: Regular backups of payment data
4. **Performance Review**: Monitor response times and throughput
5. **Security Audit**: Regular security reviews and updates

### Getting Help

- Check logs for detailed error messages
- Review this documentation for common solutions
- Test individual components to isolate issues
- Use validation script to verify system health

---

**Last Updated**: January 2024
**Version**: 1.0.0
**Maintainer**: Development Team