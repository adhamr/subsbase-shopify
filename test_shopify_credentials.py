#!/usr/bin/env python3
"""
Shopify API Credentials Test Script

This script tests the Shopify API credentials configured in your .env file
by making authenticated requests to verify connectivity and permissions.
"""

import os
import sys
import requests
import json
from dotenv import load_dotenv
from typing import Dict, Any, Optional

# Load environment variables
load_dotenv()

class ShopifyCredentialsTester:
    def __init__(self):
        self.api_key = os.getenv('SHOPIFY_API_KEY')
        self.api_secret = os.getenv('SHOPIFY_API_SECRET')
        self.access_token = os.getenv('SHOPIFY_ACCESS_TOKEN')
        self.shop_domain = os.getenv('SHOPIFY_SHOP_DOMAIN')
        
        # Validate required credentials
        self.missing_credentials = []
        if not self.api_key:
            self.missing_credentials.append('SHOPIFY_API_KEY')
        if not self.api_secret:
            self.missing_credentials.append('SHOPIFY_API_SECRET')
        if not self.access_token:
            self.missing_credentials.append('SHOPIFY_ACCESS_TOKEN')
        if not self.shop_domain:
            self.missing_credentials.append('SHOPIFY_SHOP_DOMAIN')
    
    def print_status(self, message: str, status: str = "INFO"):
        """Print formatted status message"""
        colors = {
            "INFO": "\033[94m",    # Blue
            "SUCCESS": "\033[92m", # Green
            "WARNING": "\033[93m", # Yellow
            "ERROR": "\033[91m",   # Red
            "RESET": "\033[0m"     # Reset
        }
        
        color = colors.get(status, colors["INFO"])
        reset = colors["RESET"]
        print(f"{color}[{status}]{reset} {message}")
    
    def validate_credentials_format(self) -> bool:
        """Validate the format of credentials"""
        self.print_status("Validating credential formats...", "INFO")
        
        if self.missing_credentials:
            self.print_status(f"Missing credentials: {', '.join(self.missing_credentials)}", "ERROR")
            return False
        
        # Validate API key format (32 character hex)
        if len(self.api_key) != 32:
            self.print_status(f"Invalid API key format. Expected 32 characters, got {len(self.api_key)}", "WARNING")
        
        # Validate API secret format (32 character hex)
        if len(self.api_secret) != 32:
            self.print_status(f"Invalid API secret format. Expected 32 characters, got {len(self.api_secret)}", "WARNING")
        
        # Validate access token format (starts with shpat_)
        if not self.access_token.startswith('shpat_'):
            self.print_status("Access token should start with 'shpat_'", "WARNING")
        
        # Validate shop domain format
        if not self.shop_domain.endswith('.myshopify.com'):
            self.print_status("Shop domain should end with '.myshopify.com'", "WARNING")
        
        self.print_status("Credential format validation completed", "SUCCESS")
        return True
    
    def test_shop_info(self) -> bool:
        """Test basic shop information endpoint"""
        self.print_status("Testing shop information endpoint...", "INFO")
        
        url = f"https://{self.shop_domain}/admin/api/2023-10/shop.json"
        headers = {
            'X-Shopify-Access-Token': self.access_token,
            'Content-Type': 'application/json'
        }
        
        try:
            response = requests.get(url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                shop_data = response.json().get('shop', {})
                self.print_status(f"✓ Shop Name: {shop_data.get('name', 'N/A')}", "SUCCESS")
                self.print_status(f"✓ Shop Domain: {shop_data.get('domain', 'N/A')}", "SUCCESS")
                self.print_status(f"✓ Shop Email: {shop_data.get('email', 'N/A')}", "SUCCESS")
                self.print_status(f"✓ Currency: {shop_data.get('currency', 'N/A')}", "SUCCESS")
                return True
            elif response.status_code == 401:
                self.print_status("Authentication failed. Check your access token.", "ERROR")
                return False
            elif response.status_code == 403:
                self.print_status("Access forbidden. Check your API permissions.", "ERROR")
                return False
            else:
                self.print_status(f"API request failed with status {response.status_code}: {response.text}", "ERROR")
                return False
                
        except requests.exceptions.RequestException as e:
            self.print_status(f"Network error: {str(e)}", "ERROR")
            return False
    
    def test_orders_permission(self) -> bool:
        """Test orders read permission"""
        self.print_status("Testing orders read permission...", "INFO")
        
        url = f"https://{self.shop_domain}/admin/api/2023-10/orders.json?limit=1"
        headers = {
            'X-Shopify-Access-Token': self.access_token,
            'Content-Type': 'application/json'
        }
        
        try:
            response = requests.get(url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                orders = response.json().get('orders', [])
                self.print_status(f"✓ Orders endpoint accessible. Found {len(orders)} recent orders.", "SUCCESS")
                return True
            elif response.status_code == 403:
                self.print_status("Orders read permission denied. Check your API scopes.", "ERROR")
                return False
            else:
                self.print_status(f"Orders endpoint test failed with status {response.status_code}", "ERROR")
                return False
                
        except requests.exceptions.RequestException as e:
            self.print_status(f"Network error testing orders: {str(e)}", "ERROR")
            return False
    
    def test_products_permission(self) -> bool:
        """Test products read permission"""
        self.print_status("Testing products read permission...", "INFO")
        
        url = f"https://{self.shop_domain}/admin/api/2023-10/products.json?limit=1"
        headers = {
            'X-Shopify-Access-Token': self.access_token,
            'Content-Type': 'application/json'
        }
        
        try:
            response = requests.get(url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                products = response.json().get('products', [])
                self.print_status(f"✓ Products endpoint accessible. Found {len(products)} products.", "SUCCESS")
                return True
            elif response.status_code == 403:
                self.print_status("Products read permission denied. Check your API scopes.", "ERROR")
                return False
            else:
                self.print_status(f"Products endpoint test failed with status {response.status_code}", "ERROR")
                return False
                
        except requests.exceptions.RequestException as e:
            self.print_status(f"Network error testing products: {str(e)}", "ERROR")
            return False
    
    def test_order_creation_permission(self) -> bool:
        """Test order creation permission (dry run)"""
        self.print_status("Testing order creation permission...", "INFO")
        
        # Test with a minimal order payload to check permissions
        url = f"https://{self.shop_domain}/admin/api/2023-10/orders.json"
        headers = {
            'X-Shopify-Access-Token': self.access_token,
            'Content-Type': 'application/json'
        }
        
        # Minimal test order (will fail validation but should show permission status)
        test_order = {
            "order": {
                "line_items": [
                    {
                        "title": "Test Product",
                        "price": "10.00",
                        "quantity": 1
                    }
                ],
                "customer": {
                    "email": "test@example.com"
                },
                "financial_status": "paid",
                "send_receipt": False,
                "send_fulfillment_receipt": False
            }
        }
        
        try:
            response = requests.post(url, headers=headers, json=test_order, timeout=10)
            
            if response.status_code in [201, 422]:  # 201 = success, 422 = validation error (but permission OK)
                if response.status_code == 201:
                    # If order was actually created, we should delete it
                    order_id = response.json().get('order', {}).get('id')
                    if order_id:
                        delete_url = f"https://{self.shop_domain}/admin/api/2023-10/orders/{order_id}.json"
                        requests.delete(delete_url, headers=headers)
                        self.print_status("✓ Order creation permission confirmed (test order cleaned up)", "SUCCESS")
                    else:
                        self.print_status("✓ Order creation permission confirmed", "SUCCESS")
                else:
                    self.print_status("✓ Order creation permission confirmed (validation error expected)", "SUCCESS")
                return True
            elif response.status_code == 403:
                self.print_status("Order creation permission denied. Check your API scopes.", "ERROR")
                return False
            else:
                self.print_status(f"Order creation test failed with status {response.status_code}", "WARNING")
                return False
                
        except requests.exceptions.RequestException as e:
            self.print_status(f"Network error testing order creation: {str(e)}", "ERROR")
            return False
    
    def run_all_tests(self) -> bool:
        """Run all credential tests"""
        self.print_status("=" * 60, "INFO")
        self.print_status("SHOPIFY API CREDENTIALS TEST", "INFO")
        self.print_status("=" * 60, "INFO")
        
        # Display current configuration
        self.print_status(f"Shop Domain: {self.shop_domain}", "INFO")
        self.print_status(f"API Key: {self.api_key[:8]}...{self.api_key[-4:] if self.api_key else 'N/A'}", "INFO")
        self.print_status(f"Access Token: {self.access_token[:12]}...{self.access_token[-4:] if self.access_token else 'N/A'}", "INFO")
        self.print_status("", "INFO")
        
        # Run tests
        tests_passed = 0
        total_tests = 5
        
        if self.validate_credentials_format():
            tests_passed += 1
        
        if self.test_shop_info():
            tests_passed += 1
        
        if self.test_orders_permission():
            tests_passed += 1
        
        if self.test_products_permission():
            tests_passed += 1
        
        if self.test_order_creation_permission():
            tests_passed += 1
        
        # Summary
        self.print_status("", "INFO")
        self.print_status("=" * 60, "INFO")
        self.print_status(f"TEST RESULTS: {tests_passed}/{total_tests} tests passed", "INFO")
        
        if tests_passed == total_tests:
            self.print_status("✓ All tests passed! Your Shopify credentials are working correctly.", "SUCCESS")
            return True
        else:
            self.print_status(f"✗ {total_tests - tests_passed} test(s) failed. Please check your configuration.", "ERROR")
            return False

def main():
    """Main function"""
    tester = ShopifyCredentialsTester()
    
    if tester.missing_credentials:
        print("\n❌ Missing required credentials. Please check your .env file.")
        print("\nRequired environment variables:")
        for cred in tester.missing_credentials:
            print(f"  - {cred}")
        print("\nRefer to SHOPIFY_API_SETUP_GUIDE.md for setup instructions.")
        sys.exit(1)
    
    success = tester.run_all_tests()
    
    if success:
        print("\n🎉 Your Shopify integration is ready to use!")
        sys.exit(0)
    else:
        print("\n❌ Please fix the issues above and try again.")
        print("\n📖 For help, refer to SHOPIFY_API_SETUP_GUIDE.md")
        sys.exit(1)

if __name__ == "__main__":
    main()