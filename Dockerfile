# =============================================================================
# Multi-stage Dockerfile for Subsbase GraphQL Webhook Service
# =============================================================================

# -----------------------------------------------------------------------------
# Stage 1: Build stage for dependencies and compilation
# -----------------------------------------------------------------------------
FROM python:3.11-slim as builder

# Set build arguments for flexibility
ARG PYTHON_VERSION=3.11
ARG APP_ENV=production

# Set environment variables for build optimization
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Install build dependencies and security updates
RUN apt-get update && apt-get install -y --no-install-recommends \
    # Build essentials for compiling Python packages
    gcc \
    g++ \
    make \
    # Network tools for health checks and debugging
    curl \
    wget \
    # Git for potential package installations
    git \
    # Security and system utilities
    ca-certificates \
    && apt-get upgrade -y \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# Create virtual environment for better dependency isolation
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copy requirements file for dependency installation
COPY requirements.txt /tmp/requirements.txt

# Install Python dependencies with optimizations
RUN pip install --upgrade pip setuptools wheel && \
    pip install --no-cache-dir -r /tmp/requirements.txt && \
    # Clean up temporary files
    rm -rf /tmp/* /var/tmp/*

# -----------------------------------------------------------------------------
# Stage 2: Production runtime stage
# -----------------------------------------------------------------------------
FROM python:3.11-slim as runtime

# Set production environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app \
    APP_ENV=production \
    FLASK_ENV=production \
    # Security hardening
    PYTHONHASHSEED=random

# Install only runtime dependencies and security updates
RUN apt-get update && apt-get install -y --no-install-recommends \
    # Essential runtime libraries
    libc6 \
    libssl3 \
    # Network utilities for health checks
    curl \
    # Process management
    dumb-init \
    # Security updates
    && apt-get upgrade -y \
    # Clean up package cache
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean \
    # Remove unnecessary packages
    && apt-get autoremove -y

# Copy virtual environment from builder stage
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Create application directory with proper permissions
WORKDIR /app

# Create non-root user for security (following principle of least privilege)
RUN groupadd -r webhook --gid=1000 && \
    useradd -r -g webhook --uid=1000 --home-dir=/app --shell=/bin/bash webhook && \
    # Create necessary directories
    mkdir -p /app/logs /app/tmp && \
    # Set proper ownership and permissions
    chown -R webhook:webhook /app && \
    chmod -R 755 /app

# Copy application files with proper ownership
COPY --chown=webhook:webhook subsbase_webhook_service.py ./
COPY --chown=webhook:webhook graphql_service.py ./
COPY --chown=webhook:webhook subsbase_schema.graphql ./

# Copy configuration files (excluding sensitive .env files for security)
COPY --chown=webhook:webhook .env.example ./
COPY --chown=webhook:webhook *.sql ./
COPY --chown=webhook:webhook *.json ./

# Copy documentation and guides
COPY --chown=webhook:webhook *.md ./

# Create logs directory with proper permissions
RUN mkdir -p /app/logs && \
    chown -R webhook:webhook /app/logs && \
    chmod 755 /app/logs

# Switch to non-root user for security
USER webhook

# Set up proper signal handling and process management
ENTRYPOINT ["dumb-init", "--"]

# Expose application port
EXPOSE 5001

# Add comprehensive health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
    CMD curl -f http://localhost:5001/health || exit 1

# Add labels for better container management and documentation
LABEL maintainer="Subsbase Webhook Service" \
      version="1.0.0" \
      description="Subsbase GraphQL Webhook Service with Shopify Integration" \
      org.opencontainers.image.title="Subsbase Webhook Service" \
      org.opencontainers.image.description="Secure webhook service for Subsbase payment confirmations with GraphQL API" \
      org.opencontainers.image.vendor="Subsbase" \
      org.opencontainers.image.version="1.0.0" \
      org.opencontainers.image.schema-version="1.0"

# -----------------------------------------------------------------------------
# Runtime Configuration and Startup
# -----------------------------------------------------------------------------

# Set default command with proper error handling and logging
CMD ["python", "-u", "subsbase_webhook_service.py"]

# Alternative commands for different deployment scenarios:
# Development mode:
# CMD ["python", "-u", "subsbase_webhook_service.py", "--debug"]
# 
# Production with Gunicorn:
# CMD ["gunicorn", "--bind", "0.0.0.0:5001", "--workers", "4", "--timeout", "120", "subsbase_webhook_service:app"]
#
# Production with uWSGI:
# CMD ["uwsgi", "--http", "0.0.0.0:5001", "--module", "subsbase_webhook_service:app", "--processes", "4"]