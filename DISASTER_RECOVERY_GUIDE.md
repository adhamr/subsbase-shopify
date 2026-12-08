# Disaster Recovery Guide

## Overview

This guide provides comprehensive procedures for disaster recovery of the Subsbase-Shopify webhook service. It covers backup strategies, recovery procedures, and business continuity planning.

## Table of Contents

1. [Backup Strategy](#backup-strategy)
2. [Recovery Procedures](#recovery-procedures)
3. [Emergency Contacts](#emergency-contacts)
4. [Recovery Time Objectives](#recovery-time-objectives)
5. [Testing Procedures](#testing-procedures)
6. [Preventive Measures](#preventive-measures)

## Backup Strategy

### Automated Backups

```bash
# Create daily backup
python backup_recovery.py --backup

# Schedule with cron (Linux/Mac)
0 2 * * * /path/to/python /path/to/backup_recovery.py --backup

# Schedule with Task Scheduler (Windows)
# Create a scheduled task to run backup_recovery.py daily at 2 AM
```

### Backup Components

1. **Application Code**
   - All Python files
   - Configuration files
   - Documentation

2. **Database**
   - Supabase schema export
   - Local SQLite files
   - Database connection configurations

3. **Logs**
   - Application logs
   - Error logs
   - Monitoring logs

4. **Configuration**
   - Environment variables (sanitized)
   - Service configurations
   - SSL certificates

### Backup Locations

- **Local**: `./backups/` directory
- **Remote**: AWS S3 (configurable)
- **Offsite**: Cloud storage backup

## Recovery Procedures

### Scenario 1: Application Failure

**Symptoms:**
- Service not responding
- HTTP 500 errors
- Application crashes

**Recovery Steps:**

1. **Immediate Response (5 minutes)**
   ```bash
   # Check service status
   python monitoring.py --check
   
   # Restart service
   python webhook_service.py
   ```

2. **If restart fails:**
   ```bash
   # Restore from latest backup
   python backup_recovery.py --list
   python backup_recovery.py --restore backup_file.tar.gz
   
   # Follow restoration instructions
   # Test service functionality
   python test_webhook.py
   ```

### Scenario 2: Database Corruption

**Symptoms:**
- Database connection errors
- Data inconsistencies
- SQL errors

**Recovery Steps:**

1. **Assess Damage**
   ```bash
   # Test database connection
   python test_supabase_connection.py
   python test_database_operations.py
   ```

2. **Restore Database**
   ```bash
   # Restore from backup
   python backup_recovery.py --restore latest_backup.tar.gz
   
   # Re-run database schema
   # (Connect to Supabase and run create_all_tables.sql)
   ```

3. **Verify Data Integrity**
   ```bash
   # Run comprehensive tests
   python test_database_operations.py
   ```

### Scenario 3: Complete System Failure

**Symptoms:**
- Server hardware failure
- Complete data loss
- Infrastructure unavailable

**Recovery Steps:**

1. **Setup New Environment (30 minutes)**
   ```bash
   # On new server/instance
   git clone <repository>
   cd SUBSBASE_SHOPIFY
   
   # Install dependencies
   pip install -r requirements.txt
   ```

2. **Restore from Backup (15 minutes)**
   ```bash
   # Download latest backup from remote storage
   # Extract and restore
   python backup_recovery.py --restore remote_backup.tar.gz
   ```

3. **Reconfigure Environment (15 minutes)**
   ```bash
   # Copy production environment variables
   cp restored/config/.env.production .env
   
   # Update any changed URLs/endpoints
   # Update DNS if necessary
   ```

4. **Verify and Test (10 minutes)**
   ```bash
   # Test all functionality
   python test_webhook.py
   python test_supabase_connection.py
   python test_database_operations.py
   
   # Start monitoring
   python monitoring.py --daemon
   ```

### Scenario 4: Security Breach

**Symptoms:**
- Unauthorized access detected
- Suspicious activity in logs
- Data integrity concerns

**Recovery Steps:**

1. **Immediate Isolation (2 minutes)**
   ```bash
   # Stop service immediately
   # Disconnect from network if necessary
   ```

2. **Assess Breach (15 minutes)**
   ```bash
   # Review logs for suspicious activity
   grep -i "error\|unauthorized\|failed" *.log
   
   # Check file integrity
   # Review database for unauthorized changes
   ```

3. **Clean Recovery (30 minutes)**
   ```bash
   # Restore from known good backup (before breach)
   python backup_recovery.py --restore clean_backup.tar.gz
   
   # Regenerate all secrets and keys
   # Update all passwords
   # Revoke and reissue API keys
   ```

4. **Strengthen Security (60 minutes)**
   ```bash
   # Update all dependencies
   pip install --upgrade -r requirements.txt
   
   # Review and update security configurations
   # Implement additional monitoring
   # Update firewall rules
   ```

## Emergency Contacts

### Primary Contacts

- **System Administrator**: [Your Name] - [Phone] - [Email]
- **Database Administrator**: [DBA Name] - [Phone] - [Email]
- **Security Officer**: [Security Contact] - [Phone] - [Email]

### Vendor Contacts

- **Supabase Support**: support@supabase.io
- **Shopify Partner Support**: partners@shopify.com
- **Cloud Provider Support**: [Your cloud provider support]

### Escalation Matrix

| Time | Contact Level | Action |
|------|---------------|--------|
| 0-15 min | On-call Engineer | Initial response |
| 15-30 min | Team Lead | Escalation if unresolved |
| 30-60 min | Manager | Business impact assessment |
| 60+ min | Executive | Customer communication |

## Recovery Time Objectives (RTO)

| Scenario | Target RTO | Maximum RTO |
|----------|------------|-------------|
| Application Restart | 5 minutes | 15 minutes |
| Database Recovery | 30 minutes | 2 hours |
| Complete System Recovery | 1 hour | 4 hours |
| Security Breach Recovery | 2 hours | 8 hours |

## Recovery Point Objectives (RPO)

- **Daily Backups**: Maximum 24 hours of data loss
- **Real-time Replication**: Maximum 1 hour of data loss (if configured)
- **Critical Transactions**: Maximum 15 minutes of data loss

## Testing Procedures

### Monthly Backup Tests

```bash
# Test backup creation
python backup_recovery.py --backup

# Test backup restoration (in test environment)
python backup_recovery.py --restore test_backup.tar.gz

# Verify restored system functionality
python test_webhook.py
```

### Quarterly Disaster Recovery Drills

1. **Simulate Complete Failure**
   - Stop all services
   - Simulate data loss
   - Follow complete recovery procedures

2. **Document Results**
   - Record actual recovery times
   - Identify improvement areas
   - Update procedures as needed

3. **Team Training**
   - Review procedures with team
   - Practice emergency responses
   - Update contact information

## Preventive Measures

### Monitoring and Alerting

```bash
# Continuous monitoring
python monitoring.py --daemon

# Set up alerts for:
# - Service downtime
# - High error rates
# - Database connectivity issues
# - Disk space warnings
# - Memory usage spikes
```

### Regular Maintenance

1. **Weekly Tasks**
   - Review logs for errors
   - Check backup integrity
   - Monitor system performance

2. **Monthly Tasks**
   - Update dependencies
   - Review security configurations
   - Test disaster recovery procedures

3. **Quarterly Tasks**
   - Full disaster recovery drill
   - Review and update documentation
   - Security audit

### Health Checks

```bash
# Automated health checks
curl -f http://localhost:5000/health || echo "Service down!"

# Database connectivity
python test_supabase_connection.py

# End-to-end functionality
python test_webhook.py
```

## Communication Plan

### Internal Communication

1. **Incident Declaration**
   - Notify team via Slack/Teams
   - Create incident ticket
   - Start incident log

2. **Status Updates**
   - Every 15 minutes during active incident
   - Include current status and ETA
   - Document actions taken

3. **Resolution Communication**
   - Confirm service restoration
   - Provide incident summary
   - Schedule post-mortem if needed

### External Communication

1. **Customer Notification**
   - If service impact > 30 minutes
   - Use status page or direct communication
   - Provide regular updates

2. **Partner Notification**
   - Notify Shopify if integration affected
   - Inform Supabase of any database issues
   - Update third-party service providers

## Post-Incident Procedures

### Immediate Actions (Within 24 hours)

1. **Service Verification**
   - Confirm full functionality
   - Run comprehensive tests
   - Monitor for recurring issues

2. **Data Integrity Check**
   - Verify no data loss
   - Check transaction consistency
   - Validate backup integrity

### Follow-up Actions (Within 1 week)

1. **Root Cause Analysis**
   - Investigate incident cause
   - Document findings
   - Identify prevention measures

2. **Process Improvement**
   - Update procedures based on lessons learned
   - Improve monitoring and alerting
   - Enhance backup strategies

3. **Documentation Update**
   - Update this disaster recovery guide
   - Revise operational procedures
   - Update team training materials

## Appendix

### Quick Reference Commands

```bash
# Emergency service restart
python webhook_service.py

# Create emergency backup
python backup_recovery.py --backup

# List available backups
python backup_recovery.py --list

# Restore from backup
python backup_recovery.py --restore backup_file.tar.gz

# Check service health
python monitoring.py --check

# Run all tests
python test_webhook.py && python test_supabase_connection.py && python test_database_operations.py
```

### Important File Locations

- **Application**: `webhook_service.py`
- **Configuration**: `.env`, `.env.production`
- **Logs**: `*.log`, `logs/`
- **Backups**: `backups/`
- **Tests**: `test_*.py`
- **Documentation**: `*.md`

### Recovery Checklist

- [ ] Service stopped safely
- [ ] Backup identified and verified
- [ ] Restoration completed
- [ ] Configuration updated
- [ ] Environment variables set
- [ ] Database connectivity verified
- [ ] All tests passing
- [ ] Monitoring restarted
- [ ] Stakeholders notified
- [ ] Incident documented

---

**Last Updated**: [Current Date]
**Version**: 1.0
**Next Review**: [Date + 3 months]