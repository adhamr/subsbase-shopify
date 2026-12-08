# Shopify API Setup Guide

This guide will walk you through setting up a Shopify Private App to integrate with the Subabase webhook service.

## Prerequisites

- A Shopify store (any plan)
- Admin access to your Shopify store
- Basic understanding of API concepts

## Step 1: Access Your Shopify Admin

1. Log into your Shopify store admin panel
2. Navigate to **Settings** (bottom left of the admin panel)
3. Click on **Apps and sales channels**

## Step 2: Create a Private App

1. In the Apps and sales channels section, click **Develop apps**
2. If this is your first time, you'll see a message about app development
3. Click **Allow custom app development** (if prompted)
4. Click **Create an app**

## Step 3: Configure Your App

### Basic Information
1. **App name**: Enter a descriptive name (e.g., "Subabase Webhook Integration")
2. **App developer**: This will be pre-filled with your store information
3. Click **Create app**

### Configure API Scopes
1. Click **Configure Admin API scopes**
2. You'll need to enable the following permissions:

#### Required Permissions:
- **Orders**: `read_orders`, `write_orders`
- **Customers**: `read_customers`, `write_customers`
- **Products**: `read_products`
- **Inventory**: `read_inventory`

#### Optional Permissions (for advanced features):
- **Fulfillments**: `read_fulfillments`, `write_fulfillments`
- **Shipping**: `read_shipping`, `write_shipping`
- **Discounts**: `read_discounts`, `write_discounts`
- **Gift cards**: `read_gift_cards`, `write_gift_cards`

3. Scroll through the list and check the boxes for each required permission
4. Click **Save** at the bottom of the page

## Step 4: Install Your App

1. After saving the scopes, click **Install app**
2. Review the permissions one more time
3. Click **Install app** to confirm

## Step 5: Get Your API Credentials

After installation, you'll see the API credentials page with:

### Admin API Access Token
- This is your `SHOPIFY_ACCESS_TOKEN`
- It starts with `shpat_`
- **Copy this token immediately** - you won't be able to see it again

### API Key and Secret
1. Click **Reveal token once** next to the Admin API access token
2. Copy the **API key** - this is your `SHOPIFY_API_KEY`
3. Copy the **API secret key** - this is your `SHOPIFY_API_SECRET`

## Step 6: Configure Your Environment

1. Open your `.env` file in the webhook service directory
2. Update the following variables:

```env
# Shopify API Configuration
SHOPIFY_API_KEY=your_api_key_here
SHOPIFY_API_SECRET=your_api_secret_here
SHOPIFY_ACCESS_TOKEN=shpat_your_access_token_here
SHOPIFY_SHOP_DOMAIN=your-store-name.myshopify.com
SHOPIFY_API_VERSION=2023-10
```

### Finding Your Shop Domain
Your shop domain is the URL you use to access your admin:
- If your admin URL is `https://mystore.myshopify.com/admin`
- Your shop domain is `mystore.myshopify.com`

## Step 7: Test Your Configuration

1. Save your `.env` file
2. Restart your webhook service
3. Check the logs for any authentication errors
4. Use the testing interface at `http://localhost:5000` to verify connectivity

## Security Best Practices

### Protect Your Credentials
- **Never commit your `.env` file to version control**
- Store credentials securely (use environment variables in production)
- Regularly rotate your API credentials
- Monitor API usage in your Shopify admin

### API Rate Limits
Shopify has rate limits for API calls:
- **REST Admin API**: 40 calls per app per store per second
- **GraphQL Admin API**: 1000 points per app per store per minute

The webhook service includes automatic rate limiting and retry logic.

### Webhook Security
- Always verify webhook signatures
- Use HTTPS in production
- Implement proper error handling
- Log all webhook events for auditing

## Troubleshooting

### Common Issues

#### "Invalid API credentials"
- Double-check your API key, secret, and access token
- Ensure your shop domain is correct (without https://)
- Verify the app is installed and active

#### "Insufficient permissions"
- Review the required API scopes in Step 3
- Reinstall the app with correct permissions
- Check that all required scopes are enabled

#### "Shop domain not found"
- Verify your shop domain format: `store-name.myshopify.com`
- Ensure the store is active and accessible
- Check for typos in the domain name

#### "Rate limit exceeded"
- The service includes automatic retry logic
- Consider reducing webhook frequency if possible
- Monitor your API usage in Shopify admin

### Testing API Connection

You can test your API connection using curl:

```bash
curl -X GET \
  "https://your-store.myshopify.com/admin/api/2023-10/shop.json" \
  -H "X-Shopify-Access-Token: your_access_token"
```

Successful response should return your shop information.

## Advanced Configuration

### Webhook Endpoints
If you want Shopify to send webhooks back to your service:

1. In your app configuration, go to **Webhooks**
2. Add webhook endpoints for events you want to receive:
   - `orders/create`
   - `orders/updated`
   - `orders/paid`
   - `customers/create`

3. Set the endpoint URL to your service:
   ```
   https://your-domain.com/shopify-webhook
   ```

### Custom Fields
You can extend the order creation to include:
- Custom order attributes
- Metafields for additional data
- Custom customer tags
- Order notes and internal references

### Multi-Store Setup
For multiple Shopify stores:
1. Create separate private apps for each store
2. Use different environment files or configuration
3. Implement store routing in your webhook logic

## API Documentation

For more detailed information:
- [Shopify Admin API Documentation](https://shopify.dev/api/admin)
- [Private Apps Guide](https://help.shopify.com/en/manual/apps/private-apps)
- [API Rate Limits](https://shopify.dev/api/usage/rate-limits)
- [Webhook Security](https://shopify.dev/api/webhooks/security)

## Support

If you encounter issues:
1. Check the webhook service logs for detailed error messages
2. Verify your API credentials and permissions
3. Test with the included testing interface
4. Review Shopify's API documentation for specific error codes

---

**Note**: Keep this guide and your credentials secure. Never share your API credentials publicly or commit them to version control.