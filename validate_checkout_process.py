#!/usr/bin/env python3
"""
Checkout Process Validation Script

This script validates the complete checkout process from payment confirmation
to Shopify order creation, ensuring data accuracy and system integration.
"""

import os
import sys
import json
import time
import logging
import asyncio
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
import requests
from supabase import create_client, Client
import shopify
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('checkout_validation.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

class CheckoutProcessValidator:
    """Validates the complete checkout process"""
    
    def __init__(self):
        self.supabase_client = None
        self.webhook_url = "http://localhost:5001/webhook/subsbase/payment-confirmed"
        self.test_results = []
        self.validation_errors = []
        
    def initialize_connections(self) -> bool:
        """Initialize connections to Supabase and Shopify"""
        try:
            # Initialize Supabase
            supabase_url = os.getenv('SUPABASE_URL')
            supabase_key = os.getenv('SUPABASE_ANON_KEY')
            
            if not supabase_url or not supabase_key:
                logger.error("Missing Supabase credentials")
                return False
                
            self.supabase_client = create_client(supabase_url, supabase_key)
            logger.info("✅ Supabase connection initialized")
            
            # Initialize Shopify
            shop_url = os.getenv('SHOPIFY_SHOP_URL')
            access_token = os.getenv('SHOPIFY_ACCESS_TOKEN')
            
            if not shop_url or not access_token:
                logger.error("Missing Shopify credentials")
                return False
                
            shopify.ShopifyResource.set_site(f"https://{shop_url}")
            shopify.ShopifyResource.set_headers({"X-Shopify-Access-Token": access_token})
            
            # Test Shopify connection
            shop = shopify.Shop.current()
            logger.info(f"✅ Connected to Shopify store: {shop.name}")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize connections: {str(e)}")
            return False
    
    def generate_test_payment_data(self, test_case: str = "basic") -> Dict[str, Any]:
        """Generate test payment data for different scenarios"""
        base_data = {
            'payment_id': f"test_validation_{int(time.time())}_{test_case}",
            'customer_email': f"test.{test_case}@example.com",
            'customer_name': f"Test {test_case.title()} User",
            'amount': 29.99,
            'currency': 'USD',
            'subscription_plan': 'Premium Plan',
            'payment_status': 'confirmed',
            'billing_address': {
                'first_name': 'Test',
                'last_name': f'{test_case.title()}',
                'address1': '123 Test Street',
                'city': 'Test City',
                'province': 'TS',
                'country': 'US',
                'zip': '12345'
            },
            'metadata': {
                'test_case': test_case,
                'validation_run': True,
                'timestamp': datetime.now().isoformat()
            },
            'timestamp': datetime.now().isoformat()
        }
        
        # Customize data based on test case
        test_cases = {
            'basic': {},
            'high_amount': {'amount': 999.99, 'subscription_plan': 'Enterprise Plan'},
            'international': {
                'currency': 'EUR',
                'amount': 25.99,
                'billing_address': {
                    'first_name': 'Test',
                    'last_name': 'International',
                    'address1': '456 European St',
                    'city': 'Berlin',
                    'province': 'BE',
                    'country': 'DE',
                    'zip': '10115'
                }
            },
            'minimal': {
                'customer_name': None,
                'billing_address': None,
                'metadata': None
            },
            'special_chars': {
                'customer_name': 'José María García-López',
                'customer_email': 'jose.maria@test-domain.com',
                'subscription_plan': 'Plan Básico (Special)'
            }
        }
        
        if test_case in test_cases:
            base_data.update(test_cases[test_case])
        
        return base_data
    
    def send_webhook_request(self, payment_data: Dict[str, Any]) -> Tuple[bool, Dict[str, Any]]:
        """Send webhook request and return success status and response"""
        try:
            headers = {
                'Content-Type': 'application/json',
                'X-API-Key': os.getenv('SUBSBASE_API_KEY', ''),
                'User-Agent': 'Subsbase-Checkout-Validator/1.0'
            }
            
            response = requests.post(
                self.webhook_url,
                json=payment_data,
                headers=headers,
                timeout=30
            )
            
            response_data = response.json() if response.headers.get('content-type', '').startswith('application/json') else {'raw_response': response.text}
            
            return response.status_code == 201, {
                'status_code': response.status_code,
                'response_data': response_data,
                'headers': dict(response.headers)
            }
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Webhook request failed: {str(e)}")
            return False, {'error': str(e)}
    
    def validate_payment_storage(self, payment_id: str) -> Dict[str, Any]:
        """Validate that payment data was stored correctly in Supabase"""
        try:
            if not self.supabase_client:
                return {'valid': False, 'error': 'Supabase client not initialized'}
            
            # Query payment record
            result = self.supabase_client.table('subsbase_payments').select('*').eq('payment_id', payment_id).execute()
            
            if not result.data:
                return {'valid': False, 'error': 'Payment record not found in database'}
            
            payment_record = result.data[0]
            
            # Validate required fields
            required_fields = ['payment_id', 'customer_email', 'amount', 'currency', 'subscription_plan', 'payment_status']
            missing_fields = [field for field in required_fields if not payment_record.get(field)]
            
            if missing_fields:
                return {
                    'valid': False,
                    'error': f'Missing required fields: {missing_fields}',
                    'record': payment_record
                }
            
            return {
                'valid': True,
                'record': payment_record,
                'validation_details': {
                    'has_shopify_order_id': payment_record.get('shopify_order_id') is not None,
                    'has_billing_address': payment_record.get('billing_address') is not None,
                    'has_metadata': payment_record.get('metadata') is not None,
                    'webhook_received_at': payment_record.get('webhook_received_at'),
                    'order_created_at': payment_record.get('order_created_at')
                }
            }
            
        except Exception as e:
            logger.error(f"Error validating payment storage: {str(e)}")
            return {'valid': False, 'error': str(e)}
    
    def validate_shopify_order(self, shopify_order_id: int, original_payment_data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate that Shopify order was created correctly"""
        try:
            # Fetch order from Shopify
            order = shopify.Order.find(shopify_order_id)
            
            validation_result = {
                'valid': True,
                'order_details': {
                    'id': order.id,
                    'email': order.email,
                    'financial_status': order.financial_status,
                    'total_price': float(order.total_price),
                    'currency': order.currency,
                    'line_items_count': len(order.line_items),
                    'customer_id': order.customer.id if order.customer else None,
                    'tags': order.tags,
                    'created_at': order.created_at
                },
                'validation_checks': {}
            }
            
            # Validate email matches
            email_match = order.email == original_payment_data['customer_email']
            validation_result['validation_checks']['email_match'] = email_match
            if not email_match:
                validation_result['valid'] = False
            
            # Validate amount matches
            amount_match = abs(float(order.total_price) - float(original_payment_data['amount'])) < 0.01
            validation_result['validation_checks']['amount_match'] = amount_match
            if not amount_match:
                validation_result['valid'] = False
            
            # Validate currency matches
            currency_match = order.currency == original_payment_data['currency']
            validation_result['validation_checks']['currency_match'] = currency_match
            if not currency_match:
                validation_result['valid'] = False
            
            # Validate financial status
            financial_status_valid = order.financial_status == 'paid'
            validation_result['validation_checks']['financial_status_valid'] = financial_status_valid
            if not financial_status_valid:
                validation_result['valid'] = False
            
            # Validate line items
            line_items_valid = len(order.line_items) > 0
            validation_result['validation_checks']['line_items_valid'] = line_items_valid
            if not line_items_valid:
                validation_result['valid'] = False
            
            # Check if subscription plan is in line items
            plan_in_line_items = any(
                original_payment_data['subscription_plan'] in item.title 
                for item in order.line_items
            )
            validation_result['validation_checks']['plan_in_line_items'] = plan_in_line_items
            
            # Validate tags
            has_subsbase_tag = 'subsbase' in order.tags.lower() if order.tags else False
            validation_result['validation_checks']['has_subsbase_tag'] = has_subsbase_tag
            
            return validation_result
            
        except Exception as e:
            logger.error(f"Error validating Shopify order: {str(e)}")
            return {
                'valid': False,
                'error': str(e)
            }
    
    def validate_data_consistency(self, payment_record: Dict[str, Any], order_details: Dict[str, Any]) -> Dict[str, Any]:
        """Validate data consistency between Supabase and Shopify"""
        consistency_checks = {
            'shopify_order_id_match': payment_record.get('shopify_order_id') == order_details.get('id'),
            'email_consistency': payment_record.get('customer_email') == order_details.get('email'),
            'amount_consistency': abs(float(payment_record.get('amount', 0)) - float(order_details.get('total_price', 0))) < 0.01,
            'currency_consistency': payment_record.get('currency') == order_details.get('currency')
        }
        
        all_consistent = all(consistency_checks.values())
        
        return {
            'consistent': all_consistent,
            'checks': consistency_checks,
            'inconsistencies': [check for check, result in consistency_checks.items() if not result]
        }
    
    def run_single_test(self, test_case: str) -> Dict[str, Any]:
        """Run a single validation test"""
        logger.info(f"🧪 Running test case: {test_case}")
        
        test_result = {
            'test_case': test_case,
            'timestamp': datetime.now().isoformat(),
            'success': False,
            'steps': {},
            'errors': []
        }
        
        try:
            # Step 1: Generate test data
            payment_data = self.generate_test_payment_data(test_case)
            test_result['payment_data'] = payment_data
            test_result['steps']['data_generation'] = {'success': True}
            
            # Step 2: Send webhook request
            webhook_success, webhook_response = self.send_webhook_request(payment_data)
            test_result['steps']['webhook_request'] = {
                'success': webhook_success,
                'response': webhook_response
            }
            
            if not webhook_success:
                test_result['errors'].append(f"Webhook request failed: {webhook_response.get('error', 'Unknown error')}")
                return test_result
            
            # Wait for processing
            time.sleep(2)
            
            # Step 3: Validate payment storage
            payment_validation = self.validate_payment_storage(payment_data['payment_id'])
            test_result['steps']['payment_storage'] = payment_validation
            
            if not payment_validation['valid']:
                test_result['errors'].append(f"Payment storage validation failed: {payment_validation.get('error')}")
                return test_result
            
            payment_record = payment_validation['record']
            shopify_order_id = payment_record.get('shopify_order_id')
            
            if not shopify_order_id:
                test_result['errors'].append("No Shopify order ID found in payment record")
                return test_result
            
            # Step 4: Validate Shopify order
            order_validation = self.validate_shopify_order(shopify_order_id, payment_data)
            test_result['steps']['shopify_order'] = order_validation
            
            if not order_validation['valid']:
                test_result['errors'].append(f"Shopify order validation failed: {order_validation.get('error')}")
                return test_result
            
            # Step 5: Validate data consistency
            consistency_validation = self.validate_data_consistency(
                payment_record, 
                order_validation['order_details']
            )
            test_result['steps']['data_consistency'] = consistency_validation
            
            if not consistency_validation['consistent']:
                test_result['errors'].append(f"Data consistency validation failed: {consistency_validation['inconsistencies']}")
                return test_result
            
            # All steps passed
            test_result['success'] = True
            logger.info(f"✅ Test case {test_case} passed successfully")
            
        except Exception as e:
            logger.error(f"❌ Test case {test_case} failed with exception: {str(e)}")
            test_result['errors'].append(f"Exception: {str(e)}")
        
        return test_result
    
    def run_comprehensive_validation(self) -> Dict[str, Any]:
        """Run comprehensive validation with multiple test cases"""
        logger.info("🚀 Starting comprehensive checkout process validation")
        
        if not self.initialize_connections():
            return {
                'success': False,
                'error': 'Failed to initialize connections',
                'timestamp': datetime.now().isoformat()
            }
        
        test_cases = ['basic', 'high_amount', 'international', 'minimal', 'special_chars']
        results = {
            'overall_success': True,
            'timestamp': datetime.now().isoformat(),
            'test_cases': {},
            'summary': {
                'total_tests': len(test_cases),
                'passed': 0,
                'failed': 0,
                'errors': []
            }
        }
        
        for test_case in test_cases:
            try:
                test_result = self.run_single_test(test_case)
                results['test_cases'][test_case] = test_result
                
                if test_result['success']:
                    results['summary']['passed'] += 1
                else:
                    results['summary']['failed'] += 1
                    results['overall_success'] = False
                    results['summary']['errors'].extend(test_result['errors'])
                
                # Small delay between tests
                time.sleep(1)
                
            except Exception as e:
                logger.error(f"Failed to run test case {test_case}: {str(e)}")
                results['summary']['failed'] += 1
                results['overall_success'] = False
                results['summary']['errors'].append(f"Test case {test_case}: {str(e)}")
        
        # Generate summary report
        success_rate = (results['summary']['passed'] / results['summary']['total_tests']) * 100
        results['summary']['success_rate'] = success_rate
        
        logger.info(f"📊 Validation completed: {results['summary']['passed']}/{results['summary']['total_tests']} tests passed ({success_rate:.1f}%)")
        
        return results
    
    def generate_report(self, results: Dict[str, Any]) -> str:
        """Generate a detailed validation report"""
        report = []
        report.append("=" * 80)
        report.append("SUBSBASE-SHOPIFY CHECKOUT PROCESS VALIDATION REPORT")
        report.append("=" * 80)
        report.append(f"Timestamp: {results['timestamp']}")
        report.append(f"Overall Success: {'✅ PASS' if results['overall_success'] else '❌ FAIL'}")
        report.append(f"Success Rate: {results['summary']['success_rate']:.1f}%")
        report.append(f"Tests Passed: {results['summary']['passed']}/{results['summary']['total_tests']}")
        report.append("")
        
        # Test case details
        for test_case, test_result in results['test_cases'].items():
            report.append(f"Test Case: {test_case.upper()}")
            report.append("-" * 40)
            report.append(f"Status: {'✅ PASS' if test_result['success'] else '❌ FAIL'}")
            
            if test_result['success']:
                report.append("All validation steps completed successfully:")
                for step, step_result in test_result['steps'].items():
                    if isinstance(step_result, dict) and step_result.get('success'):
                        report.append(f"  ✅ {step.replace('_', ' ').title()}")
            else:
                report.append("Errors encountered:")
                for error in test_result['errors']:
                    report.append(f"  ❌ {error}")
            
            report.append("")
        
        # Overall errors
        if results['summary']['errors']:
            report.append("OVERALL ERRORS:")
            report.append("-" * 40)
            for error in results['summary']['errors']:
                report.append(f"❌ {error}")
            report.append("")
        
        # Recommendations
        report.append("RECOMMENDATIONS:")
        report.append("-" * 40)
        if results['overall_success']:
            report.append("✅ All tests passed! The checkout process is working correctly.")
            report.append("✅ The integration is ready for production use.")
        else:
            report.append("❌ Some tests failed. Please review the errors above.")
            report.append("❌ Fix the issues before deploying to production.")
        
        report.append("")
        report.append("=" * 80)
        
        return "\n".join(report)
    
    def save_results(self, results: Dict[str, Any], report: str):
        """Save validation results and report to files"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Save JSON results
        results_file = f"checkout_validation_results_{timestamp}.json"
        with open(results_file, 'w') as f:
            json.dump(results, f, indent=2, default=str)
        
        # Save text report
        report_file = f"checkout_validation_report_{timestamp}.txt"
        with open(report_file, 'w') as f:
            f.write(report)
        
        logger.info(f"📄 Results saved to: {results_file}")
        logger.info(f"📄 Report saved to: {report_file}")

def main():
    """Main function to run the validation"""
    validator = CheckoutProcessValidator()
    
    try:
        # Run comprehensive validation
        results = validator.run_comprehensive_validation()
        
        # Generate and display report
        report = validator.generate_report(results)
        print("\n" + report)
        
        # Save results
        validator.save_results(results, report)
        
        # Exit with appropriate code
        sys.exit(0 if results['overall_success'] else 1)
        
    except KeyboardInterrupt:
        logger.info("Validation interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Validation failed with exception: {str(e)}")
        sys.exit(1)

if __name__ == '__main__':
    main()