from flask import Flask, request, jsonify, render_template_string
import os
import json
import logging
import hashlib
import hmac
import time
from datetime import datetime
from typing import Dict, Any, Optional, List
from concurrent.futures import ThreadPoolExecutor
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import threading
from queue import Queue
import signal
import sys
from dotenv import load_dotenv
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP

# Load environment variables
load_dotenv()

# Configure logging
log_level = os.getenv('LOG_LEVEL', 'INFO').upper()
log_file = os.getenv('LOG_FILE', 'logs/webhook_service.log')

# Create logs directory if it doesn't exist
os.makedirs(os.path.dirname(log_file) if os.path.dirname(log_file) else 'logs', exist_ok=True)

logging.basicConfig(
    level=getattr(logging, log_level),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

app = Flask(__name__)

@dataclass
class ShopifyConfig:
    """Shopify API configuration"""
    api_key: str
    api_secret: str
    access_token: str
    shop_domain: str
    api_version: str = '2023-10'
    
    @property
    def base_url(self) -> str:
        return f"https://{self.shop_domain}/admin/api/{self.api_version}"
    
    @property
    def headers(self) -> Dict[str, str]:
        return {
            'X-Shopify-Access-Token': self.access_token,
            'Content-Type': 'application/json'
        }

@dataclass
class OrderLineItem:
    """Shopify order line item"""
    variant_id: Optional[int]
    product_id: Optional[int]
    title: str
    quantity: int
    price: str
    sku: Optional[str] = None
    vendor: Optional[str] = None
    fulfillment_service: str = 'manual'
    requires_shipping: bool = True
    taxable: bool = True
    gift_card: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        item = {
            'title': self.title,
            'quantity': self.quantity,
            'price': self.price,
            'fulfillment_service': self.fulfillment_service,
            'requires_shipping': self.requires_shipping,
            'taxable': self.taxable,
            'gift_card': self.gift_card
        }
        
        if self.variant_id:
            item['variant_id'] = self.variant_id
        if self.product_id:
            item['product_id'] = self.product_id
        if self.sku:
            item['sku'] = self.sku
        if self.vendor:
            item['vendor'] = self.vendor
            
        return item

@dataclass
class ShopifyCustomer:
    """Shopify customer information"""
    email: str
    first_name: str
    last_name: str
    phone: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        customer = {
            'email': self.email,
            'first_name': self.first_name,
            'last_name': self.last_name
        }
        
        if self.phone:
            customer['phone'] = self.phone
            
        return customer

@dataclass
class ShopifyAddress:
    """Shopify address information"""
    first_name: str
    last_name: str
    address1: str
    city: str
    province: str
    country: str
    zip: str
    phone: Optional[str] = None
    address2: Optional[str] = None
    company: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        address = {
            'first_name': self.first_name,
            'last_name': self.last_name,
            'address1': self.address1,
            'city': self.city,
            'province': self.province,
            'country': self.country,
            'zip': self.zip
        }
        
        if self.phone:
            address['phone'] = self.phone
        if self.address2:
            address['address2'] = self.address2
        if self.company:
            address['company'] = self.company
            
        return address

class ShopifyOrderCreator:
    """Handles Shopify order creation"""
    
    def __init__(self, config: ShopifyConfig):
        self.config = config
        self.session = requests.Session()
        self.session.headers.update(config.headers)
        
    def create_order(self, order_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create an order in Shopify"""
        try:
            # Validate required fields
            self._validate_order_data(order_data)
            
            # Prepare order payload
            payload = self._prepare_order_payload(order_data)
            
            # Log the request if enabled
            if os.getenv('LOG_SHOPIFY_RESPONSES', 'true').lower() == 'true':
                logger.info(f"Creating Shopify order with payload: {json.dumps(payload, indent=2)}")
            
            # Make API request with retry logic
            response = self._make_request_with_retry(
                'POST',
                f"{self.config.base_url}/orders.json",
                json=payload
            )
            
            if response.status_code == 201:
                order = response.json()['order']
                logger.info(f"Successfully created Shopify order: {order['id']}")
                return {
                    'success': True,
                    'order_id': order['id'],
                    'order_number': order.get('order_number'),
                    'order': order
                }
            else:
                error_msg = f"Failed to create order: {response.status_code} - {response.text}"
                logger.error(error_msg)
                return {
                    'success': False,
                    'error': error_msg,
                    'status_code': response.status_code
                }
                
        except Exception as e:
            logger.error(f"Error creating Shopify order: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _validate_order_data(self, order_data: Dict[str, Any]) -> None:
        """Validate required order data"""
        required_fields = ['line_items', 'customer']
        
        for field in required_fields:
            if field not in order_data:
                raise ValueError(f"Missing required field: {field}")
        
        # Validate line items
        if not order_data['line_items'] or not isinstance(order_data['line_items'], list):
            raise ValueError("line_items must be a non-empty list")
        
        for i, item in enumerate(order_data['line_items']):
            if not isinstance(item, dict):
                raise ValueError(f"Line item {i} must be a dictionary")
            
            # Required fields for each line item
            required_item_fields = ['title', 'quantity', 'price']
            for field in required_item_fields:
                if field not in item:
                    raise ValueError(f"Line item {i} missing required field: {field}")
            
            # Validate field types and values
            if not isinstance(item['title'], str) or not item['title'].strip():
                raise ValueError(f"Line item {i} title must be a non-empty string")
            
            if not isinstance(item['quantity'], int) or item['quantity'] <= 0:
                raise ValueError(f"Line item {i} quantity must be a positive integer")
            
            # Validate price format
            try:
                price_value = float(item['price'])
                if price_value < 0:
                    raise ValueError(f"Line item {i} price must be non-negative")
                # Ensure price has at most 2 decimal places
                if len(str(item['price']).split('.')[-1]) > 2:
                    item['price'] = f"{price_value:.2f}"
            except (ValueError, TypeError):
                raise ValueError(f"Line item {i} price must be a valid number")
            
            # Validate optional fields
            if 'variant_id' in item and item['variant_id'] is not None:
                if not isinstance(item['variant_id'], int) or item['variant_id'] <= 0:
                    raise ValueError(f"Line item {i} variant_id must be a positive integer")
            
            if 'product_id' in item and item['product_id'] is not None:
                if not isinstance(item['product_id'], int) or item['product_id'] <= 0:
                    raise ValueError(f"Line item {i} product_id must be a positive integer")
        
        # Validate customer
        customer = order_data['customer']
        if not isinstance(customer, dict):
            raise ValueError("customer must be a dictionary")
        
        # Required customer fields
        if 'email' not in customer or not customer['email']:
            raise ValueError("customer must have a valid email")
        
        # Validate email format
        email = customer['email']
        if not self._is_valid_email(email):
            raise ValueError(f"Invalid email format: {email}")
        
        # Validate optional customer fields
        if 'first_name' in customer and customer['first_name'] is not None:
            if not isinstance(customer['first_name'], str):
                raise ValueError("customer first_name must be a string")
        
        if 'last_name' in customer and customer['last_name'] is not None:
            if not isinstance(customer['last_name'], str):
                raise ValueError("customer last_name must be a string")
        
        if 'phone' in customer and customer['phone'] is not None:
            if not isinstance(customer['phone'], str):
                raise ValueError("customer phone must be a string")
        
        # Validate addresses if present
        for address_type in ['billing_address', 'shipping_address']:
            if address_type in order_data:
                self._validate_address(order_data[address_type], address_type)
        
        # Validate currency if present
        if 'currency' in order_data:
            currency = order_data['currency']
            if not isinstance(currency, str) or len(currency) != 3:
                raise ValueError("currency must be a 3-letter ISO currency code")
            order_data['currency'] = currency.upper()
    
    def _is_valid_email(self, email: str) -> bool:
        """Basic email validation"""
        import re
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None
    
    def _validate_address(self, address: Dict[str, Any], address_type: str) -> None:
        """Validate address data"""
        if not isinstance(address, dict):
            raise ValueError(f"{address_type} must be a dictionary")
        
        required_address_fields = ['first_name', 'last_name', 'address1', 'city', 'country']
        
        for field in required_address_fields:
            if field not in address or not address[field]:
                raise ValueError(f"{address_type} missing required field: {field}")
            if not isinstance(address[field], str):
                raise ValueError(f"{address_type} {field} must be a string")
        
        # Validate optional fields
        optional_fields = ['address2', 'company', 'phone', 'province', 'zip']
        for field in optional_fields:
            if field in address and address[field] is not None:
                if not isinstance(address[field], str):
                    raise ValueError(f"{address_type} {field} must be a string")
        
        # Country code validation (basic)
        country = address['country'].upper()
        if len(country) not in [2, 3]:  # ISO 2 or 3 letter codes
            raise ValueError(f"{address_type} country must be a valid ISO country code")
        address['country'] = country
    
    def _prepare_order_payload(self, order_data: Dict[str, Any]) -> Dict[str, Any]:
        """Prepare the order payload for Shopify API"""
        # Get configuration values
        financial_status = os.getenv('DEFAULT_FINANCIAL_STATUS', 'paid')
        fulfillment_service = os.getenv('DEFAULT_FULFILLMENT_SERVICE', 'manual')
        inventory_policy = os.getenv('DEFAULT_INVENTORY_POLICY', 'continue')
        send_receipt = os.getenv('SEND_EMAIL_RECEIPT', 'true').lower() == 'true'
        send_fulfillment_receipt = os.getenv('SEND_FULFILLMENT_RECEIPT', 'false').lower() == 'true'
        default_tags = os.getenv('DEFAULT_ORDER_TAGS', 'subscription,subabase,webhook')
        note_template = os.getenv('ORDER_NOTE_TEMPLATE', 'Subscription order created from Subabase webhook')
        
        # Build the order payload
        payload = {
            'order': {
                'line_items': order_data['line_items'],
                'customer': order_data['customer'],
                'financial_status': financial_status,
                'send_receipt': send_receipt,
                'send_fulfillment_receipt': send_fulfillment_receipt,
                'inventory_behaviour': inventory_policy,
                'tags': default_tags,
                'note': self._format_note_template(note_template, order_data),
                'processed_at': datetime.utcnow().isoformat() + 'Z'
            }
        }
        
        # Add optional fields
        if 'billing_address' in order_data:
            payload['order']['billing_address'] = order_data['billing_address']
        
        if 'shipping_address' in order_data:
            payload['order']['shipping_address'] = order_data['shipping_address']
        
        if 'shipping_lines' in order_data:
            payload['order']['shipping_lines'] = order_data['shipping_lines']
        
        if 'tax_lines' in order_data:
            payload['order']['tax_lines'] = order_data['tax_lines']
        
        if 'discount_codes' in order_data:
            payload['order']['discount_codes'] = order_data['discount_codes']
        
        if 'currency' in order_data:
            payload['order']['currency'] = order_data['currency']
        
        return payload
    
    def _format_note_template(self, template: str, order_data: Dict[str, Any]) -> str:
        """Format the order note template with dynamic values"""
        try:
            # Extract common values for template formatting
            format_values = {
                'customer_email': order_data.get('customer', {}).get('email', ''),
                'subscription_id': order_data.get('subscription_id', ''),
                'webhook_id': order_data.get('webhook_id', ''),
                'timestamp': datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')
            }
            
            return template.format(**format_values)
        except (KeyError, ValueError):
            # If template formatting fails, return the template as-is
            return template
    
    def _make_request_with_retry(self, method: str, url: str, **kwargs) -> requests.Response:
        """Make HTTP request with retry logic"""
        max_retries = int(os.getenv('MAX_RETRY_ATTEMPTS', '3'))
        retry_delay = float(os.getenv('RETRY_DELAY', '5'))
        rate_limit_delay = float(os.getenv('SHOPIFY_RATE_LIMIT_DELAY', '0.5'))
        
        for attempt in range(max_retries + 1):
            try:
                # Add rate limiting delay
                if attempt > 0:
                    time.sleep(rate_limit_delay)
                
                response = self.session.request(method, url, timeout=30, **kwargs)
                
                # Handle rate limiting
                if response.status_code == 429:
                    retry_after = int(response.headers.get('Retry-After', retry_delay))
                    logger.warning(f"Rate limited, waiting {retry_after} seconds before retry {attempt + 1}")
                    time.sleep(retry_after)
                    continue
                
                return response
                
            except requests.exceptions.RequestException as e:
                if attempt == max_retries:
                    raise e
                
                logger.warning(f"Request failed (attempt {attempt + 1}): {str(e)}")
                time.sleep(retry_delay * (attempt + 1))  # Exponential backoff
        
        raise requests.exceptions.RequestException("Max retries exceeded")

class WebhookConfig:
    """Configuration management for webhook service"""
    
    def __init__(self):
        self.SUBBASE_WEBHOOK_SECRET = os.getenv('SUBBASE_WEBHOOK_SECRET', '')
        self.SHOPIFY_API_KEY = os.getenv('SHOPIFY_API_KEY', '')
        self.SHOPIFY_API_SECRET = os.getenv('SHOPIFY_API_SECRET', '')
        self.SHOPIFY_ACCESS_TOKEN = os.getenv('SHOPIFY_ACCESS_TOKEN', '')
        self.SHOPIFY_SHOP_DOMAIN = os.getenv('SHOPIFY_SHOP_DOMAIN', '')
        self.MAX_WORKERS = int(os.getenv('MAX_WORKERS', '5'))
        self.RETRY_ATTEMPTS = int(os.getenv('RETRY_ATTEMPTS', '3'))
        self.RETRY_DELAY = int(os.getenv('RETRY_DELAY', '5'))
        
    def validate(self) -> bool:
        """Validate required configuration"""
        required_vars = [
            'SUBBASE_WEBHOOK_SECRET',
            'SHOPIFY_API_KEY', 
            'SHOPIFY_API_SECRET',
            'SHOPIFY_ACCESS_TOKEN',
            'SHOPIFY_SHOP_DOMAIN'
        ]
        
        missing = [var for var in required_vars if not getattr(self, var)]
        if missing:
            logger.warning(f"Missing environment variables: {missing}")
            logger.warning("Running in DEMO MODE - some features may not work")
            return True  # Allow demo mode
        return True

class WebhookSecurity:
    """Handle webhook security and signature verification"""
    
    def __init__(self, secret: str):
        self.secret = secret.encode('utf-8')
    
    def verify_signature(self, payload: bytes, signature: str) -> bool:
        """Verify Subbase webhook signature"""
        try:
            # Remove 'sha256=' prefix if present
            if signature.startswith('sha256='):
                signature = signature[7:]
            
            # Calculate expected signature
            expected_signature = hmac.new(
                self.secret,
                payload,
                hashlib.sha256
            ).hexdigest()
            
            # Compare signatures securely
            return hmac.compare_digest(expected_signature, signature)
        except Exception as e:
            logger.error(f"Signature verification error: {e}")
            return False

class SubbasePayloadParser:
    """Parse and validate Subbase webhook payloads"""
    
    @staticmethod
    def parse_payload(payload: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Parse Subbase webhook payload"""
        try:
            # Validate required fields based on Subbase webhook structure
            required_fields = ['event_type', 'data', 'timestamp']
            
            for field in required_fields:
                if field not in payload:
                    logger.error(f"Missing required field: {field}")
                    return None
            
            event_type = payload.get('event_type')
            data = payload.get('data', {})
            
            # Validate event types we can process
            supported_events = [
                'subscription.created',
                'subscription.updated', 
                'subscription.cancelled',
                'payment.succeeded',
                'payment.failed',
                'invoice.created',
                'customer.created',
                'customer.updated'
            ]
            
            if event_type not in supported_events:
                logger.warning(f"Unsupported event type: {event_type}. Supported events: {', '.join(supported_events)}")
                # Return a minimal structure for unsupported events to allow graceful handling
                return {
                    'event_type': event_type,
                    'data': data,
                    'timestamp': payload.get('timestamp'),
                    'unsupported': True,
                    'customer_id': data.get('customer_id'),
                    'customer_email': data.get('customer_email') or data.get('email'),
                    'raw_payload': payload  # Keep original payload for debugging
                }
            
            return {
                'event_type': event_type,
                'data': data,
                'timestamp': payload.get('timestamp'),
                'customer_id': data.get('customer_id'),
                'subscription_id': data.get('subscription_id'),
                'amount': data.get('amount'),
                'currency': data.get('currency', 'USD'),
                'product_id': data.get('product_id'),
                'plan_id': data.get('plan_id'),
                'customer_email': data.get('customer_email') or data.get('email'),
                'customer_name': data.get('customer_name') or data.get('name'),
                'payment_status': data.get('payment_status'),
                'failure_reason': data.get('failure_reason'),
                'invoice_id': data.get('invoice_id'),
                'trial_end_date': data.get('trial_end_date'),
                'next_billing_date': data.get('next_billing_date')
            }
            
        except Exception as e:
            logger.error(f"Payload parsing error: {e}")
            return None

class ShopifyOrderTransformer:
    """Transform Subbase data to Shopify order format"""
    
    @staticmethod
    def transform_to_shopify_order(subbase_data: Dict[str, Any]) -> Dict[str, Any]:
        """Transform Subbase webhook data to Shopify order format"""
        try:
            event_type = subbase_data.get('event_type')
            data = subbase_data.get('data', {})
            
            # Determine financial status based on event type
            financial_status = 'pending'
            if event_type == 'payment.succeeded':
                financial_status = 'paid'
            elif event_type == 'payment.failed':
                financial_status = 'pending'
            elif event_type == 'subscription.cancelled':
                financial_status = 'refunded'
            
            # Handle customer-only events differently
            if event_type in ['customer.created', 'customer.updated']:
                # For customer events, we might not create an order but update customer info
                # Return a customer update structure instead
                return {
                    'customer_update': {
                        'email': subbase_data.get('customer_email') or data.get('email', ''),
                        'first_name': subbase_data.get('customer_name', '').split(' ')[0] if subbase_data.get('customer_name') else data.get('first_name', ''),
                        'last_name': ' '.join(subbase_data.get('customer_name', '').split(' ')[1:]) if subbase_data.get('customer_name') else data.get('last_name', ''),
                        'phone': data.get('phone', ''),
                        'tags': f"subbase,{event_type},customer"
                    }
                }
            
            # Base order structure for subscription and payment events
            order = {
                'order': {
                    'email': subbase_data.get('customer_email') or data.get('customer_email', ''),
                    'financial_status': financial_status,
                    'fulfillment_status': None,
                    'send_receipt': True,
                    'send_fulfillment_receipt': True,
                    'note': f"Created from Subbase webhook - Event: {event_type}",
                    'tags': f"subbase,{event_type},subscription",
                    'source_name': 'subbase_webhook',
                    'line_items': [],
                    'customer': {
                        'email': subbase_data.get('customer_email') or data.get('customer_email') or data.get('email', ''),
                        'first_name': (
                            data.get('customer_first_name') or 
                            data.get('first_name') or 
                            (subbase_data.get('customer_name', '').split(' ')[0] if subbase_data.get('customer_name') else '') or
                            data.get('customer', {}).get('first_name', '') or
                            'Customer'
                        ),
                        'last_name': (
                            data.get('customer_last_name') or 
                            data.get('last_name') or 
                            (' '.join(subbase_data.get('customer_name', '').split(' ')[1:]) if subbase_data.get('customer_name') else '') or
                            data.get('customer', {}).get('last_name', '') or
                            'Unknown'
                        ),
                        'phone': (
                            data.get('customer_phone') or 
                            data.get('phone') or 
                            data.get('customer', {}).get('phone', '')
                        )
                    },
                    'billing_address': {
                        'first_name': (
                            data.get('customer_first_name') or 
                            data.get('first_name') or 
                            (subbase_data.get('customer_name', '').split(' ')[0] if subbase_data.get('customer_name') else '') or
                            'Customer'
                        ),
                        'last_name': (
                            data.get('customer_last_name') or 
                            data.get('last_name') or 
                            (' '.join(subbase_data.get('customer_name', '').split(' ')[1:]) if subbase_data.get('customer_name') else '') or
                            'Unknown'
                        ),
                        'address1': data.get('billing_address') or data.get('address1') or '123 Default St',
                        'city': data.get('billing_city') or data.get('city') or 'Default City',
                        'province': data.get('billing_state') or data.get('province') or data.get('state') or 'Default State',
                        'country': data.get('billing_country') or data.get('country') or 'US',
                        'zip': data.get('billing_zip') or data.get('zip') or data.get('postal_code') or '00000'
                    }
                }
            }
            
            # Add line items based on subscription/product data
            amount = subbase_data.get('amount') or data.get('amount') or data.get('total') or '0.00'
            if (data.get('product_id') or data.get('plan_id')) and float(str(amount)) > 0:
                plan_name = (
                    subbase_data.get('plan_name') or 
                    data.get('plan_name') or 
                    data.get('product_name') or 
                    data.get('subscription', {}).get('plan_name') or
                    'Subscription Plan'
                )
                subscription_id = (
                    subbase_data.get('subscription_id') or 
                    data.get('subscription_id') or 
                    data.get('id') or 
                    f"SUB-{int(time.time())}"
                )
                
                line_item = {
                    'title': data.get('product_name', f"Subscription - {plan_name}"),
                    'price': str(amount),
                    'quantity': data.get('quantity', 1),
                    'sku': data.get('product_sku') or data.get('plan_id') or f"SUB-{subscription_id}",
                    'variant_title': plan_name,
                    'vendor': 'Subbase',
                    'product_id': data.get('product_id'),
                    'variant_id': data.get('variant_id')
                }
                order['order']['line_items'].append(line_item)
            
            # Add transaction data for payment events
            transaction_amount = subbase_data.get('amount') or data.get('amount') or data.get('total') or '0.00'
            transaction_currency = subbase_data.get('currency') or data.get('currency') or 'USD'
            
            if event_type == 'payment.succeeded':
                order['order']['transactions'] = [{
                    'kind': 'sale',
                    'status': 'success',
                    'amount': str(transaction_amount),
                    'currency': transaction_currency,
                    'gateway': 'subbase',
                    'source_name': 'subbase_webhook'
                }]
            elif event_type == 'payment.failed':
                order['order']['transactions'] = [{
                    'kind': 'sale',
                    'status': 'failure',
                    'amount': str(transaction_amount),
                    'currency': transaction_currency,
                    'gateway': 'subbase',
                    'source_name': 'subbase_webhook',
                    'message': subbase_data.get('failure_reason') or data.get('failure_reason') or 'Payment failed'
                }]
                # Add failure reason to order note
                failure_reason = subbase_data.get('failure_reason') or data.get('failure_reason')
                if failure_reason:
                    order['order']['note'] += f" - Failure reason: {failure_reason}"
            
            # Add additional metadata for specific events
            if event_type == 'subscription.cancelled':
                cancelled_at = subbase_data.get('timestamp') or data.get('cancelled_at') or data.get('timestamp')
                order['order']['cancelled_at'] = cancelled_at
                cancel_reason = (
                    subbase_data.get('cancel_reason') or 
                    data.get('cancel_reason') or 
                    data.get('cancellation_reason') or 
                    'customer'
                )
                order['order']['cancel_reason'] = cancel_reason
            elif event_type == 'invoice.created':
                invoice_id = subbase_data.get('invoice_id') or data.get('invoice_id') or data.get('id')
                if invoice_id:
                    order['order']['note'] += f" - Invoice ID: {invoice_id}"
            elif event_type == 'subscription.updated':
                next_billing = (
                    subbase_data.get('next_billing_date') or 
                    data.get('next_billing_date') or 
                    data.get('next_billing') or
                    data.get('billing_cycle_anchor')
                )
                if next_billing:
                    order['order']['note'] += f" - Next billing: {next_billing}"
            
            return order
            
        except Exception as e:
            logger.error(f"Order transformation error: {e}")
            return None

class ShopifyAPIClient:
    """Shopify API client with rate limiting and retry logic"""
    
    def __init__(self, shop_domain: str, access_token: str):
        self.shop_domain = shop_domain
        self.access_token = access_token
        self.base_url = f"https://{shop_domain}.myshopify.com/admin/api/2023-10"
        
        # Configure session with retry strategy
        self.session = requests.Session()
        retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["HEAD", "GET", "POST", "PUT", "DELETE"]
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
        
        # Rate limiting
        self.last_request_time = 0
        self.min_request_interval = 0.5  # 2 requests per second max
        self.request_lock = threading.Lock()
    
    def _make_request(self, method: str, endpoint: str, data: Dict = None) -> Optional[Dict]:
        """Make rate-limited request to Shopify API"""
        with self.request_lock:
            # Rate limiting
            current_time = time.time()
            time_since_last = current_time - self.last_request_time
            if time_since_last < self.min_request_interval:
                time.sleep(self.min_request_interval - time_since_last)
            
            url = f"{self.base_url}/{endpoint}"
            headers = {
                'X-Shopify-Access-Token': self.access_token,
                'Content-Type': 'application/json'
            }
            
            try:
                response = self.session.request(
                    method=method,
                    url=url,
                    headers=headers,
                    json=data,
                    timeout=30
                )
                
                self.last_request_time = time.time()
                
                if response.status_code == 429:
                    # Rate limited - wait and retry
                    retry_after = int(response.headers.get('Retry-After', 2))
                    logger.warning(f"Rate limited, waiting {retry_after} seconds")
                    time.sleep(retry_after)
                    return self._make_request(method, endpoint, data)
                
                response.raise_for_status()
                return response.json()
                
            except requests.exceptions.RequestException as e:
                logger.error(f"Shopify API request failed: {e}")
                return None
    
    def create_order(self, order_data: Dict[str, Any]) -> Optional[Dict]:
        """Create order in Shopify"""
        return self._make_request('POST', 'orders.json', order_data)
    
    def get_order(self, order_id: str) -> Optional[Dict]:
        """Get order from Shopify"""
        return self._make_request('GET', f'orders/{order_id}.json')
    
    def update_order(self, order_id: str, order_data: Dict[str, Any]) -> Optional[Dict]:
        """Update order in Shopify"""
        return self._make_request('PUT', f'orders/{order_id}.json', order_data)

class OrderProcessor:
    """Process orders with error handling and retry logic"""
    
    def __init__(self, shopify_client: ShopifyAPIClient, config: WebhookConfig):
        self.shopify_client = shopify_client
        self.config = config
        self.processing_queue = Queue()
        self.executor = ThreadPoolExecutor(max_workers=config.MAX_WORKERS)
        self.transformer = ShopifyOrderTransformer()
    
    def process_webhook(self, subbase_data: Dict[str, Any]) -> bool:
        """Process webhook data and create Shopify order or update customer"""
        try:
            # Handle unsupported events gracefully
            if subbase_data.get('unsupported'):
                event_type = subbase_data.get('event_type')
                customer_email = subbase_data.get('customer_email', 'unknown')
                logger.info(f"Received unsupported event '{event_type}' for customer {customer_email}. Event logged but not processed.")
                return True  # Return success to acknowledge receipt
            
            # Transform data to Shopify format
            transformed_data = self.transformer.transform_to_shopify_order(subbase_data)
            if not transformed_data:
                logger.error("Failed to transform Subbase data to Shopify format")
                return False
            
            # Handle customer update events differently
            if 'customer_update' in transformed_data:
                logger.info(f"Processing customer update for event: {subbase_data.get('event_type')}")
                # For customer events, we just log the update (could extend to update customer via API)
                customer_email = transformed_data['customer_update'].get('email')
                logger.info(f"Customer update processed for: {customer_email}")
                return True
            
            # Process regular order creation
            shopify_order = transformed_data
            
            # Attempt to create order with retries
            for attempt in range(self.config.RETRY_ATTEMPTS):
                try:
                    result = self.shopify_client.create_order(shopify_order)
                    if result:
                        order_id = result.get('order', {}).get('id')
                        event_type = subbase_data.get('event_type')
                        logger.info(f"Successfully created Shopify order: {order_id} for event: {event_type}")
                        return True
                    else:
                        logger.error(f"Failed to create order, attempt {attempt + 1}")
                        
                except Exception as e:
                    logger.error(f"Order creation attempt {attempt + 1} failed: {e}")
                
                if attempt < self.config.RETRY_ATTEMPTS - 1:
                    time.sleep(self.config.RETRY_DELAY * (attempt + 1))
            
            logger.error("All retry attempts failed for order creation")
            return False
            
        except Exception as e:
            logger.error(f"Order processing error: {e}")
            return False
    
    def process_async(self, subbase_data: Dict[str, Any]):
        """Process webhook asynchronously"""
        future = self.executor.submit(self.process_webhook, subbase_data)
        return future

# Global instances
config = WebhookConfig()
security = WebhookSecurity(config.SUBBASE_WEBHOOK_SECRET)
parser = SubbasePayloadParser()
shopify_client = ShopifyAPIClient(config.SHOPIFY_SHOP_DOMAIN, config.SHOPIFY_ACCESS_TOKEN)
processor = OrderProcessor(shopify_client, config)

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
        'service': 'subbase-shopify-webhook'
    }), 200

