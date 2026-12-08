# Subbase-Shopify Webhook Service

A robust 24/7 webhook service that receives JSON data from Subbase and automatically creates orders in Shopify. This service handles multiple concurrent requests, implements comprehensive error handling, and includes security features for production deployment.

## Features

- **24/7 Operation**: Designed for continuous operation with health checks and monitoring
- **Security**: Webhook signature verification and secure API authentication
- **Scalability**: Concurrent processing with configurable worker threads
- **Error Handling**: Comprehensive retry mechanisms and logging
- **Rate Limiting**: Built-in Shopify API rate limiting compliance
- **Data Transformation**: Automatic conversion from Subbase to Shopify order format
- **Monitoring**: Health check endpoints and detailed logging

## Quick Start

### Prerequisites

- Python 3.11+
- Docker (optional, for containerized deployment)
- Subbase account with webhook configuration
- Shopify store with API access

### Installation

1. **Clone and setup**:
   ```bash
   git clone <repository-url>
   cd subbase-shopify-webhook
   pip install -r requirements.txt
   ```

2. **Configure environment variables**:
   ```bash
   cp .env.example .env
   # Edit .env with your actual credentials
   ```

3. **Run the service**:
   ```bash
   python webhook_service.py
   ```

### Docker Deployment

1. **Build and run with Docker Compose**:
   ```bash
   docker-compose up -d
   ```

2. **Check service health**:
   ```bash
   curl http://localhost:5000/health
   ```

## Configuration

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `SUBBASE_WEBHOOK_SECRET` | Secret key for webhook signature verification | Yes |
| `SHOPIFY_API_KEY` | Shopify app API key | Yes |
| `SHOPIFY_API_SECRET` | Shopify app API secret | Yes |
| `SHOPIFY_ACCESS_TOKEN` | Shopify store access token | Yes |
| `SHOPIFY_SHOP_DOMAIN` | Your Shopify shop domain (without .myshopify.com) | Yes |
| `PORT` | Service port (default: 5000) | No |
| `MAX_WORKERS` | Maximum concurrent workers (default: 5) | No |
| `RETRY_ATTEMPTS` | Number of retry attempts for failed operations (default: 3) | No |
| `RETRY_DELAY` | Delay between retries in seconds (default: 5) | No |

### Shopify Setup

1. **Create a Private App** in your Shopify admin:
   - Go to Apps → App and sales channel settings → Develop apps
   - Create a private app with the following permissions:
     - Orders: Read and write
     - Customers: Read and write
     - Products: Read

2. **Get API Credentials**:
   - Copy the API key, API secret, and access token
   - Note your shop domain

### Subbase Setup

1. **Configure Webhook** in Subbase dashboard:
   - Set webhook URL to: `https://your-domain.com/webhook/subbase`
   - Enable signature verification
   - Select events to monitor:
     - `subscription.created`
     - `subscription.updated`
     - `subscription.cancelled`
     - `payment.succeeded`
     - `invoice.created`

## API Endpoints

### Webhook Endpoint

**POST** `/webhook/subbase`

Receives Subbase webhook notifications and processes them.

**Headers**:
- `X-Subbase-Signature`: Webhook signature for verification
- `Content-Type`: application/json

**Response**:
```json
{
  "status": "accepted",
  "message": "Webhook received and queued for processing",
  "event_type": "subscription.created"
}
```

### Health Check

**GET** `/health`

Returns service health status.

**Response**:
```json
{
  "status": "healthy",
  "timestamp": "2024-01-15T10:30:00Z",
  "service": "subbase-shopify-webhook"
}
```

## Supported Subbase Events

The service processes the following Subbase webhook events:

- **subscription.created**: Creates new Shopify order for new subscriptions
- **subscription.updated**: Updates existing order or creates new one
- **subscription.cancelled**: Marks order as cancelled
- **payment.succeeded**: Creates order with paid status
- **invoice.created**: Creates order for invoice

## Data Transformation

