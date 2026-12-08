# Subsbase GraphQL Integration Guide

## Overview

This guide covers the GraphQL integration for the Subsbase webhook service, providing a powerful query interface for accessing Subsbase data through your application.

## Features

- **Complete Subsbase V2 Schema**: Full GraphQL schema based on Subsbase V2 API
- **Backward Compatibility**: Includes deprecated V1 elements with proper deprecation notices
- **Secure Access**: JWT-based authentication for all GraphQL operations
- **Real-time Data**: Direct integration with Supabase for live data access
- **Development Tools**: GraphQL Playground for testing and development

## Setup

### 1. Install Dependencies

The required dependencies are already added to `requirements.txt`:

```bash
pip install -r requirements.txt
```

### 2. Environment Variables

Ensure your `.env` file includes the necessary configuration:

```env
# Supabase Configuration
SUPABASE_URL=your_supabase_url
SUPABASE_ANON_KEY=your_supabase_anon_key

# Authentication
SUBSBASE_API_KEY=your_api_key
JWT_SECRET=your_jwt_secret

# Webhook Configuration
SUBSBASE_WEBHOOK_SECRET=your_webhook_secret
```

### 3. Start the Service

```bash
python subsbase_webhook_service.py
```

The GraphQL endpoint will be available at: `http://localhost:5001/graphql`

## Authentication

### 1. Generate JWT Token

First, obtain a JWT token for authentication:

```bash
curl -X POST http://localhost:5001/auth/token \
  -H "Content-Type: application/json" \
  -d '{"api_key": "your_api_key"}'
```

Response:
```json
{
  "token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9..."
}
```

### 2. Use Token in GraphQL Requests

Include the JWT token in the Authorization header:

```bash
curl -X POST http://localhost:5001/graphql \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -d '{"query": "{ customers { id email } }"}'
```

## GraphQL Schema

### Core Types

#### Customer
```graphql
type CustomerType {
  id: String
  email: String
  first_name: String
  last_name: String
  company: String
  phone: String
  created_date: DateTime
  updated_date: DateTime
  status: String
}
```

#### Plan
```graphql
type PlanType {
  id: String
  name: String
  code: String
  description: String
  billing_model: String
  pricing_model: String
  base_currency_code: String
  status: String
  created_date: DateTime
  updated_date: DateTime
}
```

#### Subscription
```graphql
type SubscriptionType {
  id: String
  customer_id: String
  plan_id: String
  status: String
  start_date: DateTime
  end_date: DateTime
  next_billing_date: DateTime
  created_date: DateTime
  updated_date: DateTime
}
```

#### Invoice
```graphql
type InvoiceType {
  id: String
  customer_id: String
  subscription_id: String
  invoice_number: String
  status: String
  total_amount: Float
  currency_code: String
  due_date: DateTime
  created_date: DateTime
  updated_date: DateTime
}
```

#### Payment
```graphql
type PaymentType {
  id: String
  invoice_id: String
  customer_id: String
  amount: Float
  currency_code: String
  payment_method: String
  status: String
  transaction_id: String
  created_date: DateTime
  updated_date: DateTime
}
```

## Query Examples

### 1. Get All Customers

```graphql
query GetCustomers {
  customers(limit: 10, offset: 0) {
    id
    email
    first_name
    last_name
    company
    status
    created_date
  }
}
```

### 2. Get Customer by ID

```graphql
query GetCustomer($customerId: String!) {
  customer(id: $customerId) {
    id
    email
    first_name
    last_name
    company
    phone
    status
    created_date
    updated_date
  }
}
```

Variables:
```json
{
  "customerId": "customer_123"
}
```

### 3. Get Customer Subscriptions

```graphql
query GetCustomerSubscriptions($customerId: String!) {
  subscriptions(customer_id: $customerId) {
    id
    plan_id
    status
    start_date
    end_date
    next_billing_date
  }
}
```

### 4. Get Customer Payments

```graphql
query GetCustomerPayments($customerId: String!) {
  payments(customer_id: $customerId, limit: 20) {
    id
    invoice_id
    amount
    currency_code
    payment_method
    status
    transaction_id
    created_date
  }
}
```

### 5. Get All Plans

```graphql
query GetPlans {
  plans {
    id
    name
    code
    description
    billing_model
    pricing_model
    base_currency_code
    status
  }
}
```

### 6. Complex Query with Multiple Entities