@app.route('/', methods=['GET'])
def webhook_tester():
    """Serve the webhook testing interface"""
    try:
        import os
        current_dir = os.path.dirname(os.path.abspath(__file__))
        html_path = os.path.join(current_dir, 'webhook_tester.html')
        with open(html_path, 'r', encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        return '''
        <!DOCTYPE html>
        <html>
        <head><title>Webhook Service</title></head>
        <body>
            <h1>Subbase-Shopify Webhook Service</h1>
            <p>Service is running. Webhook endpoint: <code>/webhook</code></p>
            <p>Health check: <code>/health</code></p>
            <p>Note: webhook_tester.html not found. Please ensure it's in the same directory.</p>
        </body>
        </html>
        '''

@app.route('/test', methods=['GET'])
def test_interface():
    """Alternative route for the testing interface"""
    return webhook_tester()

@app.route('/webhook/subbase', methods=['POST'])
def handle_subbase_webhook():
    """Main webhook endpoint for Subbase notifications"""
    try:
        # Get raw payload and signature
        payload = request.get_data()
        signature = request.headers.get('X-Subbase-Signature', '')
        
        # Verify signature
        if not security.verify_signature(payload, signature):
            logger.warning("Invalid webhook signature")
            return jsonify({'error': 'Invalid signature'}), 401
        
        # Parse JSON payload
        try:
            json_payload = json.loads(payload.decode('utf-8'))
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON payload: {e}")
            return jsonify({'error': 'Invalid JSON'}), 400
        
        # Parse and validate Subbase data
        parsed_data = parser.parse_payload(json_payload)
        if not parsed_data:
            logger.error("Failed to parse Subbase payload")
            return jsonify({'error': 'Invalid payload format'}), 400
        
        # Check if this is an unsupported event
        if parsed_data.get('unsupported'):
            event_type = parsed_data.get('event_type')
            logger.info(f"Received unsupported event type: {event_type}")
            return jsonify({
                'status': 'acknowledged',
                'message': f'Event type "{event_type}" is not currently supported but has been logged',
                'event_type': event_type,
                'supported_events': [
                    'subscription.created', 'subscription.updated', 'subscription.cancelled',
                    'payment.succeeded', 'payment.failed', 'invoice.created',
                    'customer.created', 'customer.updated'
                ]
            }), 200
        
        # Process webhook asynchronously
        future = processor.process_async(parsed_data)
        
        # Log webhook received
        logger.info(f"Webhook received - Event: {parsed_data.get('event_type')}, Customer: {parsed_data.get('customer_id')}")
        
        return jsonify({
            'status': 'accepted',
            'message': 'Webhook received and queued for processing',
            'event_type': parsed_data.get('event_type')
        }), 202
        
    except Exception as e:
        logger.error(f"Webhook processing error: {e}")
        return jsonify({'error': 'Internal server error'}), 500

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500

def signal_handler(sig, frame):
    """Handle shutdown signals gracefully"""
    logger.info("Shutting down webhook service...")
    processor.executor.shutdown(wait=True)
    sys.exit(0)

if __name__ == '__main__':
    # Validate configuration
    if not config.validate():
        logger.error("Configuration validation failed")
        sys.exit(1)
    
    # Set up signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    logger.info("Starting Subbase-Shopify webhook service...")
    
    # Run Flask app
    app.run(
        host='0.0.0.0',
        port=int(os.getenv('PORT', 5000)),
        debug=False,
        threaded=True
    )