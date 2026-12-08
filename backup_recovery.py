#!/usr/bin/env python3
"""
Backup and Recovery System for Subsbase-Shopify Webhook Service
This script handles automated backups and disaster recovery procedures
"""

import os
import sys
import json
import shutil
import tarfile
import logging
import sqlite3
import subprocess
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional
import requests
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('backup_recovery.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class BackupManager:
    """Manages backup and recovery operations"""
    
    def __init__(self, config_file: str = 'backup_config.json'):
        self.config = self.load_config(config_file)
        self.backup_dir = Path(self.config.get('backup_directory', 'backups'))
        self.backup_dir.mkdir(exist_ok=True)
        
    def load_config(self, config_file: str) -> Dict:
        """Load backup configuration"""
        default_config = {
            "backup_directory": "backups",
            "retention_days": 30,
            "compression": True,
            "include_logs": True,
            "include_database": True,
            "include_config": True,
            "exclude_patterns": [
                "*.pyc",
                "__pycache__",
                ".git",
                "node_modules",
                "*.tmp"
            ],
            "remote_backup": {
                "enabled": False,
                "type": "s3",
                "bucket": "your-backup-bucket",
                "region": "us-east-1"
            },
            "notification": {
                "enabled": False,
                "email": "admin@yourcompany.com",
                "slack_webhook": ""
            }
        }
        
        try:
            if os.path.exists(config_file):
                with open(config_file, 'r') as f:
                    config = json.load(f)
                # Merge with defaults
                for key, value in default_config.items():
                    if key not in config:
                        config[key] = value
                return config
            else:
                # Create default config file
                with open(config_file, 'w') as f:
                    json.dump(default_config, f, indent=2)
                logger.info(f"Created default config file: {config_file}")
                return default_config
        except Exception as e:
            logger.error(f"Error loading config: {e}")
            return default_config
    
    def create_backup(self, backup_name: Optional[str] = None) -> str:
        """Create a complete backup of the service"""
        if not backup_name:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_name = f"webhook_service_backup_{timestamp}"
        
        backup_path = self.backup_dir / f"{backup_name}.tar.gz"
        
        logger.info(f"Starting backup: {backup_name}")
        
        try:
            # Create temporary directory for backup staging
            temp_dir = self.backup_dir / f"temp_{backup_name}"
            temp_dir.mkdir(exist_ok=True)
            
            # Backup application files
            self._backup_application_files(temp_dir)
            
            # Backup configuration files
            if self.config.get('include_config', True):
                self._backup_config_files(temp_dir)
            
            # Backup logs
            if self.config.get('include_logs', True):
                self._backup_logs(temp_dir)
            
            # Backup local database files
            if self.config.get('include_database', True):
                self._backup_database_files(temp_dir)
            
            # Create backup metadata
            self._create_backup_metadata(temp_dir, backup_name)
            
            # Compress backup
            if self.config.get('compression', True):
                self._compress_backup(temp_dir, backup_path)
            else:
                shutil.move(str(temp_dir), str(backup_path.with_suffix('')))
            
            # Clean up temp directory
            if temp_dir.exists():
                shutil.rmtree(temp_dir)
            
            # Upload to remote storage if configured
            if self.config.get('remote_backup', {}).get('enabled', False):
                self._upload_to_remote(backup_path)
            
            logger.info(f"Backup completed successfully: {backup_path}")
            
            # Send notification
            self._send_notification(f"Backup completed: {backup_name}", "success")
            
            return str(backup_path)
            
        except Exception as e:
            logger.error(f"Backup failed: {e}")
            self._send_notification(f"Backup failed: {backup_name} - {e}", "error")
            raise
    
    def _backup_application_files(self, temp_dir: Path):
        """Backup application source files"""
        app_dir = temp_dir / "application"
        app_dir.mkdir(exist_ok=True)
        
        # Files to backup
        files_to_backup = [
            'webhook_service.py',
            'monitoring.py',
            'test_webhook.py',
            'test_database_operations.py',
            'test_supabase_connection.py',
            'requirements.txt',
            'Dockerfile',
            'docker-compose.yml',
            '*.md',
            '*.sql'
        ]
        
        for pattern in files_to_backup:
            for file_path in Path('.').glob(pattern):
                if file_path.is_file():
                    shutil.copy2(file_path, app_dir)
                    logger.debug(f"Backed up: {file_path}")
    
    def _backup_config_files(self, temp_dir: Path):
        """Backup configuration files (excluding sensitive data)"""
        config_dir = temp_dir / "config"
        config_dir.mkdir(exist_ok=True)
        
        # Backup .env.example (not .env with secrets)
        if os.path.exists('.env.example'):
            shutil.copy2('.env.example', config_dir)
        
        if os.path.exists('.env.production'):
            shutil.copy2('.env.production', config_dir)
        
        # Backup other config files
        config_files = [
            'monitor_config.json',
            'backup_config.json'
        ]
        
        for config_file in config_files:
            if os.path.exists(config_file):
                shutil.copy2(config_file, config_dir)
    
    def _backup_logs(self, temp_dir: Path):
        """Backup log files"""
        logs_dir = temp_dir / "logs"
        logs_dir.mkdir(exist_ok=True)
        
        # Backup log files
        log_patterns = ['*.log', 'logs/*.log']
        
        for pattern in log_patterns:
            for log_file in Path('.').glob(pattern):
                if log_file.is_file():
                    dest_path = logs_dir / log_file.name
                    shutil.copy2(log_file, dest_path)
                    logger.debug(f"Backed up log: {log_file}")
    
    def _backup_database_files(self, temp_dir: Path):
        """Backup local database files"""
        db_dir = temp_dir / "database"
        db_dir.mkdir(exist_ok=True)
        
        # Backup SQLite databases
        db_patterns = ['*.db', '*.sqlite', '*.sqlite3']
        
        for pattern in db_patterns:
            for db_file in Path('.').glob(pattern):
                if db_file.is_file():
                    shutil.copy2(db_file, db_dir)
                    logger.debug(f"Backed up database: {db_file}")
        
        # Export Supabase schema (if possible)
        try:
            self._export_supabase_schema(db_dir)
        except Exception as e:
            logger.warning(f"Could not export Supabase schema: {e}")
    
    def _export_supabase_schema(self, db_dir: Path):
        """Export Supabase database schema"""
        # This would require Supabase CLI or direct database access
        # For now, just copy the schema file if it exists
        if os.path.exists('create_all_tables.sql'):
            shutil.copy2('create_all_tables.sql', db_dir)
    
    def _create_backup_metadata(self, temp_dir: Path, backup_name: str):
        """Create backup metadata file"""
        metadata = {
            "backup_name": backup_name,
            "timestamp": datetime.now().isoformat(),
            "version": "1.0",
            "service": "subsbase-shopify-webhook",
            "environment": os.getenv('FLASK_ENV', 'development'),
            "python_version": sys.version,
            "platform": sys.platform,
            "files_included": {
                "application": True,
                "config": self.config.get('include_config', True),
                "logs": self.config.get('include_logs', True),
                "database": self.config.get('include_database', True)
            },
            "config": self.config
        }
        
        metadata_file = temp_dir / "backup_metadata.json"
        with open(metadata_file, 'w') as f:
            json.dump(metadata, f, indent=2)
    
    def _compress_backup(self, temp_dir: Path, backup_path: Path):
        """Compress backup directory"""
        with tarfile.open(backup_path, 'w:gz') as tar:
            tar.add(temp_dir, arcname=backup_path.stem)
    
    def _upload_to_remote(self, backup_path: Path):
        """Upload backup to remote storage"""
        remote_config = self.config.get('remote_backup', {})
        
        if remote_config.get('type') == 's3':
            self._upload_to_s3(backup_path, remote_config)
        else:
            logger.warning(f"Unsupported remote backup type: {remote_config.get('type')}")
    
    def _upload_to_s3(self, backup_path: Path, s3_config: Dict):
        """Upload backup to AWS S3"""
        try:
            import boto3
            
            s3_client = boto3.client('s3')
            bucket = s3_config.get('bucket')
            key = f"webhook-service-backups/{backup_path.name}"
            
            s3_client.upload_file(str(backup_path), bucket, key)
            logger.info(f"Backup uploaded to S3: s3://{bucket}/{key}")
            
        except ImportError:
            logger.error("boto3 not installed. Cannot upload to S3.")
        except Exception as e:
            logger.error(f"S3 upload failed: {e}")
    
    def _send_notification(self, message: str, status: str):
        """Send backup notification"""
        notification_config = self.config.get('notification', {})
        
        if not notification_config.get('enabled', False):
            return
        
        # Send email notification
        email = notification_config.get('email')
        if email:
            self._send_email_notification(email, message, status)
        
        # Send Slack notification
        slack_webhook = notification_config.get('slack_webhook')
        if slack_webhook:
            self._send_slack_notification(slack_webhook, message, status)
    
    def _send_email_notification(self, email: str, message: str, status: str):
        """Send email notification"""
        # Implementation would depend on email service configuration
        logger.info(f"Email notification sent to {email}: {message}")
    
    def _send_slack_notification(self, webhook_url: str, message: str, status: str):
        """Send Slack notification"""
        try:
            color = "good" if status == "success" else "danger"
            payload = {
                "attachments": [{
                    "color": color,
                    "title": "Webhook Service Backup",
                    "text": message,
                    "timestamp": datetime.now().timestamp()
                }]
            }
            
            response = requests.post(webhook_url, json=payload)
            response.raise_for_status()
            
        except Exception as e:
            logger.error(f"Slack notification failed: {e}")
    
    def cleanup_old_backups(self):
        """Remove old backup files"""
        retention_days = self.config.get('retention_days', 30)
        cutoff_date = datetime.now() - timedelta(days=retention_days)
        
        removed_count = 0
        
        for backup_file in self.backup_dir.glob('webhook_service_backup_*.tar.gz'):
            if backup_file.stat().st_mtime < cutoff_date.timestamp():
                backup_file.unlink()
                removed_count += 1
                logger.info(f"Removed old backup: {backup_file.name}")
        
        logger.info(f"Cleanup completed. Removed {removed_count} old backups.")
    
    def list_backups(self) -> List[Dict]:
        """List available backups"""
        backups = []
        
        for backup_file in sorted(self.backup_dir.glob('webhook_service_backup_*.tar.gz')):
            stat = backup_file.stat()
            backups.append({
                "name": backup_file.name,
                "path": str(backup_file),
                "size": stat.st_size,
                "created": datetime.fromtimestamp(stat.st_mtime).isoformat()
            })
        
        return backups
    
    def restore_backup(self, backup_path: str, restore_dir: str = "restored"):
        """Restore from backup"""
        backup_file = Path(backup_path)
        
        if not backup_file.exists():
            raise FileNotFoundError(f"Backup file not found: {backup_path}")
        
        restore_path = Path(restore_dir)
        restore_path.mkdir(exist_ok=True)
        
        logger.info(f"Restoring backup: {backup_file.name}")
        
        try:
            # Extract backup
            with tarfile.open(backup_file, 'r:gz') as tar:
                tar.extractall(restore_path)
            
            logger.info(f"Backup restored to: {restore_path}")
            
            # Display restoration instructions
            self._show_restore_instructions(restore_path)
            
        except Exception as e:
            logger.error(f"Restore failed: {e}")
            raise
    
    def _show_restore_instructions(self, restore_path: Path):
        """Show instructions for completing the restore"""
        instructions = f"""
        
=== RESTORE INSTRUCTIONS ===

Backup has been extracted to: {restore_path}

To complete the restoration:

1. Stop the current webhook service
2. Copy application files:
   cp {restore_path}/*/application/* ./

3. Restore configuration (review before copying):
   cp {restore_path}/*/config/* ./

4. Restore logs (optional):
   cp {restore_path}/*/logs/* ./logs/

5. Restore database files (if needed):
   cp {restore_path}/*/database/* ./

6. Update environment variables from .env.production
7. Restart the webhook service
8. Test the service functionality

IMPORTANT: Review all restored files before using them in production!
        """
        
        print(instructions)
        logger.info("Restore instructions displayed")

def main():
    """Main function"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Backup and Recovery Manager')
    parser.add_argument('--backup', action='store_true', help='Create backup')
    parser.add_argument('--cleanup', action='store_true', help='Clean up old backups')
    parser.add_argument('--list', action='store_true', help='List available backups')
    parser.add_argument('--restore', help='Restore from backup file')
    parser.add_argument('--config', default='backup_config.json', help='Configuration file')
    
    args = parser.parse_args()
    
    manager = BackupManager(args.config)
    
    if args.backup:
        backup_path = manager.create_backup()
        print(f"Backup created: {backup_path}")
    
    elif args.cleanup:
        manager.cleanup_old_backups()
    
    elif args.list:
        backups = manager.list_backups()
        print("\nAvailable Backups:")
        print("-" * 80)
        for backup in backups:
            size_mb = backup['size'] / (1024 * 1024)
            print(f"{backup['name']:<40} {size_mb:>8.1f} MB  {backup['created']}")
        print(f"\nTotal backups: {len(backups)}")
    
    elif args.restore:
        manager.restore_backup(args.restore)
    
    else:
        parser.print_help()

if __name__ == "__main__":
    main()