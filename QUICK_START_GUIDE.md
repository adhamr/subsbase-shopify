# 🚀 Quick Start Guide - Webhook Testing Interface

## For Non-Technical Users

This guide will help you test your Subbase-Shopify webhook integration without any technical knowledge!

## 📋 What You Need

1. **Python installed** on your computer (Python 3.8 or newer)
2. **Internet connection**
3. **Your Subbase and Shopify credentials** (optional for basic testing)

## 🎯 Quick Start (3 Easy Steps)

### Step 1: Start the Service
1. **Double-click** on `start_webhook_service.bat`
2. Wait for the service to start (you'll see "Service will be available at...")
3. **Don't close this window** - keep it running!

### Step 2: Open the Testing Interface
1. Open your web browser
2. Go to: `http://localhost:5000`
3. You'll see a beautiful testing interface!

### Step 3: Test Your Integration
1. **Check Service Health** - Click the "Check Service Health" button first
2. **Choose a Test Scenario** - Click on buttons like "Subscription Created" or "Payment Success"
3. **Send Test** - Click "🚀 Send Webhook" to test
4. **Check Results** - Look at the response to see if it worked!

## 🧪 Available Test Scenarios

| Scenario | What It Tests |
|----------|---------------|
| **Subscription Created** | When a customer subscribes to a plan |
| **Payment Success** | When a payment is processed successfully |
| **Subscription Cancelled** | When a customer cancels their subscription |
| **Payment Failed** | When a payment fails |
| **Custom Event** | Your own custom webhook data |

## 🎨 What You'll See

### ✅ Success (Green)
- Your webhook is working correctly!
- Data was processed and sent to Shopify

### ❌ Error (Red)
- Something went wrong
- Check the error message for details

### 🔄 Loading (Blue)
- Test is in progress
- Please wait...

## 🔧 Common Issues & Solutions

### "Cannot connect to service"
**Solution:** Make sure `start_webhook_service.bat` is running

### "Service health check failed"
**Solution:** 
1. Close the service window
2. Double-click `start_webhook_service.bat` again
3. Wait for it to fully start

### "Webhook failed"
**Solution:**
1. Check if your `.env` file is configured correctly
2. Verify your Shopify API credentials
3. Make sure your internet connection is working

## 📱 Testing Different Scenarios

### For Subscription Testing:
1. Click "Subscription Created"
2. Click "🚀 Send Webhook"
3. Check if a new order appears in your Shopify store

### For Payment Testing:
1. Click "Payment Success"
2. Click "🚀 Send Webhook"
3. Verify the payment is recorded correctly

### For Custom Testing:
1. Click "Custom Event"
2. Modify the JSON data as needed
3. Click "🚀 Send Webhook"

## 🛡️ Security Notes

- **Webhook Secret**: Add your secret key for secure testing
- **Local Testing**: This runs on your computer only (localhost)
- **Safe Environment**: No real payments are processed during testing

## 📞 Need Help?

1. **Check the service window** for error messages
2. **Look at the response section** in the web interface
3. **Try different test scenarios** to isolate the issue
4. **Restart the service** if something seems stuck

## 🎉 Success Indicators

✅ **Service Health**: Green dot and "Service is healthy"  
✅ **Webhook Response**: "Webhook sent successfully!"  
✅ **Shopify**: New orders/data appear in your Shopify admin  

---

**Remember**: Keep the `start_webhook_service.bat` window open while testing!

**Pro Tip**: Bookmark `http://localhost:5000` for easy access to the testing interface.