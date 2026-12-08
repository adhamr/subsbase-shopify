# Production Deployment Guide

This guide covers deploying your Subsbase-Shopify webhook service to production.

## Pre-Deployment Checklist

### ✅ Environment Setup
- [ ] Copy `.env.production` to `.env` and fill in real credentials
- [ ] Test all API connections (Supabase, Shopify)
- [ ] Verify webhook signature validation works
- [ ] Run all tests successfully
- [ ] Set up SSL certificates (for HTTPS)

### ✅ Security Review
- [ ] All secrets are stored securely (not in code)
- [ ] Webhook signatures are validated
- [ ] Rate limiting is enabled
- [ ] HTTPS is enforced
- [ ] Firewall rules are configured
- [ ] Access logs are enabled

### ✅ Performance Optimization
- [ ] Connection pooling is configured
- [ ] Caching is enabled where appropriate
- [ ] Resource limits are set
- [ ] Load balancing is configured (if needed)

## Deployment Options

### Option 1: Heroku (Recommended for beginners)

1. **Install Heroku CLI**:
   ```bash
   # Download from https://devcenter.heroku.com/articles/heroku-cli
   ```

2. **Create Heroku app**:
   ```bash
   heroku create your-webhook-service
   ```

3. **Set environment variables**:
   ```bash
   heroku config:set SUPABASE_URL=your_url
   heroku config:set SUPABASE_SERVICE_ROLE_KEY=your_key
   heroku config:set SUBBASE_WEBHOOK_SECRET=your_secret
   heroku config:set SHOPIFY_API_KEY=your_key
   heroku config:set SHOPIFY_API_SECRET=your_secret
   heroku config:set SHOPIFY_ACCESS_TOKEN=your_token
   heroku config:set SHOPIFY_SHOP_DOMAIN=your_domain
   ```

4. **Deploy**:
   ```bash
   git add .
   git commit -m "Production deployment"
   git push heroku main
   ```

5. **Scale the service**:
   ```bash
   heroku ps:scale web=1
   ```

### Option 2: Railway

1. **Connect GitHub repository** to Railway
2. **Set environment variables** in Railway dashboard
3. **Deploy automatically** on git push

### Option 3: DigitalOcean App Platform

1. **Create new app** from GitHub repository
2. **Configure environment variables**
3. **Set up custom domain** (optional)
4. **Deploy**

### Option 4: Docker + VPS

1. **Build Docker image**:
   ```bash
   docker build -t webhook-service .
   ```

2. **Run container**:
   ```bash
   docker run -d \
     --name webhook-service \
     --env-file .env \
     -p 5000:5000 \
     webhook-service
   ```

3. **Set up reverse proxy** (nginx):
   ```nginx
   server {
       listen 80;
       server_name your-domain.com;
       return 301 https://$server_name$request_uri;
   }
   
   server {
       listen 443 ssl;
       server_name your-domain.com;
       
       ssl_certificate /path/to/cert.pem;
       ssl_certificate_key /path/to/key.pem;
       
       location / {
           proxy_pass http://localhost:5000;
           proxy_set_header Host $host;
           proxy_set_header X-Real-IP $remote_addr;
           proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
           proxy_set_header X-Forwarded-Proto $scheme;
       }
   }
   ```

## Post-Deployment Setup

### 1. Configure Domain and SSL

```bash
# For Let's Encrypt SSL (free)
sudo certbot --nginx -d your-domain.com
```

### 2. Set Up Monitoring

1. **Health checks**:
   ```bash
   # Add to crontab for regular health checks
   */5 * * * * curl -f https://your-domain.com/health || echo "Service down" | mail -s "Alert" admin@yourcompany.com
   ```

2. **Log monitoring**:
   ```bash
   # Set up log rotation
   sudo logrotate -f /etc/logrotate.d/webhook-service
   ```

3. **Uptime monitoring**:
   - Use services like UptimeRobot, Pingdom, or StatusCake
   - Monitor: `https://your-domain.com/health`

### 3. Configure Backup

1. **Database backups** (automated via Supabase)
2. **Application logs backup**:
   ```bash
   # Daily backup script
   #!/bin/bash
   DATE=$(date +%Y%m%d)
   tar -czf /backups/logs-$DATE.tar.gz /app/logs/
   find /backups -name "logs-*.tar.gz" -mtime +30 -delete
   ```

### 4. Set Up Alerts

1. **Error rate alerts**
2. **Response time alerts**
3. **Service availability alerts**
4. **Disk space alerts**

