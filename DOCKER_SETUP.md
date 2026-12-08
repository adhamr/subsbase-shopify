# Docker Setup for Subsbase Webhook Service

This guide will help you containerize and run the Subsbase webhook service using Docker.

## Prerequisites

### 1. Install Docker Desktop

**For Windows:**
1. Download Docker Desktop from: https://www.docker.com/products/docker-desktop/
2. Run the installer and follow the setup wizard
3. Restart your computer when prompted
4. Launch Docker Desktop and complete the initial setup
5. Verify installation by opening PowerShell and running:
   ```powershell
   docker --version
   docker-compose --version
   ```

### 2. Environment Variables

Ensure your `.env` file contains all required variables:
```env
# Supabase Configuration
SUPABASE_URL=your_supabase_url
SUPABASE_SERVICE_ROLE_KEY=your_service_role_key

# Shopify Configuration
SHOPIFY_API_KEY=your_api_key
SHOPIFY_API_SECRET=your_api_secret
SHOPIFY_ACCESS_TOKEN=your_access_token
SHOPIFY_SHOP_DOMAIN=your_shop_domain

# Webhook Configuration
SUBSBASE_WEBHOOK_SECRET=your_webhook_secret
SUBSBASE_API_KEY=your_api_key
```

## Building the Docker Image

### Option 1: Using PowerShell Script
```powershell
.\build-docker.ps1
```

### Option 2: Manual Build
```powershell
docker build -t subsbase-webhook:latest .
```

## Running the Container

### Option 1: Using Docker Compose (Recommended)
```powershell
# Start the service
docker-compose up -d

# View logs
docker-compose logs -f webhook-service

# Stop the service
docker-compose down
```

### Option 2: Using Docker Run
```powershell
docker run -d \
  --name subsbase-webhook \
  -p 5001:5001 \
  --env-file .env \
  subsbase-webhook:latest
```

## Useful Docker Commands

### Container Management
```powershell
# List running containers
docker ps

# View container logs
docker logs -f subsbase-webhook

# Stop container
docker stop subsbase-webhook

# Remove container
docker rm subsbase-webhook

# Execute commands in running container
docker exec -it subsbase-webhook /bin/bash
```

### Image Management
```powershell
# List images
docker images

# Remove image
docker rmi subsbase-webhook:latest

# Build without cache
docker build --no-cache -t subsbase-webhook:latest .
```

## Health Check

The container includes a health check that monitors the service:
```powershell
# Check container health
docker inspect --format='{{.State.Health.Status}}' subsbase-webhook
```

## Troubleshooting

### Common Issues

1. **Port already in use:**
   ```powershell
   # Find process using port 5001
   netstat -ano | findstr :5001
   # Kill the process (replace PID with actual process ID)
   taskkill /PID <PID> /F
   ```

2. **Environment variables not loading:**
   - Ensure `.env` file exists in the project root
   - Check file encoding (should be UTF-8)
   - Verify variable names match exactly

3. **Container fails to start:**
   ```powershell
   # Check container logs for errors
   docker logs subsbase-webhook
   ```

4. **Build fails:**
   ```powershell
   # Clean Docker cache
   docker system prune -f
   # Rebuild without cache
   docker build --no-cache -t subsbase-webhook:latest .
   ```

## Production Deployment

For production deployment, consider:

1. **Use multi-stage builds** for smaller images
2. **Set resource limits** in docker-compose.yml:
   ```yaml
   deploy:
     resources:
       limits:
         cpus: '0.5'
         memory: 512M
   ```
3. **Use secrets management** instead of .env files
4. **Set up monitoring** and log aggregation
5. **Configure reverse proxy** (nginx, traefik)

## Service URLs

- **Webhook Service:** http://localhost:5001
- **Health Check:** http://localhost:5001/health
- **Redis (if enabled):** localhost:6379

## File Structure

```
.
├── Dockerfile              # Container definition
├── docker-compose.yml      # Multi-service orchestration
├── .dockerignore           # Files to exclude from build
├── build-docker.ps1        # Build script
├── requirements.txt        # Python dependencies
├── subsbase_webhook_service.py  # Main application
├── .env                    # Environment variables
└── logs/                   # Log directory (mounted)
```

## Next Steps

1. Install Docker Desktop if not already installed
2. Verify your `.env` file has all required variables
3. Run `docker build -t subsbase-webhook:latest .` to build the image
4. Use `docker-compose up -d` to start the service
5. Test the webhook endpoint at http://localhost:5001

For any issues, check the container logs and ensure all environment variables are properly configured.