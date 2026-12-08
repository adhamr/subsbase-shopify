# Docker Deployment Guide for Subsbase Webhook Service

## Overview

This guide provides comprehensive instructions for building, deploying, and managing the Subsbase GraphQL Webhook Service using Docker. The configuration follows security best practices, performance optimizations, and maintainability standards.

## 🏗️ Architecture

### Multi-Stage Dockerfile
- **Builder Stage**: Compiles dependencies and creates optimized virtual environment
- **Runtime Stage**: Minimal production image with only necessary components
- **Security**: Non-root user, minimal attack surface, security hardening

### Docker Compose Services
- **webhook-service**: Production-ready main service
- **webhook-service-dev**: Development service with live reloading
- **redis**: Caching and session management
- **postgres**: Optional database for local development

## 🚀 Quick Start

### Prerequisites
```bash
# Ensure Docker and Docker Compose are installed
docker --version
docker-compose --version

# Clone the repository and navigate to the project directory
cd SUBSBASE_SHOPIFY
```

### Environment Setup
```bash
# Copy environment template
cp .env.example .env

# Edit .env file with your configuration
# Required variables:
# - SUPABASE_URL
# - SUPABASE_SERVICE_ROLE_KEY
# - SHOPIFY_API_KEY
# - SHOPIFY_API_SECRET
# - SHOPIFY_ACCESS_TOKEN
# - SHOPIFY_SHOP_DOMAIN
# - SUBSBASE_WEBHOOK_SECRET
# - SUBSBASE_API_KEY
# - JWT_SECRET_KEY
```

### Production Deployment
```bash
# Build and start the production service
docker-compose up -d webhook-service redis

# Check service status
docker-compose ps

# View logs
docker-compose logs -f webhook-service
```

### Development Setup
```bash
# Start development environment with live reloading
docker-compose --profile development up -d webhook-service-dev redis

# Access development service at http://localhost:5002
```

## 📋 Deployment Configurations

### Production Deployment
```bash
# Full production stack
docker-compose up -d

# Production with database
docker-compose --profile database up -d

# Scale the webhook service
docker-compose up -d --scale webhook-service=3
```

### Development Deployment
```bash
# Development with live reloading
docker-compose --profile development up -d

# Development with database
docker-compose --profile development --profile database up -d
```

### Cache-Only Deployment
```bash
# Just webhook service and Redis
docker-compose --profile cache up -d webhook-service redis
```

## 🔧 Configuration Options

### Environment Variables

#### Required Variables
```env
# Supabase Configuration
SUPABASE_URL=your_supabase_url
SUPABASE_SERVICE_ROLE_KEY=your_service_role_key

# Shopify Configuration
SHOPIFY_API_KEY=your_shopify_api_key
SHOPIFY_API_SECRET=your_shopify_api_secret
SHOPIFY_ACCESS_TOKEN=your_shopify_access_token
SHOPIFY_SHOP_DOMAIN=your_shop_domain

# Subsbase Configuration
SUBSBASE_WEBHOOK_SECRET=your_webhook_secret
SUBSBASE_API_KEY=your_api_key

# Security
JWT_SECRET_KEY=your_jwt_secret_key
```

#### Optional Variables
```env
# Redis Configuration
REDIS_PASSWORD=your_redis_password

# PostgreSQL Configuration (for local development)
POSTGRES_DB=subsbase
POSTGRES_USER=subsbase
POSTGRES_PASSWORD=your_postgres_password

# Application Configuration
FLASK_ENV=production
APP_ENV=production
PORT=5001
```

### Resource Limits

#### Production Limits
```yaml
# Webhook Service
CPU: 1.0 cores (limit), 0.5 cores (reservation)
Memory: 512MB (limit), 256MB (reservation)

# Redis
CPU: 0.5 cores (limit), 0.1 cores (reservation)
Memory: 256MB (limit), 64MB (reservation)

# PostgreSQL
CPU: 1.0 cores (limit), 0.2 cores (reservation)
Memory: 512MB (limit), 128MB (reservation)
```

## 🛡️ Security Features

### Container Security
- **Non-root user**: All services run as non-privileged users
- **No new privileges**: Prevents privilege escalation
- **Minimal base images**: Alpine Linux for reduced attack surface
- **Security updates**: Automatic security patches during build

### Network Security
- **Isolated network**: Services communicate through dedicated network
- **Port exposure**: Only necessary ports exposed to host
- **Internal communication**: Services communicate internally without external exposure

### Data Security
- **Environment isolation**: Sensitive data in environment variables
- **Volume permissions**: Proper file permissions and ownership
- **Secret management**: Passwords and keys properly managed

## 📊 Monitoring and Health Checks

### Health Check Endpoints
```bash
# Check webhook service health
curl http://localhost:5001/health

# Check Redis health
docker-compose exec redis redis-cli ping

# Check PostgreSQL health (if using database profile)
docker-compose exec postgres pg_isready
```