## Environment Variables Checklist

### Required Variables
```bash
# Supabase
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_SERVICE_ROLE_KEY=your_service_role_key

# Subsbase
SUBBASE_WEBHOOK_SECRET=your_webhook_secret

# Shopify
SHOPIFY_API_KEY=your_api_key
SHOPIFY_API_SECRET=your_api_secret
SHOPIFY_ACCESS_TOKEN=your_access_token
SHOPIFY_SHOP_DOMAIN=your-store.myshopify.com

# Service
FLASK_ENV=production
PORT=5000
```

### Optional but Recommended
```bash
# Logging
LOG_LEVEL=INFO
LOG_FILE=logs/webhook_service.log

# Performance
MAX_WORKERS=10
RETRY_ATTEMPTS=3

# Security
RATE_LIMIT_PER_MINUTE=60
```

## Testing Production Deployment

### 1. Health Check
```bash
curl https://your-domain.com/health
# Expected: {"status": "healthy", "service": "subbase-shopify-webhook"}
```

### 2. Webhook Endpoint
```bash
curl -X POST https://your-domain.com/webhook/subbase \
  -H "Content-Type: application/json" \
  -H "X-Subbase-Signature: sha256=invalid" \
  -d '{"test": "data"}'
# Expected: 401 - Invalid signature (this is correct!)
```

### 3. Load Testing
```bash
# Install Apache Bench
apt-get install apache2-utils

# Test with 100 requests, 10 concurrent
ab -n 100 -c 10 https://your-domain.com/health
```

## Monitoring and Maintenance

### Daily Checks
- [ ] Service is responding to health checks
- [ ] No critical errors in logs
- [ ] Webhook events are being processed
- [ ] Shopify orders are being created

### Weekly Checks
- [ ] Review error logs and patterns
- [ ] Check disk space and resource usage
- [ ] Verify backup integrity
- [ ] Update dependencies if needed

### Monthly Checks
- [ ] Security audit
- [ ] Performance review
- [ ] Cost optimization
- [ ] Documentation updates

## Troubleshooting

### Common Issues

1. **Service won't start**:
   ```bash
   # Check logs
   tail -f logs/webhook_service.log
   
   # Verify environment variables
   env | grep -E "(SUPABASE|SHOPIFY|SUBBASE)"
   ```

2. **Webhook signature failures**:
   ```bash
   # Verify secret matches in Subsbase and environment
   echo $SUBBASE_WEBHOOK_SECRET
   ```

3. **Shopify API errors**:
   ```bash
   # Test Shopify connection
   python test_shopify_credentials.py
   ```

4. **Database connection issues**:
   ```bash
   # Test Supabase connection
   python test_supabase_connection.py
   ```

### Emergency Procedures

1. **Service Down**:
   ```bash
   # Quick restart
   sudo systemctl restart webhook-service
   
   # Or for Docker
   docker restart webhook-service
   ```

2. **High Error Rate**:
   ```bash
   # Check recent logs
   tail -100 logs/webhook_service.log | grep ERROR
   
   # Temporarily disable webhook in Subsbase if needed
   ```

3. **Database Issues**:
   ```bash
   # Check Supabase status
   curl https://status.supabase.com/
   
   # Verify connection
   python test_database_operations.py
   ```

## Security Best Practices

1. **Regular Updates**:
   - Keep dependencies updated
   - Monitor security advisories
   - Apply OS security patches

2. **Access Control**:
   - Use strong passwords
   - Enable 2FA where possible
   - Limit API key permissions
   - Regular access reviews

3. **Monitoring**:
   - Log all webhook requests
   - Monitor for unusual patterns
   - Set up intrusion detection
   - Regular security scans

## Performance Optimization

1. **Caching**:
   - Cache Shopify product data
   - Cache customer information
   - Use Redis for session storage

2. **Database**:
   - Optimize queries
   - Use connection pooling
   - Regular maintenance

3. **Application**:
   - Use async processing
   - Implement circuit breakers
   - Optimize payload sizes

---

## Quick Commands Reference

```bash
# Check service status
curl https://your-domain.com/health

# View recent logs
tail -f logs/webhook_service.log

# Test webhook endpoint
python test_webhook.py

# Restart service (systemd)
sudo systemctl restart webhook-service

# Check resource usage
top -p $(pgrep -f webhook_service)
```

**Your production URL**: `https://your-domain.com/webhook/subbase`  
**Health check**: `https://your-domain.com/health`  
**Admin interface**: `https://your-domain.com/` (webhook tester)