The service automatically transforms Subbase webhook data to Shopify order format:

### Subbase Input
```json
{
  "event_type": "subscription.created",
  "data": {
    "customer_id": "cust_123",
    "customer_email": "customer@example.com",
    "subscription_id": "sub_456",
    "amount": 29.99,
    "currency": "USD",
    "product_name": "Premium Plan",
    "plan_id": "plan_789"
  },
  "timestamp": "2024-01-15T10:30:00Z"
}
```

### Shopify Output
```json
{
  "order": {
    "email": "customer@example.com",
    "financial_status": "paid",
    "line_items": [
      {
        "title": "Premium Plan",
        "price": "29.99",
        "quantity": 1
      }
    ],
    "tags": "subbase,subscription.created,subscription"
  }
}
```

## Error Handling

The service implements comprehensive error handling:

- **Webhook Signature Verification**: Invalid signatures return 401
- **Payload Validation**: Malformed JSON returns 400
- **Shopify API Errors**: Automatic retry with exponential backoff
- **Rate Limiting**: Respects Shopify API rate limits
- **Network Issues**: Configurable retry attempts

## Monitoring and Logging

### Logging

Logs are written to both console and `webhook_service.log` file with the following levels:

- **INFO**: Normal operations, webhook processing
- **WARNING**: Rate limiting, unsupported events
- **ERROR**: Processing failures, API errors

### Health Monitoring

Monitor service health using the `/health` endpoint:

```bash
# Check if service is running
curl http://localhost:5000/health

# Monitor with external tools
watch -n 30 'curl -s http://localhost:5000/health | jq .status'
```

## Production Deployment

### Using Docker (Recommended)

1. **Deploy with Docker Compose**:
   ```bash
   docker-compose up -d
   ```

2. **Scale for high volume**:
   ```bash
   docker-compose up -d --scale webhook-service=3
   ```

### Using Process Manager

1. **Install PM2**:
   ```bash
   npm install -g pm2
   ```

2. **Create ecosystem file** (`ecosystem.config.js`):
   ```javascript
   module.exports = {
     apps: [{
       name: 'webhook-service',
       script: 'webhook_service.py',
       interpreter: 'python3',
       instances: 4,
       exec_mode: 'cluster',
       env: {
         PORT: 5000
       }
     }]
   }
   ```

3. **Start with PM2**:
   ```bash
   pm2 start ecosystem.config.js
   ```

### Reverse Proxy Setup (Nginx)

```nginx
server {
    listen 80;
    server_name your-domain.com;
    
    location / {
        proxy_pass http://localhost:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

## Security Best Practices

1. **Environment Variables**: Never commit secrets to version control
2. **HTTPS**: Always use HTTPS in production
3. **Signature Verification**: Webhook signatures are verified automatically
4. **Access Control**: Limit network access to webhook endpoints
5. **Regular Updates**: Keep dependencies updated

## Troubleshooting

### Common Issues

1. **Invalid Signature Errors**:
   - Verify `SUBBASE_WEBHOOK_SECRET` is correct
   - Check webhook configuration in Subbase

2. **Shopify API Errors**:
   - Verify API credentials and permissions
   - Check rate limiting logs

3. **Connection Issues**:
   - Verify network connectivity
   - Check firewall settings

### Debug Mode

Enable debug logging by setting environment variable:
```bash
export LOG_LEVEL=DEBUG
```

## Performance Tuning

### High Volume Scenarios

1. **Increase Workers**:
   ```bash
   export MAX_WORKERS=10
   ```

2. **Use Redis Queue** (optional):
   - Uncomment Redis service in docker-compose.yml
   - Implement Redis-based queue for webhook processing

3. **Database Caching**:
   - Cache Shopify product/customer data
   - Implement order deduplication

## Support

For issues and questions:

1. Check the logs for error details
2. Verify configuration and credentials
3. Test with the health check endpoint
4. Review Subbase and Shopify API documentation

## License

MIT License - see LICENSE file for details.