```graphql
query GetDashboardData($customerId: String!) {
  customer(id: $customerId) {
    id
    email
    first_name
    last_name
    status
  }
  
  subscriptions(customer_id: $customerId) {
    id
    plan_id
    status
    start_date
    next_billing_date
  }
  
  payments(customer_id: $customerId, limit: 5) {
    id
    amount
    currency_code
    status
    created_date
  }
  
  invoices(customer_id: $customerId, limit: 5) {
    id
    invoice_number
    total_amount
    status
    due_date
  }
}
```

## Development Tools

### GraphQL Playground

Access the GraphQL Playground for interactive development:

1. Open your browser and navigate to: `http://localhost:5001/graphql/playground`
2. Replace `YOUR_JWT_TOKEN_HERE` in the headers with your actual JWT token
3. Start writing and testing queries interactively

### Example Playground Headers

```json
{
  "Authorization": "Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9..."
}
```

## Error Handling

### Common Error Responses

#### Authentication Error
```json
{
  "error": "Unauthorized access"
}
```

#### Missing Query Parameter
```json
{
  "error": "Missing query parameter"
}
```

#### GraphQL Execution Error
```json
{
  "errors": ["Field 'invalidField' doesn't exist on type 'CustomerType'"],
  "data": null
}
```

## Integration with Frontend Applications

### React Example

```javascript
const GRAPHQL_ENDPOINT = 'http://localhost:5001/graphql';
const JWT_TOKEN = 'your_jwt_token_here';

async function fetchCustomers() {
  const query = `
    query GetCustomers {
      customers(limit: 10) {
        id
        email
        first_name
        last_name
        status
      }
    }
  `;

  const response = await fetch(GRAPHQL_ENDPOINT, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${JWT_TOKEN}`
    },
    body: JSON.stringify({ query })
  });

  const result = await response.json();
  return result.data.customers;
}
```

### JavaScript/Node.js Example

```javascript
const axios = require('axios');

const graphqlClient = axios.create({
  baseURL: 'http://localhost:5001',
  headers: {
    'Content-Type': 'application/json',
    'Authorization': `Bearer ${process.env.JWT_TOKEN}`
  }
});

async function getCustomerData(customerId) {
  const query = `
    query GetCustomerData($customerId: String!) {
      customer(id: $customerId) {
        id
        email
        first_name
        last_name
      }
      subscriptions(customer_id: $customerId) {
        id
        status
        start_date
      }
    }
  `;

  try {
    const response = await graphqlClient.post('/graphql', {
      query,
      variables: { customerId }
    });

    return response.data;
  } catch (error) {
    console.error('GraphQL Error:', error.response.data);
    throw error;
  }
}
```

## Schema File Location

The complete GraphQL schema is available at:
- **File**: `subsbase_schema.graphql`
- **Location**: Project root directory
- **Content**: Full Subsbase V2 schema with V1 backward compatibility

## Backward Compatibility

The schema includes deprecated V1 elements marked with `@deprecated` directives:

```graphql
type DraftInvoiceGQLType @deprecated(reason: "Use V2 invoice types instead") {
  id: String!
  customerId: String!
  # ... other fields
}
```

## Performance Considerations

1. **Pagination**: Use `limit` and `offset` parameters for large datasets
2. **Field Selection**: Only request fields you need to minimize data transfer
3. **Caching**: Consider implementing caching for frequently accessed data
4. **Rate Limiting**: Be mindful of API rate limits when making frequent requests

## Security Best Practices

1. **JWT Tokens**: Always use JWT tokens for authentication
2. **HTTPS**: Use HTTPS in production environments
3. **Token Expiration**: Implement proper token expiration and refresh mechanisms
4. **Input Validation**: Validate all input parameters
5. **Error Handling**: Don't expose sensitive information in error messages

## Troubleshooting

### Common Issues

1. **Connection Errors**: Verify Supabase configuration in `.env`
2. **Authentication Failures**: Check JWT token validity and API key
3. **Schema Errors**: Ensure `subsbase_schema.graphql` is in the correct location
4. **Database Errors**: Verify Supabase table names and permissions

### Logging

Check the application logs for detailed error information:
```bash
tail -f subsbase_webhook.log
```

## Support

For additional support or questions about the GraphQL integration:

1. Check the application logs for error details
2. Verify all environment variables are correctly set
3. Test authentication endpoints before GraphQL queries
4. Use the GraphQL Playground for interactive debugging