#!/usr/bin/env python3
"""
Comprehensive monitoring and alerting system for Subbase-Shopify webhook service
This script provides real-time monitoring, alerting, and performance metrics
"""

import os
import sys
import time
import json
import logging
import smtplib
import requests
import psutil
from datetime import datetime, timedelta
from email.mime.text import MimeText
from email.mime.multipart import MimeMultipart
from typing import Dict, List, Optional, Any
import threading
from dataclasses import dataclass
from collections import deque
import sqlite3

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('monitoring.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class HealthMetrics:
    """Health metrics data structure"""
    timestamp: datetime
    service_status: str
    response_time: float
    cpu_usage: float
    memory_usage: float
    disk_usage: float
    active_connections: int
    error_rate: float
    queue_size: int

@dataclass
class AlertConfig:
    """Alert configuration"""
    email_enabled: bool = False
    email_smtp_server: str = ""
    email_smtp_port: int = 587
    email_username: str = ""
    email_password: str = ""
    email_recipients: List[str] = None
    webhook_url: str = ""
    slack_webhook_url: str = ""
    
    def __post_init__(self):
        if self.email_recipients is None:
            self.email_recipients = []

class MetricsCollector:
    """Collect system and application metrics"""
    
    def __init__(self, service_url: str = "http://localhost:5000"):
        self.service_url = service_url
        self.health_endpoint = f"{service_url}/health"
        
    def get_service_health(self) -> Dict[str, Any]:
        """Get service health status"""
        try:
            start_time = time.time()
            response = requests.get(self.health_endpoint, timeout=10)
            response_time = (time.time() - start_time) * 1000  # ms
            
            if response.status_code == 200:
                data = response.json()
                return {
                    'status': 'healthy',
                    'response_time': response_time,
                    'data': data
                }
            else:
                return {
                    'status': 'unhealthy',
                    'response_time': response_time,
                    'error': f"HTTP {response.status_code}"
                }
                
        except requests.exceptions.RequestException as e:
            return {
                'status': 'unreachable',
                'response_time': 0,
                'error': str(e)
            }
    
    def get_system_metrics(self) -> Dict[str, float]:
        """Get system resource metrics"""
        try:
            # CPU usage
            cpu_usage = psutil.cpu_percent(interval=1)
            
            # Memory usage
            memory = psutil.virtual_memory()
            memory_usage = memory.percent
            
            # Disk usage
            disk = psutil.disk_usage('/')
            disk_usage = (disk.used / disk.total) * 100
            
            # Network connections
            connections = len(psutil.net_connections())
            
            return {
                'cpu_usage': cpu_usage,
                'memory_usage': memory_usage,
                'disk_usage': disk_usage,
                'active_connections': connections
            }
            
        except Exception as e:
            logger.error(f"Error collecting system metrics: {e}")
            return {
                'cpu_usage': 0,
                'memory_usage': 0,
                'disk_usage': 0,
                'active_connections': 0
            }
    
    def get_log_metrics(self, log_file: str = "webhook_service.log") -> Dict[str, Any]:
        """Analyze log file for error rates and patterns"""
        try:
            if not os.path.exists(log_file):
                return {'error_rate': 0, 'recent_errors': []}
            
            # Read last 1000 lines
            with open(log_file, 'r') as f:
                lines = deque(f, maxlen=1000)
            
            total_lines = len(lines)
            error_lines = 0
            recent_errors = []
            
            # Count errors in last hour
            one_hour_ago = datetime.now() - timedelta(hours=1)
            
            for line in lines:
                if 'ERROR' in line:
                    error_lines += 1
                    # Extract timestamp and check if within last hour
                    try:
                        timestamp_str = line.split(' - ')[0]
                        timestamp = datetime.strptime(timestamp_str, '%Y-%m-%d %H:%M:%S,%f')
                        if timestamp > one_hour_ago:
                            recent_errors.append(line.strip())
                    except:
                        recent_errors.append(line.strip())
            
            error_rate = (error_lines / total_lines * 100) if total_lines > 0 else 0
            
            return {
                'error_rate': error_rate,
                'recent_errors': recent_errors[-10:],  # Last 10 errors
                'total_lines': total_lines,
                'error_lines': error_lines
            }
            
        except Exception as e:
            logger.error(f"Error analyzing log metrics: {e}")
            return {'error_rate': 0, 'recent_errors': []}

class AlertManager:
    """Manage alerts and notifications"""
    
    def __init__(self, config: AlertConfig):
        self.config = config
        self.alert_history = deque(maxlen=100)
        self.last_alert_times = {}
        self.alert_cooldown = 300  # 5 minutes
    
    def should_send_alert(self, alert_type: str) -> bool:
        """Check if alert should be sent (respects cooldown)"""
        last_time = self.last_alert_times.get(alert_type, 0)
        return time.time() - last_time > self.alert_cooldown
    
    def send_email_alert(self, subject: str, message: str) -> bool:
        """Send email alert"""
        if not self.config.email_enabled or not self.config.email_recipients:
            return False
        
        try:
            msg = MimeMultipart()
            msg['From'] = self.config.email_username
            msg['To'] = ', '.join(self.config.email_recipients)
            msg['Subject'] = f"[Webhook Alert] {subject}"
            
            msg.attach(MimeText(message, 'plain'))
            
            server = smtplib.SMTP(self.config.email_smtp_server, self.config.email_smtp_port)
            server.starttls()
            server.login(self.config.email_username, self.config.email_password)
            
            text = msg.as_string()
            server.sendmail(self.config.email_username, self.config.email_recipients, text)
            server.quit()
            
            logger.info(f"Email alert sent: {subject}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send email alert: {e}")
            return False
    
    def send_slack_alert(self, message: str) -> bool:
        """Send Slack alert"""
        if not self.config.slack_webhook_url:
            return False
        
        try:
            payload = {
                'text': f"🚨 Webhook Service Alert\n{message}",
                'username': 'Webhook Monitor',
                'icon_emoji': ':warning:'
            }
            
            response = requests.post(
                self.config.slack_webhook_url,
                json=payload,
                timeout=10
            )
            
            if response.status_code == 200:
                logger.info("Slack alert sent successfully")
                return True
            else:
                logger.error(f"Failed to send Slack alert: {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"Failed to send Slack alert: {e}")
            return False
    
    def send_alert(self, alert_type: str, subject: str, message: str):
        """Send alert through all configured channels"""
        if not self.should_send_alert(alert_type):
            return
        
        self.last_alert_times[alert_type] = time.time()
        
        # Record alert
        alert_record = {
            'timestamp': datetime.now().isoformat(),
            'type': alert_type,
            'subject': subject,
            'message': message
        }
        self.alert_history.append(alert_record)
        
        # Send through all channels
        self.send_email_alert(subject, message)
        self.send_slack_alert(f"{subject}\n\n{message}")
        
        logger.warning(f"Alert sent - {alert_type}: {subject}")

class MetricsDatabase:
    """Store and retrieve metrics data"""
    
    def __init__(self, db_path: str = "metrics.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize SQLite database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                service_status TEXT,
                response_time REAL,
                cpu_usage REAL,
                memory_usage REAL,
                disk_usage REAL,
                active_connections INTEGER,
                error_rate REAL,
                queue_size INTEGER
            )
        ''')
        
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_timestamp ON metrics(timestamp)
        ''')
        
        conn.commit()
        conn.close()
    
    def store_metrics(self, metrics: HealthMetrics):
        """Store metrics in database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO metrics (
                timestamp, service_status, response_time, cpu_usage,
                memory_usage, disk_usage, active_connections, error_rate, queue_size
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            metrics.timestamp.isoformat(),
            metrics.service_status,
            metrics.response_time,
            metrics.cpu_usage,
            metrics.memory_usage,
            metrics.disk_usage,
            metrics.active_connections,
            metrics.error_rate,
            metrics.queue_size
        ))
        
        conn.commit()
        conn.close()
    
    def get_recent_metrics(self, hours: int = 24) -> List[Dict]:
        """Get metrics from last N hours"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        since = (datetime.now() - timedelta(hours=hours)).isoformat()
        
        cursor.execute('''
            SELECT * FROM metrics 
            WHERE timestamp > ? 
            ORDER BY timestamp DESC
        ''', (since,))
        
        columns = [desc[0] for desc in cursor.description]
        results = [dict(zip(columns, row)) for row in cursor.fetchall()]
        
        conn.close()
        return results
    
    def cleanup_old_metrics(self, days: int = 30):
        """Remove metrics older than N days"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cutoff = (datetime.now() - timedelta(days=days)).isoformat()
        
        cursor.execute('DELETE FROM metrics WHERE timestamp < ?', (cutoff,))
        
        conn.commit()
        conn.close()

class WebhookMonitor:
    """Main monitoring class"""
    
    def __init__(self, config_file: str = "monitor_config.json"):
        self.config = self.load_config(config_file)
        self.collector = MetricsCollector()
        self.alert_manager = AlertManager(self.config.get('alerts', AlertConfig()))
        self.database = MetricsDatabase()
        self.running = False
        
        # Thresholds
        self.thresholds = self.config.get('thresholds', {
            'cpu_usage': 80,
            'memory_usage': 85,
            'disk_usage': 90,
            'response_time': 5000,  # ms
            'error_rate': 10  # %
        })
    
    def load_config(self, config_file: str) -> Dict:
        """Load monitoring configuration"""
        try:
            if os.path.exists(config_file):
                with open(config_file, 'r') as f:
                    return json.load(f)
            else:
                # Create default config
                default_config = {
                    'alerts': {
                        'email_enabled': False,
                        'email_smtp_server': 'smtp.gmail.com',
                        'email_smtp_port': 587,
                        'email_username': '',
                        'email_password': '',
                        'email_recipients': [],
                        'slack_webhook_url': ''
                    },
                    'thresholds': {
                        'cpu_usage': 80,
                        'memory_usage': 85,
                        'disk_usage': 90,
                        'response_time': 5000,
                        'error_rate': 10
                    },
                    'monitoring_interval': 60
                }
                
                with open(config_file, 'w') as f:
                    json.dump(default_config, f, indent=2)
                
                return default_config
                
        except Exception as e:
            logger.error(f"Error loading config: {e}")
            return {}
    
    def collect_metrics(self) -> HealthMetrics:
        """Collect all metrics"""
        # Get service health
        health = self.collector.get_service_health()
        
        # Get system metrics
        system = self.collector.get_system_metrics()
        
        # Get log metrics
        logs = self.collector.get_log_metrics()
        
        return HealthMetrics(
            timestamp=datetime.now(),
            service_status=health.get('status', 'unknown'),
            response_time=health.get('response_time', 0),
            cpu_usage=system.get('cpu_usage', 0),
            memory_usage=system.get('memory_usage', 0),
            disk_usage=system.get('disk_usage', 0),
            active_connections=system.get('active_connections', 0),
            error_rate=logs.get('error_rate', 0),
            queue_size=0  # Would need to implement queue monitoring
        )
    
    def check_thresholds(self, metrics: HealthMetrics):
        """Check metrics against thresholds and send alerts"""
        alerts = []
        
        # Service health
        if metrics.service_status != 'healthy':
            alerts.append(('service_down', 'Service Unhealthy', 
                          f"Webhook service is {metrics.service_status}"))
        
        # Response time
        if metrics.response_time > self.thresholds['response_time']:
            alerts.append(('high_response_time', 'High Response Time',
                          f"Response time: {metrics.response_time:.2f}ms (threshold: {self.thresholds['response_time']}ms)"))
        
        # CPU usage
        if metrics.cpu_usage > self.thresholds['cpu_usage']:
            alerts.append(('high_cpu', 'High CPU Usage',
                          f"CPU usage: {metrics.cpu_usage:.1f}% (threshold: {self.thresholds['cpu_usage']}%)"))
        
        # Memory usage
        if metrics.memory_usage > self.thresholds['memory_usage']:
            alerts.append(('high_memory', 'High Memory Usage',
                          f"Memory usage: {metrics.memory_usage:.1f}% (threshold: {self.thresholds['memory_usage']}%)"))
        
        # Disk usage
        if metrics.disk_usage > self.thresholds['disk_usage']:
            alerts.append(('high_disk', 'High Disk Usage',
                          f"Disk usage: {metrics.disk_usage:.1f}% (threshold: {self.thresholds['disk_usage']}%)"))
        
        # Error rate
        if metrics.error_rate > self.thresholds['error_rate']:
            alerts.append(('high_error_rate', 'High Error Rate',
                          f"Error rate: {metrics.error_rate:.1f}% (threshold: {self.thresholds['error_rate']}%)"))
        
        # Send alerts
        for alert_type, subject, message in alerts:
            self.alert_manager.send_alert(alert_type, subject, message)
    
    def generate_report(self) -> str:
        """Generate monitoring report"""
        metrics = self.collect_metrics()
        recent_metrics = self.database.get_recent_metrics(24)
        
        report = f"""
🔍 Webhook Service Monitoring Report
{'='*50}

📊 Current Status:
- Service Status: {metrics.service_status}
- Response Time: {metrics.response_time:.2f}ms
- CPU Usage: {metrics.cpu_usage:.1f}%
- Memory Usage: {metrics.memory_usage:.1f}%
- Disk Usage: {metrics.disk_usage:.1f}%
- Active Connections: {metrics.active_connections}
- Error Rate: {metrics.error_rate:.1f}%

📈 24-Hour Summary:
- Total Metrics Collected: {len(recent_metrics)}
- Average Response Time: {sum(m.get('response_time', 0) for m in recent_metrics) / len(recent_metrics) if recent_metrics else 0:.2f}ms
- Service Uptime: {len([m for m in recent_metrics if m.get('service_status') == 'healthy']) / len(recent_metrics) * 100 if recent_metrics else 0:.1f}%

🚨 Recent Alerts:
"""
        
        # Add recent alerts
        for alert in list(self.alert_manager.alert_history)[-5:]:
            report += f"- {alert['timestamp']}: {alert['subject']}\n"
        
        report += f"\n📅 Report Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        
        return report
    
    def start_monitoring(self):
        """Start continuous monitoring"""
        self.running = True
        interval = self.config.get('monitoring_interval', 60)
        
        logger.info(f"Starting webhook monitoring (interval: {interval}s)")
        
        while self.running:
            try:
                # Collect metrics
                metrics = self.collect_metrics()
                
                # Store in database
                self.database.store_metrics(metrics)
                
                # Check thresholds
                self.check_thresholds(metrics)
                
                # Log current status
                logger.info(f"Status: {metrics.service_status}, "
                           f"CPU: {metrics.cpu_usage:.1f}%, "
                           f"Memory: {metrics.memory_usage:.1f}%, "
                           f"Response: {metrics.response_time:.2f}ms")
                
                # Cleanup old metrics (daily)
                if datetime.now().hour == 0 and datetime.now().minute < interval / 60:
                    self.database.cleanup_old_metrics()
                
                time.sleep(interval)
                
            except KeyboardInterrupt:
                logger.info("Monitoring stopped by user")
                break
            except Exception as e:
                logger.error(f"Monitoring error: {e}")
                time.sleep(interval)
        
        self.running = False
    
    def stop_monitoring(self):
        """Stop monitoring"""
        self.running = False

def main():
    """Main function"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Webhook Service Monitor')
    parser.add_argument('--config', default='monitor_config.json', help='Configuration file')
    parser.add_argument('--report', action='store_true', help='Generate and display report')
    parser.add_argument('--daemon', action='store_true', help='Run as daemon')
    
    args = parser.parse_args()
    
    monitor = WebhookMonitor(args.config)
    
    if args.report:
        print(monitor.generate_report())
    elif args.daemon:
        monitor.start_monitoring()
    else:
        # Single check
        metrics = monitor.collect_metrics()
        print(f"Service Status: {metrics.service_status}")
        print(f"Response Time: {metrics.response_time:.2f}ms")
        print(f"CPU Usage: {metrics.cpu_usage:.1f}%")
        print(f"Memory Usage: {metrics.memory_usage:.1f}%")
        print(f"Error Rate: {metrics.error_rate:.1f}%")

if __name__ == "__main__":
    main()