### Monitoring Commands
```bash
# View service status
docker-compose ps

# View resource usage
docker stats

# View logs
docker-compose logs -f [service_name]

# Follow specific service logs
docker-compose logs -f webhook-service
docker-compose logs -f redis
```

## 🔄 Maintenance Operations

### Updates and Rebuilds
```bash
# Rebuild services after code changes
docker-compose build --no-cache

# Update and restart services
docker-compose down
docker-compose pull
docker-compose up -d

# Rolling update (zero downtime)
docker-compose up -d --force-recreate --no-deps webhook-service
```

### Backup Operations
```bash
# Backup Redis data
docker-compose exec redis redis-cli BGSAVE

# Backup PostgreSQL data
docker-compose exec postgres pg_dump -U subsbase subsbase > backup.sql

# Backup logs
docker cp subsbase-webhook-service:/app/logs ./logs-backup
```

### Cleanup Operations
```bash
# Stop and remove containers
docker-compose down

# Remove volumes (WARNING: This deletes data)
docker-compose down -v

# Clean up unused images and containers
docker system prune -a

# Remove specific volumes
docker volume rm subsbase-redis-data
docker volume rm subsbase-postgres-data
```

## 🚨 Troubleshooting

### Common Issues

#### Service Won't Start
```bash
# Check logs for errors
docker-compose logs webhook-service

# Verify environment variables
docker-compose config

# Check port conflicts
netstat -tulpn | grep :5001
```

#### Database Connection Issues
```bash
# Check PostgreSQL status
docker-compose exec postgres pg_isready

# Test database connection
docker-compose exec postgres psql -U subsbase -d subsbase -c "SELECT 1;"

# Check network connectivity
docker-compose exec webhook-service ping postgres
```

#### Redis Connection Issues
```bash
# Check Redis status
docker-compose exec redis redis-cli ping

# Test Redis authentication
docker-compose exec redis redis-cli -a your_password ping

# Check Redis logs
docker-compose logs redis
```

### Performance Issues
```bash
# Monitor resource usage
docker stats

# Check container limits
docker inspect subsbase-webhook-service | grep -A 10 "Resources"

# Analyze logs for bottlenecks
docker-compose logs webhook-service | grep -i "slow\|timeout\|error"
```

## 🔧 Advanced Configuration

### Custom Build Arguments
```bash
# Build with specific Python version
docker-compose build --build-arg PYTHON_VERSION=3.11 webhook-service

# Build for different environment
docker-compose build --build-arg APP_ENV=staging webhook-service
```

### Production Optimizations
```bash
# Use production WSGI server
# Uncomment Gunicorn command in Dockerfile
docker-compose build webhook-service

# Enable Redis persistence
# Modify redis command in docker-compose.yml
command: redis-server --appendonly yes --save 900 1 --save 300 10
```

### Development Optimizations
```bash
# Enable debug mode
export FLASK_DEBUG=1
docker-compose --profile development up -d

# Mount source code for live reloading
# Already configured in webhook-service-dev
```

## 📈 Scaling and Load Balancing

### Horizontal Scaling
```bash
# Scale webhook service
docker-compose up -d --scale webhook-service=3

# Use load balancer (nginx example)
# Add nginx service to docker-compose.yml
```

### Vertical Scaling
```yaml
# Increase resource limits in docker-compose.yml
deploy:
  resources:
    limits:
      cpus: '2.0'
      memory: 1G
```

## 🔐 Security Best Practices

### Container Security
1. **Regular Updates**: Keep base images and dependencies updated
2. **Minimal Privileges**: Run containers as non-root users
3. **Network Isolation**: Use custom networks for service communication
4. **Secret Management**: Use Docker secrets or external secret management

### Application Security
1. **Environment Variables**: Store sensitive data in environment variables
2. **HTTPS**: Use HTTPS in production with proper certificates
3. **Authentication**: Implement proper JWT authentication
4. **Input Validation**: Validate all inputs and sanitize data

### Monitoring Security
1. **Log Analysis**: Monitor logs for security events
2. **Health Checks**: Implement comprehensive health checks
3. **Resource Monitoring**: Monitor resource usage for anomalies
4. **Access Control**: Implement proper access controls and audit logs

## 📞 Support and Documentation

### Additional Resources
- [Docker Documentation](https://docs.docker.com/)
- [Docker Compose Documentation](https://docs.docker.com/compose/)
- [GraphQL Integration Guide](./GRAPHQL_INTEGRATION_GUIDE.md)
- [Subsbase API Documentation](https://docs.subsbase.com/)

### Getting Help
1. Check the logs: `docker-compose logs -f webhook-service`
2. Verify configuration: `docker-compose config`
3. Test connectivity: Use health check endpoints
4. Review this guide for common solutions

---

**Note**: This deployment guide assumes you have proper environment variables configured and necessary API keys from Supabase, Shopify, and Subsbase. Always test in a development environment before deploying to production.