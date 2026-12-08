#!/usr/bin/env python3
"""
Deployment Script for Subsbase-Shopify Webhook Service
This script automates the deployment process to various platforms
"""

import os
import sys
import json
import subprocess
import logging
from pathlib import Path
from typing import Dict, List, Optional
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('deployment.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class DeploymentManager:
    """Manages deployment to various platforms"""
    
    def __init__(self, config_file: str = 'deployment_config.json'):
        self.config = self.load_config(config_file)
        self.project_root = Path('.')
        
    def load_config(self, config_file: str) -> Dict:
        """Load deployment configuration"""
        default_config = {
            "app_name": "subsbase-shopify-webhook",
            "python_version": "3.9",
            "platforms": {
                "heroku": {
                    "enabled": False,
                    "app_name": "your-app-name",
                    "region": "us",
                    "stack": "heroku-22"
                },
                "railway": {
                    "enabled": False,
                    "project_name": "subsbase-webhook",
                    "environment": "production"
                },
                "digitalocean": {
                    "enabled": False,
                    "app_name": "subsbase-webhook",
                    "region": "nyc1",
                    "size": "basic-xxs"
                },
                "docker": {
                    "enabled": True,
                    "image_name": "subsbase-webhook",
                    "tag": "latest",
                    "registry": "docker.io"
                }
            },
            "environment": {
                "FLASK_ENV": "production",
                "PORT": "5000"
            },
            "health_check": {
                "enabled": True,
                "endpoint": "/health",
                "timeout": 30
            },
            "post_deploy": {
                "run_tests": True,
                "backup": True,
                "notifications": True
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
    
    def pre_deploy_checks(self) -> bool:
        """Run pre-deployment checks"""
        logger.info("Running pre-deployment checks...")
        
        checks = [
            self._check_required_files,
            self._check_environment_variables,
            self._check_dependencies,
            self._run_tests,
            self._check_security
        ]
        
        for check in checks:
            if not check():
                logger.error(f"Pre-deployment check failed: {check.__name__}")
                return False
        
        logger.info("All pre-deployment checks passed")
        return True
    
    def _check_required_files(self) -> bool:
        """Check if all required files exist"""
        required_files = [
            'webhook_service.py',
            'requirements.txt',
            '.env.production',
            'Dockerfile'
        ]
        
        for file_path in required_files:
            if not os.path.exists(file_path):
                logger.error(f"Required file missing: {file_path}")
                return False
        
        logger.info("All required files present")
        return True
    
    def _check_environment_variables(self) -> bool:
        """Check if required environment variables are set"""
        required_vars = [
            'SUPABASE_URL',
            'SUPABASE_ANON_KEY',
            'SUBBASE_WEBHOOK_SECRET',
            'SHOPIFY_API_KEY',
            'SHOPIFY_API_SECRET'
        ]
        
        # Load production environment
        if os.path.exists('.env.production'):
            from dotenv import dotenv_values
            prod_env = dotenv_values('.env.production')
            
            missing_vars = []
            for var in required_vars:
                if var not in prod_env or not prod_env[var]:
                    missing_vars.append(var)
            
            if missing_vars:
                logger.error(f"Missing environment variables: {missing_vars}")
                return False
        
        logger.info("Environment variables check passed")
        return True
    
    def _check_dependencies(self) -> bool:
        """Check if all dependencies are properly specified"""
        try:
            with open('requirements.txt', 'r') as f:
                requirements = f.read().strip()
            
            if not requirements:
                logger.error("requirements.txt is empty")
                return False
            
            # Check for common required packages
            required_packages = ['flask', 'supabase', 'requests', 'python-dotenv']
            for package in required_packages:
                if package not in requirements.lower():
                    logger.warning(f"Package '{package}' not found in requirements.txt")
            
            logger.info("Dependencies check passed")
            return True
            
        except Exception as e:
            logger.error(f"Error checking dependencies: {e}")
            return False
    
    def _run_tests(self) -> bool:
        """Run test suite"""
        try:
            logger.info("Running test suite...")
            
            # Run webhook tests
            result = subprocess.run(
                [sys.executable, 'test_webhook.py'],
                capture_output=True,
                text=True,
                timeout=60
            )
            
            if result.returncode != 0:
                logger.error(f"Webhook tests failed: {result.stderr}")
                return False
            
            # Run database tests
            if os.path.exists('test_database_operations.py'):
                result = subprocess.run(
                    [sys.executable, 'test_database_operations.py'],
                    capture_output=True,
                    text=True,
                    timeout=60
                )
                
                if result.returncode != 0:
                    logger.error(f"Database tests failed: {result.stderr}")
                    return False
            
            logger.info("All tests passed")
            return True
            
        except subprocess.TimeoutExpired:
            logger.error("Tests timed out")
            return False
        except Exception as e:
            logger.error(f"Error running tests: {e}")
            return False
    
    def _check_security(self) -> bool:
        """Run security checks"""
        logger.info("Running security checks...")
        
        # Check for sensitive files
        sensitive_patterns = ['.env', '*.key', '*.pem', '*.p12']
        
        for pattern in sensitive_patterns:
            for file_path in Path('.').glob(pattern):
                if file_path.name != '.env.production':
                    logger.warning(f"Sensitive file found: {file_path}")
        
        # Check for hardcoded secrets in code
        code_files = list(Path('.').glob('*.py'))
        
        for file_path in code_files:
            try:
                with open(file_path, 'r') as f:
                    content = f.read()
                
                # Simple check for potential secrets
                if any(keyword in content.lower() for keyword in ['password', 'secret', 'key', 'token']):
                    if 'os.getenv' not in content and 'os.environ' not in content:
                        logger.warning(f"Potential hardcoded secrets in {file_path}")
            
            except Exception:
                continue
        
        logger.info("Security checks completed")
        return True
    
    def deploy_to_heroku(self) -> bool:
        """Deploy to Heroku"""
        logger.info("Deploying to Heroku...")
        
        heroku_config = self.config['platforms']['heroku']
        app_name = heroku_config['app_name']
        
        try:
            # Check if Heroku CLI is installed
            subprocess.run(['heroku', '--version'], check=True, capture_output=True)
            
            # Create Procfile if it doesn't exist
            if not os.path.exists('Procfile'):
                with open('Procfile', 'w') as f:
                    f.write('web: python webhook_service.py\n')
                logger.info("Created Procfile")
            
            # Create or update Heroku app
            try:
                subprocess.run(['heroku', 'create', app_name], check=True, capture_output=True)
                logger.info(f"Created Heroku app: {app_name}")
            except subprocess.CalledProcessError:
                logger.info(f"Heroku app {app_name} already exists")
            
            # Set environment variables
            self._set_heroku_env_vars(app_name)
            
            # Deploy
            subprocess.run(['git', 'add', '.'], check=True)
            subprocess.run(['git', 'commit', '-m', 'Deploy to Heroku'], check=True)
            subprocess.run(['heroku', 'git:remote', '-a', app_name], check=True)
            subprocess.run(['git', 'push', 'heroku', 'main'], check=True)
            
            logger.info(f"Successfully deployed to Heroku: https://{app_name}.herokuapp.com")
            return True
            
        except subprocess.CalledProcessError as e:
            logger.error(f"Heroku deployment failed: {e}")
            return False
        except FileNotFoundError:
            logger.error("Heroku CLI not found. Please install it first.")
            return False
    
    def _set_heroku_env_vars(self, app_name: str):
        """Set environment variables on Heroku"""
        if os.path.exists('.env.production'):
            from dotenv import dotenv_values
            env_vars = dotenv_values('.env.production')
            
            for key, value in env_vars.items():
                if value:  # Only set non-empty values
                    subprocess.run(
                        ['heroku', 'config:set', f'{key}={value}', '-a', app_name],
                        check=True,
                        capture_output=True
                    )
            
            logger.info("Environment variables set on Heroku")
    
    def deploy_to_railway(self) -> bool:
        """Deploy to Railway"""
        logger.info("Deploying to Railway...")
        
        try:
            # Check if Railway CLI is installed
            subprocess.run(['railway', '--version'], check=True, capture_output=True)
            
            # Login and deploy
            subprocess.run(['railway', 'login'], check=True)
            subprocess.run(['railway', 'link'], check=True)
            subprocess.run(['railway', 'up'], check=True)
            
            logger.info("Successfully deployed to Railway")
            return True
            
        except subprocess.CalledProcessError as e:
            logger.error(f"Railway deployment failed: {e}")
            return False
        except FileNotFoundError:
            logger.error("Railway CLI not found. Please install it first.")
            return False
    
    def deploy_to_digitalocean(self) -> bool:
        """Deploy to DigitalOcean App Platform"""
        logger.info("Deploying to DigitalOcean...")
        
        try:
            # Create app spec
            app_spec = self._create_digitalocean_app_spec()
            
            with open('app.yaml', 'w') as f:
                import yaml
                yaml.dump(app_spec, f)
            
            # Deploy using doctl
            subprocess.run(['doctl', 'apps', 'create', '--spec', 'app.yaml'], check=True)
            
            logger.info("Successfully deployed to DigitalOcean")
            return True
            
        except subprocess.CalledProcessError as e:
            logger.error(f"DigitalOcean deployment failed: {e}")
            return False
        except FileNotFoundError:
            logger.error("doctl CLI not found. Please install it first.")
            return False
    
    def _create_digitalocean_app_spec(self) -> Dict:
        """Create DigitalOcean app specification"""
        do_config = self.config['platforms']['digitalocean']
        
        return {
            'name': do_config['app_name'],
            'services': [{
                'name': 'webhook-service',
                'source_dir': '/',
                'github': {
                    'repo': 'your-username/your-repo',
                    'branch': 'main'
                },
                'run_command': 'python webhook_service.py',
                'environment_slug': 'python',
                'instance_count': 1,
                'instance_size_slug': do_config['size'],
                'http_port': 5000,
                'envs': self._get_env_vars_for_platform()
            }]
        }
    
    def _get_env_vars_for_platform(self) -> List[Dict]:
        """Get environment variables formatted for platform deployment"""
        env_vars = []
        
        if os.path.exists('.env.production'):
            from dotenv import dotenv_values
            prod_env = dotenv_values('.env.production')
            
            for key, value in prod_env.items():
                if value:
                    env_vars.append({
                        'key': key,
                        'value': value,
                        'scope': 'RUN_AND_BUILD_TIME'
                    })
        
        return env_vars
    
    def build_docker_image(self) -> bool:
        """Build Docker image"""
        logger.info("Building Docker image...")
        
        docker_config = self.config['platforms']['docker']
        image_name = docker_config['image_name']
        tag = docker_config['tag']
        
        try:
            # Build image
            subprocess.run([
                'docker', 'build',
                '-t', f"{image_name}:{tag}",
                '.'
            ], check=True)
            
            logger.info(f"Docker image built: {image_name}:{tag}")
            return True
            
        except subprocess.CalledProcessError as e:
            logger.error(f"Docker build failed: {e}")
            return False
        except FileNotFoundError:
            logger.error("Docker not found. Please install Docker first.")
            return False
    
    def push_docker_image(self) -> bool:
        """Push Docker image to registry"""
        logger.info("Pushing Docker image...")
        
        docker_config = self.config['platforms']['docker']
        image_name = docker_config['image_name']
        tag = docker_config['tag']
        registry = docker_config['registry']
        
        try:
            # Tag for registry
            full_image_name = f"{registry}/{image_name}:{tag}"
            subprocess.run([
                'docker', 'tag',
                f"{image_name}:{tag}",
                full_image_name
            ], check=True)
            
            # Push to registry
            subprocess.run(['docker', 'push', full_image_name], check=True)
            
            logger.info(f"Docker image pushed: {full_image_name}")
            return True
            
        except subprocess.CalledProcessError as e:
            logger.error(f"Docker push failed: {e}")
            return False
    
    def post_deploy_tasks(self, deployment_url: str):
        """Run post-deployment tasks"""
        logger.info("Running post-deployment tasks...")
        
        post_deploy_config = self.config.get('post_deploy', {})
        
        # Health check
        if post_deploy_config.get('health_check', True):
            self._health_check(deployment_url)
        
        # Run tests against deployed service
        if post_deploy_config.get('run_tests', True):
            self._test_deployed_service(deployment_url)
        
        # Create backup
        if post_deploy_config.get('backup', True):
            self._create_deployment_backup()
        
        # Send notifications
        if post_deploy_config.get('notifications', True):
            self._send_deployment_notification(deployment_url)
    
    def _health_check(self, deployment_url: str) -> bool:
        """Perform health check on deployed service"""
        import requests
        import time
        
        health_config = self.config.get('health_check', {})
        endpoint = health_config.get('endpoint', '/health')
        timeout = health_config.get('timeout', 30)
        
        url = f"{deployment_url.rstrip('/')}{endpoint}"
        
        logger.info(f"Performing health check: {url}")
        
        start_time = time.time()
        while time.time() - start_time < timeout:
            try:
                response = requests.get(url, timeout=10)
                if response.status_code == 200:
                    logger.info("Health check passed")
                    return True
            except requests.RequestException:
                pass
            
            time.sleep(5)
        
        logger.error("Health check failed")
        return False
    
    def _test_deployed_service(self, deployment_url: str):
        """Test deployed service functionality"""
        logger.info("Testing deployed service...")
        
        # Set webhook URL for testing
        os.environ['WEBHOOK_URL'] = deployment_url
        
        try:
            result = subprocess.run(
                [sys.executable, 'test_webhook.py'],
                capture_output=True,
                text=True,
                timeout=120
            )
            
            if result.returncode == 0:
                logger.info("Deployed service tests passed")
            else:
                logger.error(f"Deployed service tests failed: {result.stderr}")
        
        except Exception as e:
            logger.error(f"Error testing deployed service: {e}")
    
    def _create_deployment_backup(self):
        """Create backup after successful deployment"""
        try:
            subprocess.run([sys.executable, 'backup_recovery.py', '--backup'], check=True)
            logger.info("Deployment backup created")
        except Exception as e:
            logger.error(f"Failed to create deployment backup: {e}")
    
    def _send_deployment_notification(self, deployment_url: str):
        """Send deployment notification"""
        message = f"Subsbase-Shopify webhook service deployed successfully to: {deployment_url}"
        logger.info(message)
        
        # Add notification logic here (email, Slack, etc.)
    
    def deploy(self, platform: str) -> bool:
        """Main deployment method"""
        logger.info(f"Starting deployment to {platform}...")
        
        # Pre-deployment checks
        if not self.pre_deploy_checks():
            logger.error("Pre-deployment checks failed. Aborting deployment.")
            return False
        
        # Platform-specific deployment
        success = False
        deployment_url = ""
        
        if platform == 'heroku':
            success = self.deploy_to_heroku()
            if success:
                app_name = self.config['platforms']['heroku']['app_name']
                deployment_url = f"https://{app_name}.herokuapp.com"
        
        elif platform == 'railway':
            success = self.deploy_to_railway()
            # Railway URL would be provided after deployment
        
        elif platform == 'digitalocean':
            success = self.deploy_to_digitalocean()
            # DigitalOcean URL would be provided after deployment
        
        elif platform == 'docker':
            success = self.build_docker_image()
            if success:
                success = self.push_docker_image()
        
        else:
            logger.error(f"Unsupported platform: {platform}")
            return False
        
        if success:
            logger.info(f"Deployment to {platform} completed successfully")
            
            # Post-deployment tasks
            if deployment_url:
                self.post_deploy_tasks(deployment_url)
            
            return True
        else:
            logger.error(f"Deployment to {platform} failed")
            return False

def main():
    """Main function"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Deployment Manager')
    parser.add_argument('platform', choices=['heroku', 'railway', 'digitalocean', 'docker'],
                       help='Deployment platform')
    parser.add_argument('--config', default='deployment_config.json',
                       help='Configuration file')
    parser.add_argument('--skip-checks', action='store_true',
                       help='Skip pre-deployment checks')
    
    args = parser.parse_args()
    
    manager = DeploymentManager(args.config)
    
    if args.skip_checks:
        logger.warning("Skipping pre-deployment checks")
        manager.pre_deploy_checks = lambda: True
    
    success = manager.deploy(args.platform)
    
    if success:
        print(f"\n✅ Deployment to {args.platform} completed successfully!")
        sys.exit(0)
    else:
        print(f"\n❌ Deployment to {args.platform} failed!")
        sys.exit(1)

if __name__ == "__main__":
    main()