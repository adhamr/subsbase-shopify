# Subsbase Webhook Configuration Guide

This guide will help you configure Subsbase to send webhook events to your webhook service.

## Prerequisites

- Your webhook service is running and accessible
- You have admin access to your Subsbase account
- Your webhook endpoint URL is publicly accessible (use ngrok for local testing)

## Step 1: Make Your Webhook Service Publicly Accessible

### For Local Testing (using ngrok)

1. **Install ngrok** (if not already installed):
   ```bash
   # Download from https://ngrok.com/download
   # Or install via package manager
   ```

2. **Start ngrok tunnel**:
   ```bash
   ngrok http 5000
   ```

3. **Copy the public URL** (e.g., `https://abc123.ngrok.io`)

### For Production

Deploy your webhook service to a cloud platform:
- **Heroku**: `https://your-app.herokuapp.com`
- **Railway**: `https://your-app.railway.app`
- **DigitalOcean**: `https://your-domain.com`
- **AWS/GCP/Azure**: Your custom domain

## Step 2: Configure Webhook in Subsbase

1. **Log into your Subsbase dashboard**

2. **Navigate to Webhooks section**:
   - Go to Settings → Webhooks
   - Or look for "Integrations" → "Webhooks"

3. **Create a new webhook**:
   - Click "Add Webhook" or "Create Webhook"
   - **Name**: `Shopify Integration`
   - **URL**: `https://your-domain.com/webhook/subbase`
   - **Secret**: Use the value from your `.env` file: `sb_wh_80871e52d066469f86f5a66cdadecda3`

4. **Select Events to Send**:
   Enable these event types:
   - ✅ `subscription.created`
   - ✅ `subscription.updated`
   - ✅ `subscription.cancelled`
   - ✅ `payment.succeeded`
   - ✅ `invoice.created`

5. **Test the webhook**:
   - Use Subsbase's "Test Webhook" feature
   - Or trigger a test event

## Step 3: Verify Webhook Configuration

### Check Your Webhook Service Logs

1. **Monitor your webhook service**:
   ```bash
   # Check the logs for incoming requests
   tail -f logs/webhook_service.log
   ```

2. **Look for successful webhook receipts**:
   ```
   INFO - Webhook received - Event: subscription.created, Customer: cust_123
   INFO - Successfully created Shopify order: 12345
   ```

### Test with Sample Data

1. **Create a test subscription in Subsbase**
2. **Check if a corresponding order appears in Shopify**
3. **Verify data in your Supabase database**

## Step 4: Environment Variables Update

Update your `.env` file with the correct webhook URL:

```env
# Update this with your actual public URL
SUPABASE_WEBHOOK_URL=https://your-domain.com/webhook/subbase
```

## Troubleshooting

### Common Issues

1. **401 - Invalid Signature**:
   - Verify webhook secret matches in both Subsbase and `.env`
   - Check that the secret is exactly: `sb_wh_80871e52d066469f86f5a66cdadecda3`

2. **404 - Endpoint Not Found**:
   - Ensure URL ends with `/webhook/subbase`
   - Verify your service is running on the correct port

3. **500 - Internal Server Error**:
   - Check webhook service logs
   - Verify Shopify credentials are correct
   - Ensure Supabase connection is working

4. **Timeout Errors**:
   - Check if your service is publicly accessible
   - Verify firewall/security group settings

### Testing Commands

```bash
# Test webhook endpoint directly
curl -X POST https://your-domain.com/webhook/subbase \
  -H "Content-Type: application/json" \
  -H "X-Subbase-Signature: sha256=test" \
  -d '{"event_type":"subscription.created","data":{},"timestamp":"2025-01-01T00:00:00Z"}'

# Check service health
curl https://your-domain.com/health
```

## Security Considerations

1. **Always use HTTPS** in production
2. **Keep webhook secrets secure** - never commit to version control
3. **Validate all incoming data** - the service already does this
4. **Monitor for suspicious activity** - check logs regularly
5. **Use rate limiting** - already implemented in the service

## Next Steps

Once webhooks are configured:

1. ✅ **Test the complete flow**: Subsbase → Webhook → Shopify
2. 🔄 **Monitor for a few days** to ensure stability
3. 📊 **Set up monitoring and alerts**
4. 🚀 **Deploy to production** when ready

## Support

If you encounter issues:

1. Check the webhook service logs: `logs/webhook_service.log`
2. Verify all environment variables are set correctly
3. Test individual components (Supabase, Shopify API)
4. Review Subsbase webhook delivery logs

---

**Your webhook endpoint**: `https://your-domain.com/webhook/subbase`  
**Webhook secret**: `sb_wh_80871e52d066469f86f5a66cdadecda3`  
**Supported events**: subscription.created, subscription.updated, subscription.cancelled, payment.succeeded, invoice.created