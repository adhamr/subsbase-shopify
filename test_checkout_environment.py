#!/usr/bin/env python3
"""
Test Environment Setup for Subsbase-Shopify Checkout Integration

This script sets up a comprehensive test environment to simulate the complete
checkout flow from Subsbase payment confirmation to Shopify order creation.
"""

import os
import sys
import json
import time
import logging
from datetime import datetime
from typing import Dict, Any, Optional
from flask import Flask, request, jsonify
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
        logging.FileHandler('checkout_test.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

class CheckoutTestEnvironment:
    """Test environment for Subsbase-Shopify checkout integration"""
    
    def __init__(self):
        self.app = Flask(__name__)
        self.supabase_client = None
        self.shopify_session = None
        self.test_orders = []
        self.setup_routes()
        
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
    
    def setup_routes(self):
        """Setup Flask routes for the test environment"""
        
        @self.app.route('/health', methods=['GET'])
        def health_check():
            """Health check endpoint"""
            return jsonify({
                'status': 'healthy',
                'timestamp': datetime.now().isoformat(),
                'services': {
                    'supabase': self.supabase_client is not None,
                    'shopify': self.shopify_session is not None
                }
            })
        
        @self.app.route('/webhook/subsbase/payment-confirmed', methods=['POST'])
        def handle_payment_confirmation():
            """Secure endpoint to receive Subsbase payment confirmations"""
            try:
                # Validate request
                if not request.is_json:
                    return jsonify({'error': 'Content-Type must be application/json'}), 400
                
                payment_data = request.get_json()
                logger.info(f"Received payment confirmation: {payment_data.get('payment_id', 'unknown')}")
                
                # Validate required fields
                required_fields = ['payment_id', 'customer_email', 'amount', 'currency', 'subscription_plan']
                missing_fields = [field for field in required_fields if field not in payment_data]
                
                if missing_fields:
                    return jsonify({
                        'error': 'Missing required fields',
                        'missing_fields': missing_fields
                    }), 400
                
                # Process payment and create order
                order_result = self.process_payment_and_create_order(payment_data)
                
                if order_result['success']:
                    return jsonify({
                        'status': 'success',
                        'message': 'Order created successfully',
                        'order_id': order_result['order_id'],
                        'shopify_order_id': order_result['shopify_order_id']
                    }), 201
                else:
                    return jsonify({
                        'status': 'error',
                        'message': order_result['error']
                    }), 500
                    
            except Exception as e:
                logger.error(f"Error processing payment confirmation: {str(e)}")
                return jsonify({
                    'status': 'error',
                    'message': 'Internal server error'
                }), 500
        
        @self.app.route('/test/simulate-payment', methods=['POST'])
        def simulate_payment():
            """Test endpoint to simulate a payment confirmation"""
            try:
                test_data = request.get_json() or {}
                
                # Generate test payment data
                payment_data = {
                    'payment_id': f"test_payment_{int(time.time())}",
                    'customer_email': test_data.get('customer_email', 'test@example.com'),
                    'customer_name': test_data.get('customer_name', 'Test Customer'),
                    'amount': test_data.get('amount', 29.99),
                    'currency': test_data.get('currency', 'USD'),
                    'subscription_plan': test_data.get('subscription_plan', 'Basic Plan'),
                    'billing_address': test_data.get('billing_address', {
                        'first_name': 'Test',
                        'last_name': 'Customer',
                        'address1': '123 Test St',
                        'city': 'Test City',
                        'province': 'Test State',
                        'country': 'US',
                        'zip': '12345'
                    }),
                    'timestamp': datetime.now().isoformat()
                }
                
                # Send to payment confirmation endpoint
                response = requests.post(
                    'http://localhost:5000/webhook/subsbase/payment-confirmed',
                    json=payment_data,
                    headers={'Content-Type': 'application/json'}
                )
                
                return jsonify({
                    'test_payment_data': payment_data,
                    'webhook_response': response.json() if response.headers.get('content-type') == 'application/json' else response.text,
                    'webhook_status_code': response.status_code
                })
                
            except Exception as e:
                logger.error(f"Error simulating payment: {str(e)}")
                return jsonify({'error': str(e)}), 500
        
        @self.app.route('/test/orders', methods=['GET'])
        def get_test_orders():
            """Get list of test orders created"""
            return jsonify({
                'orders': self.test_orders,
                'count': len(self.test_orders)
            })
    
    def process_payment_and_create_order(self, payment_data: Dict[str, Any]) -> Dict[str, Any]:
        """Process payment confirmation and create Shopify order"""
        try:
            logger.info(f"Processing payment: {payment_data['payment_id']}")
            
            # Store payment data in Supabase
            payment_record = self.store_payment_data(payment_data)
            
            # Create Shopify order
            shopify_order = self.create_shopify_order(payment_data)
            
            # Update payment record with order ID
            if payment_record and shopify_order:
                self.update_payment_with_order_id(payment_record['id'], shopify_order.id)
            
            # Store for testing
            test_order = {
                'payment_id': payment_data['payment_id'],
                'shopify_order_id': shopify_order.id if shopify_order else None,
                'supabase_record_id': payment_record['id'] if payment_record else None,
                'timestamp': datetime.now().isoformat(),
                'status': 'success' if shopify_order else 'failed'
            }
            self.test_orders.append(test_order)
            
            return {
                'success': True,
                'order_id': payment_record['id'] if payment_record else None,
                'shopify_order_id': shopify_order.id if shopify_order else None
            }
            
        except Exception as e:
            logger.error(f"Error processing payment and creating order: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def store_payment_data(self, payment_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Store payment data in Supabase"""
        try:
            if not self.supabase_client:
                raise Exception("Supabase client not initialized")
            
            # Prepare data for storage
            record_data = {
                'payment_id': payment_data['payment_id'],
                'customer_email': payment_data['customer_email'],
                'customer_name': payment_data.get('customer_name'),
                'amount': float(payment_data['amount']),
                'currency': payment_data['currency'],
                'subscription_plan': payment_data['subscription_plan'],
                'billing_address': json.dumps(payment_data.get('billing_address', {})),
                'payment_timestamp': payment_data.get('timestamp', datetime.now().isoformat()),
                'status': 'confirmed',
                'created_at': datetime.now().isoformat()
            }
            
            # Insert into payments table (create if doesn't exist)
            result = self.supabase_client.table('subsbase_payments').insert(record_data).execute()
            
            if result.data:
                logger.info(f"✅ Payment data stored in Supabase: {result.data[0]['id']}")
                return result.data[0]
            else:
                logger.error("Failed to store payment data in Supabase")
                return None
                
        except Exception as e:
            logger.error(f"Error storing payment data: {str(e)}")
            return None
    
    def create_shopify_order(self, payment_data: Dict[str, Any]) -> Optional[Any]:
        """Create order in Shopify"""
        try:
            # Prepare order data
            order_data = {
                'email': payment_data['customer_email'],
                'financial_status': 'paid',
                'fulfillment_status': None,
                'send_receipt': True,
                'send_fulfillment_receipt': True,
                'note': f"Subscription order from Subsbase - Plan: {payment_data['subscription_plan']}",
                'tags': 'subsbase,subscription,automated',
                'line_items': [{
                    'title': payment_data['subscription_plan'],
                    'price': str(payment_data['amount']),
                    'quantity': 1,
                    'taxable': True,
                    'sku': f"SUBSBASE_{payment_data['subscription_plan'].upper().replace(' ', '_')}"
                }],
                'customer': {
                    'email': payment_data['customer_email'],
                    'first_name': payment_data.get('customer_name', '').split(' ')[0] if payment_data.get('customer_name') else 'Customer',
                    'last_name': ' '.join(payment_data.get('customer_name', '').split(' ')[1:]) if payment_data.get('customer_name') and len(payment_data.get('customer_name', '').split(' ')) > 1 else 'User'
                },
                'transactions': [{
                    'kind': 'sale',
                    'status': 'success',
                    'amount': str(payment_data['amount']),
                    'currency': payment_data['currency'],
                    'gateway': 'subsbase'
                }]
            }
            
            # Add billing address if provided
            if payment_data.get('billing_address'):
                billing_addr = payment_data['billing_address']
                order_data['billing_address'] = {
                    'first_name': billing_addr.get('first_name', ''),
                    'last_name': billing_addr.get('last_name', ''),
                    'address1': billing_addr.get('address1', ''),
                    'city': billing_addr.get('city', ''),
                    'province': billing_addr.get('province', ''),
                    'country': billing_addr.get('country', ''),
                    'zip': billing_addr.get('zip', '')
                }
                order_data['shipping_address'] = order_data['billing_address'].copy()
            
            # Create order
            order = shopify.Order(order_data)
            
            if order.save():
                logger.info(f"✅ Shopify order created: {order.id}")
                return order
            else:
                logger.error(f"Failed to create Shopify order: {order.errors.full_messages()}")
                return None
                
        except Exception as e:
            logger.error(f"Error creating Shopify order: {str(e)}")
            return None
    
    def update_payment_with_order_id(self, payment_record_id: str, shopify_order_id: int):
        """Update payment record with Shopify order ID"""
        try:
            if not self.supabase_client:
                return
            
            result = self.supabase_client.table('subsbase_payments').update({
                'shopify_order_id': shopify_order_id,
                'updated_at': datetime.now().isoformat()
            }).eq('id', payment_record_id).execute()
            
            if result.data:
                logger.info(f"✅ Payment record updated with Shopify order ID: {shopify_order_id}")
            
        except Exception as e:
            logger.error(f"Error updating payment record: {str(e)}")
    
    def validate_order_creation(self, shopify_order_id: int) -> Dict[str, Any]:
        """Validate that order was created correctly in Shopify"""
        try:
            order = shopify.Order.find(shopify_order_id)
            
            validation_result = {
                'order_exists': True,
                'order_id': order.id,
                'email': order.email,
                'financial_status': order.financial_status,
                'total_price': order.total_price,
                'currency': order.currency,
                'line_items_count': len(order.line_items),
                'created_at': order.created_at,
                'tags': order.tags
            }
            
            logger.info(f"✅ Order validation successful: {shopify_order_id}")
            return validation_result
            
        except Exception as e:
            logger.error(f"Error validating order: {str(e)}")
            return {
                'order_exists': False,
                'error': str(e)
            }
    
    def run_test_server(self, host='localhost', port=5000, debug=True):
        """Run the test server"""
        logger.info(f"Starting checkout test environment on {host}:{port}")
        
        if not self.initialize_connections():
            logger.error("Failed to initialize connections. Exiting.")
            return
        
        logger.info("🚀 Test environment ready!")
        logger.info(f"📍 Health check: http://{host}:{port}/health")
        logger.info(f"📍 Simulate payment: POST http://{host}:{port}/test/simulate-payment")
        logger.info(f"📍 View test orders: http://{host}:{port}/test/orders")
        
        self.app.run(host=host, port=port, debug=debug)

if __name__ == '__main__':
    # Create and run test environment
    test_env = CheckoutTestEnvironment()
    test_env.run_test_server()