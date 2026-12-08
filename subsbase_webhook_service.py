#!/usr/bin/env python3
"""
Subsbase Webhook Service

Secure endpoint service to receive and process payment confirmations from Subsbase.
Includes authentication, validation, and automatic order creation in Shopify.
"""

import os
import sys
import json
import hmac
import hashlib
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, Tuple
from flask import Flask, request, jsonify, abort
import requests
from supabase import create_client, Client
import shopify
from dotenv import load_dotenv
import jwt
from functools import wraps
from flask_graphql import GraphQLView
from graphql_service import create_graphql_executor, schema

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('subsbase_webhook.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

class SubsbaseWebhookService:
    """Secure webhook service for Subsbase payment confirmations"""
    
    def __init__(self):
        self.app = Flask(__name__)
        self.supabase_client = None
        self.webhook_secret = os.getenv('SUBSBASE_WEBHOOK_SECRET')
        self.api_key = os.getenv('SUBSBASE_API_KEY')
        self.jwt_secret = os.getenv('JWT_SECRET', 'your-jwt-secret-key')
        self.graphql_executor = None
        self.setup_routes()
        self.initialize_connections()
        
    def initialize_connections(self) -> bool:
        """Initialize connections to Supabase and Shopify"""
        try:
            # Initialize Supabase
            supabase_url = os.getenv('SUPABASE_URL')
            supabase_key = os.getenv('SUPABASE_SERVICE_ROLE_KEY')
            
            if not supabase_url or not supabase_key:
                logger.error("Missing Supabase credentials")
                return False
            
            # Create Supabase client with service role key for backend operations
            self.supabase_client = create_client(supabase_url, supabase_key)
            logger.info("[SUCCESS] Supabase connection initialized")
            
            # Initialize GraphQL executor
            self.graphql_executor = create_graphql_executor(self.supabase_client)
            logger.info("GraphQL executor initialized successfully")
            
            # Initialize Shopify
            shop_url = os.getenv('SHOPIFY_SHOP_DOMAIN')
            access_token = os.getenv('SHOPIFY_ACCESS_TOKEN')
            api_version = '2023-10'  # Use stable API version
            
            if not shop_url or not access_token:
                logger.warning("Missing Shopify credentials - some features may not work")
            else:
                # Configure Shopify session with proper API version
                shopify.ShopifyResource.set_site(f"https://{shop_url}/admin/api/{api_version}")
                shopify.ShopifyResource.set_headers({"X-Shopify-Access-Token": access_token})
                logger.info("[SUCCESS] Shopify configuration loaded")
                
                # Test Shopify connection (optional)
                try:
                    shop = shopify.Shop.current()
                    logger.info(f"[SUCCESS] Connected to Shopify store: {shop.name}")
                except Exception as shopify_error:
                    logger.warning(f"[WARNING] Shopify connection test failed: {str(shopify_error)}")
                    logger.warning("Service will continue - Shopify operations may fail")
            
            return True
            
        except Exception as e:
            logger.error(f"[ERROR] Failed to initialize connections: {str(e)}")
            return False
    
    def verify_webhook_signature(self, payload: bytes, signature: str) -> bool:
        """Verify webhook signature for security"""
        if not self.webhook_secret:
            logger.warning("No webhook secret configured - skipping signature verification")
            return True
            
        try:
            expected_signature = hmac.new(
                self.webhook_secret.encode('utf-8'),
                payload,
                hashlib.sha256
            ).hexdigest()
            
            # Compare signatures securely
            return hmac.compare_digest(f"sha256={expected_signature}", signature)
            
        except Exception as e:
            logger.error(f"Error verifying webhook signature: {str(e)}")
            return False
    
    def validate_api_key(self, api_key: str) -> bool:
        """Validate API key for additional security"""
        if not self.api_key:
            logger.warning("No API key configured - skipping API key validation")
            return True
            
        return hmac.compare_digest(api_key, self.api_key)
    
    def generate_jwt_token(self, payload: Dict[str, Any]) -> str:
        """Generate JWT token for secure communication"""
        try:
            token_payload = {
                'data': payload,
                'iat': datetime.utcnow(),
                'exp': datetime.utcnow() + timedelta(hours=1)
            }
            
            return jwt.encode(token_payload, self.jwt_secret, algorithm='HS256')
            
        except Exception as e:
            logger.error(f"Error generating JWT token: {str(e)}")
            return None
    
    def verify_jwt_token(self, token: str) -> Optional[Dict[str, Any]]:
        """Verify JWT token"""
        try:
            payload = jwt.decode(token, self.jwt_secret, algorithms=['HS256'])
            return payload.get('data')
            
        except jwt.ExpiredSignatureError:
            logger.error("JWT token has expired")
            return None
        except jwt.InvalidTokenError as e:
            logger.error(f"Invalid JWT token: {str(e)}")
            return None
    
    def require_auth(self, f):
        """Decorator to require authentication"""
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # Check for API key in headers
            api_key = request.headers.get('X-API-Key')
            signature = request.headers.get('X-Webhook-Signature')
            
            # Require either valid API key OR valid webhook signature
            if not api_key and not signature:
                logger.warning(f"No authentication provided from {request.remote_addr}")
                abort(401)
            
            if api_key and not self.validate_api_key(api_key):
                logger.warning(f"Invalid API key from {request.remote_addr}")
                abort(401)
            
            # Check for webhook signature
            if signature:
                payload = request.get_data()
                if not self.verify_webhook_signature(payload, signature):
                    logger.warning(f"Invalid webhook signature from {request.remote_addr}")
                    abort(401)
            
            return f(*args, **kwargs)
        return decorated_function
    
    def setup_routes(self):
        """Setup Flask routes"""
        
        @self.app.route('/health', methods=['GET'])
        def health_check():
            """Health check endpoint"""
            return jsonify({
                'status': 'healthy',
                'service': 'subsbase-webhook',
                'timestamp': datetime.now().isoformat(),
                'version': '1.0.0'
            })
        
        @self.app.route('/webhook/subsbase/payment-confirmed', methods=['POST'])
        def handle_payment_confirmation():
            """Public endpoint to receive Subsbase payment confirmations (no auth required)"""
            return self._handle_payment_confirmation_internal()
        
        @self.app.route('/webhook/subsbase/payment-confirmed-secure', methods=['POST'])
        @self.require_auth
        def handle_payment_confirmation_secure():
            """Secure endpoint to receive Subsbase payment confirmations"""
            return self._handle_payment_confirmation_internal()
        
        # GraphQL endpoint
        @self.app.route('/graphql', methods=['POST'])
        @self.require_auth
        def graphql_endpoint():
            """GraphQL endpoint for querying Subsbase data"""
            try:
                data = request.get_json()
                if not data or 'query' not in data:
                    return jsonify({'error': 'Missing query parameter'}), 400
                
                query = data['query']
                variables = data.get('variables', {})
                
                result = self.graphql_executor.execute_query(query, variables)
                return jsonify(result)
                
            except Exception as e:
                logger.error(f"GraphQL endpoint error: {e}")
                return jsonify({'error': 'Internal server error'}), 500
        
        # GraphQL playground (for development)
        @self.app.route('/graphql/playground', methods=['GET'])
        def graphql_playground():
            """GraphQL playground for development"""
            return '''
            <!DOCTYPE html>
            <html>
            <head>
                <title>GraphQL Playground</title>
                <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/graphql-playground-react/build/static/css/index.css" />
            </head>
            <body>
                <div id="root">
                    <style>
                        body { margin: 0; font-family: Open Sans, sans-serif; overflow: hidden; }
                        #root { height: 100vh; }
                    </style>
                </div>
                <script src="https://cdn.jsdelivr.net/npm/graphql-playground-react/build/static/js/middleware.js"></script>
                <script>
                    window.addEventListener('load', function (event) {
                        GraphQLPlayground.init(document.getElementById('root'), {
                            endpoint: '/graphql',
                            headers: {
                                'Authorization': 'Bearer YOUR_JWT_TOKEN_HERE'
                            }
                        })
                    })
                </script>
            </body>
            </html>
            '''
    
    def _handle_payment_confirmation_internal(self):
        """Internal method to handle payment confirmation logic"""
        # Try to get JSON data, be flexible with content type
        payment_data = None
        
        # First try the standard way
        if request.is_json:
            payment_data = request.get_json()
        else:
            # Try to parse as JSON even if content type isn't set correctly
            try:
                raw_data = request.get_data(as_text=True)
                if raw_data:
                    import json
                    payment_data = json.loads(raw_data)
            except (json.JSONDecodeError, ValueError):
                logger.warning(f"Invalid JSON data from {request.remote_addr}")
                return jsonify({'error': 'Invalid JSON data. Please send valid JSON payload.'}), 400
        
        if not payment_data:
            logger.warning(f"No JSON data received from {request.remote_addr}")
            return jsonify({'error': 'No JSON data received. Please send a JSON payload.'}), 400
        
        # Log incoming request (without sensitive data)
        logger.info(f"Payment confirmation received from {request.remote_addr}")
        logger.info(f"Payload keys: {list(payment_data.keys()) if isinstance(payment_data, dict) else 'Not a dict'}")
        
        # Check if this is a Subsbase payload
        is_subsbase = self._is_subsbase_payload(payment_data)
        logger.info(f"Is Subsbase payload: {is_subsbase}")
        
        # Extract payment ID based on payload format
        payment_id = self._extract_payment_id(payment_data)
        logger.info(f"Extracted payment ID: {payment_id}")
        
        # Normalize payload first, then validate
        normalized_data = self._normalize_payment_data(payment_data)
        logger.info(f"Normalized data keys: {list(normalized_data.keys()) if isinstance(normalized_data, dict) else 'Not a dict'}")
        
        # Validate normalized payload structure
        validation_result = self.validate_payment_payload(normalized_data)
        if not validation_result['valid']:
            logger.warning(f"Invalid payload from {request.remote_addr}: {validation_result['errors']}")
            return jsonify({
                'error': 'Invalid payload',
                'details': validation_result['errors']
            }), 400
        
        # Check for duplicate payment
        if self.is_duplicate_payment(payment_id):
            logger.warning(f"Duplicate payment detected: {payment_id}")
            return jsonify({
                'error': 'Duplicate payment',
                'payment_id': payment_id
            }), 409

        logger.info(f"DEBUG: About to enter try block for payment processing")
        try:
            logger.info(f"DEBUG: About to call process_payment_confirmation with keys: {list(normalized_data.keys())}")
            # Process payment and create order
            result = self.process_payment_confirmation(normalized_data)
            logger.info(f"DEBUG: process_payment_confirmation returned: {result}")
            
            if result['success']:
                logger.info(f"✅ Payment processed successfully: {payment_id} -> Order: {result['shopify_order_id']}")
                
                # Generate response token for verification
                response_token = self.generate_jwt_token({
                    'payment_id': payment_id,
                    'order_id': result['shopify_order_id'],
                    'status': 'success'
                })
                
                return jsonify({
                    'status': 'success',
                    'message': 'Payment processed and order created successfully',
                    'payment_id': payment_id,
                    'order_id': result['shopify_order_id'],
                    'verification_token': response_token
                }), 201
            else:
                logger.error(f"[ERROR] Failed to process payment: {payment_id} - {result['error']}")
                return jsonify({
                    'status': 'error',
                    'message': 'Failed to process payment',
                    'error': result['error']
                }), 500
                
        except Exception as e:
            logger.error(f"Unexpected error processing payment confirmation: {str(e)}")
            return jsonify({
                'status': 'error',
                'message': 'Internal server error'
            }), 500
        
        @self.app.route('/webhook/subsbase/subscription-activated', methods=['POST'])
        @self.require_auth
        def handle_subscription_activation():
            """Secure endpoint to receive Subsbase subscription activation events"""
            try:
                # Validate content type
                if not request.is_json:
                    logger.warning(f"Invalid content type from {request.remote_addr}")
                    return jsonify({'error': 'Content-Type must be application/json'}), 400
                
                subscription_data = request.get_json()
                
                # Log incoming request (without sensitive data)
                logger.info(f"Subscription activation received from {request.remote_addr} - Subscription ID: {subscription_data.get('subscription_id', 'unknown')}")
                
                # Validate payload structure
                validation_result = self.validate_subscription_payload(subscription_data)
                if not validation_result['valid']:
                    logger.warning(f"Invalid payload from {request.remote_addr}: {validation_result['errors']}")
                    return jsonify({
                        'error': 'Invalid payload',
                        'details': validation_result['errors']
                    }), 400
                
                # Check for duplicate subscription
                if self.is_duplicate_subscription(subscription_data['subscription_id']):
                    logger.warning(f"Duplicate subscription detected: {subscription_data['subscription_id']}")
                    return jsonify({
                        'error': 'Duplicate subscription',
                        'subscription_id': subscription_data['subscription_id']
                    }), 409
                
                # Process subscription and create order
                result = self.process_subscription_activation(subscription_data)
                
                if result['success']:
                    logger.info(f"✅ Subscription processed successfully: {subscription_data['subscription_id']} -> Order: {result['shopify_order_id']}")
                    
                    # Generate response token for verification
                    response_token = self.generate_jwt_token({
                        'subscription_id': subscription_data['subscription_id'],
                        'order_id': result['shopify_order_id'],
                        'status': 'success'
                    })
                    
                    return jsonify({
                        'status': 'success',
                        'message': 'Subscription processed and order created successfully',
                        'subscription_id': subscription_data['subscription_id'],
                        'order_id': result['shopify_order_id'],
                        'verification_token': response_token
                    }), 201
                else:
                    logger.error(f"❌ Failed to process subscription: {subscription_data['subscription_id']} - {result['error']}")
                    return jsonify({
                        'status': 'error',
                        'message': 'Failed to process subscription',
                        'error': result['error']
                    }), 500
                    
            except Exception as e:
                logger.error(f"Unexpected error processing subscription activation: {str(e)}")
                return jsonify({
                    'status': 'error',
                    'message': 'Internal server error'
                }), 500
        
        @self.app.route('/webhook/verify', methods=['POST'])
        def verify_webhook_response():
            """Verify webhook response using JWT token"""
            try:
                data = request.get_json()
                token = data.get('verification_token')
                
                if not token:
                    return jsonify({'error': 'Missing verification token'}), 400
                
                payload = self.verify_jwt_token(token)
                if payload:
                    return jsonify({
                        'status': 'verified',
                        'data': payload
                    })
                else:
                    return jsonify({'error': 'Invalid or expired token'}), 401
                    
            except Exception as e:
                logger.error(f"Error verifying webhook response: {str(e)}")
                return jsonify({'error': 'Verification failed'}), 500
    
    def validate_payment_payload(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Validate payment confirmation payload - handles both legacy and Subsbase formats"""
        errors = []
        
        # Check if this is a Subsbase payload format
        if self._is_subsbase_payload(payload):
            return self._validate_subsbase_payload(payload)
        
        # Legacy validation for old format
        required_fields = [
            'payment_id', 'customer_email', 'amount', 'currency', 
            'subscription_plan', 'payment_status'
        ]
        
        for field in required_fields:
            if field not in payload:
                errors.append(f"Missing required field: {field}")
        
        # Validate field types and values
        if 'amount' in payload:
            try:
                amount = float(payload['amount'])
                if amount <= 0:
                    errors.append("Amount must be greater than 0")
            except (ValueError, TypeError):
                errors.append("Amount must be a valid number")
        
        if 'customer_email' in payload:
            email = payload['customer_email']
            if not email or '@' not in email:
                errors.append("Invalid email address")
        
        if 'payment_status' in payload:
            valid_statuses = ['confirmed', 'completed', 'paid']
            if payload['payment_status'].lower() not in valid_statuses:
                errors.append(f"Invalid payment status. Must be one of: {valid_statuses}")
        
        if 'currency' in payload:
            valid_currencies = ['USD', 'EUR', 'GBP', 'CAD', 'AUD']
            if payload['currency'].upper() not in valid_currencies:
                errors.append(f"Unsupported currency. Supported: {valid_currencies}")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors
        }
    
    def _is_subsbase_payload(self, payload: Dict[str, Any]) -> bool:
        """Check if payload is in Subsbase format"""
        is_subsbase = ('customer' in payload and 'plan' in payload and 
                      isinstance(payload.get('customer'), dict) and 
                      isinstance(payload.get('plan'), dict))
        logger.info(f"DEBUG: _is_subsbase_payload returning: {is_subsbase}")
        return is_subsbase
    
    def _extract_payment_id(self, payload: Dict[str, Any]) -> str:
        """Extract payment ID from either legacy or Subsbase format"""
        if self._is_subsbase_payload(payload):
            # For Subsbase format, generate a payment ID from customer ID and plan code
            customer_id = payload['customer'].get('id', 'unknown')
            plan_code = payload['plan'].get('planCode', 'unknown')
            return f"subsbase_{customer_id}_{plan_code}"
        else:
            # Legacy format
            return payload.get('payment_id', 'unknown')
    
    def _parse_location_coordinates(self, location_str: str) -> Dict[str, str]:
        """Parse location coordinates and convert to address information using reverse geocoding"""
        logger.info(f"DEBUG: _parse_location_coordinates called with: '{location_str}'")
        
        if not location_str or not location_str.strip():
            logger.info("DEBUG: Location string is empty, returning empty dict")
            return {}
        
        try:
            # Parse coordinates from string like "31.1977, 29.8925"
            coords = location_str.strip().split(',')
            if len(coords) != 2:
                logger.warning(f"Invalid location format: {location_str}")
                return {}
            
            latitude = float(coords[0].strip())
            longitude = float(coords[1].strip())
            
            logger.info(f"DEBUG: Parsed coordinates: {latitude}, {longitude}")
            
            # Use reverse geocoding to get structured address
            try:
                from geopy.geocoders import Nominatim
                from geopy.exc import GeocoderTimedOut, GeocoderServiceError
                
                geolocator = Nominatim(user_agent="subsbase_webhook_service")
                location = geolocator.reverse(f"{latitude}, {longitude}", timeout=10)
                
                if location and location.address:
                    logger.info(f"DEBUG: Reverse geocoding successful: {location.address}")
                    
                    # Parse the address components
                    address_components = location.raw.get('address', {})
                    logger.info(f"DEBUG: Address components: {address_components}")
                    
                    # Extract structured address information
                    house_number = address_components.get('house_number', '')
                    road = address_components.get('road', '')
                    
                    # Build address1 with street and building number
                    address1_parts = []
                    if house_number:
                        address1_parts.append(house_number)
                    if road:
                        address1_parts.append(road)
                    
                    address1 = ' '.join(address1_parts) if address1_parts else address_components.get('display_name', '').split(',')[0]
                    
                    # Get governorate/state information
                    governorate = (address_components.get('state') or 
                                 address_components.get('province') or 
                                 address_components.get('county') or 
                                 address_components.get('region', ''))
                    
                    location_info = {
                        'latitude': str(latitude),
                        'longitude': str(longitude),
                        'address1': address1,
                        'address2': address_components.get('suburb', ''),
                        'city': (address_components.get('city') or 
                                address_components.get('town') or 
                                address_components.get('village', '')),
                        'province': governorate,
                        'country': address_components.get('country', ''),
                        'zip': address_components.get('postcode', ''),
                        'building_number': house_number,
                        'street': road,
                        'governorate': governorate
                    }
                    
                    logger.info(f"DEBUG: Structured address created: {location_info}")
                    return location_info
                    
                else:
                    logger.warning(f"DEBUG: Reverse geocoding failed for coordinates {latitude}, {longitude}")
                    
            except (GeocoderTimedOut, GeocoderServiceError) as geo_error:
                logger.warning(f"DEBUG: Geocoding service error: {geo_error}")
            except ImportError as import_error:
                logger.warning(f"DEBUG: Geopy not available: {import_error}")
            except Exception as geo_exception:
                logger.warning(f"DEBUG: Unexpected geocoding error: {geo_exception}")
            
            # Fallback to basic implementation if reverse geocoding fails
            logger.info("DEBUG: Using fallback address creation")
            location_info = {
                'latitude': str(latitude),
                'longitude': str(longitude),
                'address1': f"Building at {latitude}, {longitude}",
                'address2': '',
                'city': self._get_city_from_coordinates(latitude, longitude),
                'province': self._get_governorate_from_coordinates(latitude, longitude),
                'country': self._get_country_from_coordinates(latitude, longitude),
                'zip': '',
                'building_number': '1',
                'street': f"Street near {latitude}, {longitude}",
                'governorate': self._get_governorate_from_coordinates(latitude, longitude)
            }
            
            logger.info(f"DEBUG: Fallback address created: {location_info}")
            return location_info
            
        except (ValueError, IndexError) as e:
            logger.error(f"Error parsing location coordinates '{location_str}': {e}")
            return {}
    
    def _get_city_from_coordinates(self, latitude: float, longitude: float) -> str:
        """Get city name from coordinates (basic implementation)"""
        # This is a basic implementation. In production, use a proper geocoding service
        # For now, we'll return a generic city based on rough geographic regions
        if 30.0 <= latitude <= 31.5 and 29.0 <= longitude <= 32.0:
            return "Cairo"  # Egypt region
        elif 40.0 <= latitude <= 41.0 and -74.5 <= longitude <= -73.5:
            return "New York"  # NYC region
        elif 51.0 <= latitude <= 52.0 and -1.0 <= longitude <= 1.0:
            return "London"  # London region
        else:
            return f"City_{int(latitude)}_{int(longitude)}"
    
    def _get_country_from_coordinates(self, latitude: float, longitude: float) -> str:
        """Get country from coordinates (basic implementation)"""
        # This is a basic implementation. In production, use a proper geocoding service
        if 22.0 <= latitude <= 32.0 and 25.0 <= longitude <= 35.0:
            return "Egypt"
        elif 24.0 <= latitude <= 49.5 and -125.0 <= longitude <= -66.0:
            return "United States"
        elif 49.0 <= latitude <= 61.0 and -8.0 <= longitude <= 2.0:
            return "United Kingdom"
        else:
            return "Unknown"
    
    def _get_governorate_from_coordinates(self, latitude: float, longitude: float) -> str:
        """Get governorate/state from coordinates (basic implementation)"""
        # This is a basic implementation for Egyptian governorates
        if 30.0 <= latitude <= 31.5 and 29.0 <= longitude <= 32.0:
            return "Cairo Governorate"  # Egypt - Cairo region
        elif 31.0 <= latitude <= 32.0 and 29.5 <= longitude <= 32.5:
            return "Alexandria Governorate"  # Egypt - Alexandria region
        elif 40.0 <= latitude <= 41.0 and -74.5 <= longitude <= -73.5:
            return "New York"  # USA - NYC region
        elif 51.0 <= latitude <= 52.0 and -1.0 <= longitude <= 1.0:
            return "Greater London"  # UK - London region
        else:
            return f"Region_{int(latitude)}_{int(longitude)}"

    def _normalize_payment_data(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Transform Subsbase payload to legacy format for processing"""
        logger.info("DEBUG: _normalize_payment_data method called")
        if not self._is_subsbase_payload(payload):
            # Already in legacy format
            return payload
        
        # Extract data from Subsbase format
        customer = payload['customer']
        plan = payload['plan']
        addOns = payload['addOns']
        
        # Calculate total amount from plan and add-ons
        total_amount = float(plan.get('pricing', 0))
        for addon in addOns:
            if addon.get('Status') == 'Active':
                pricing = addon.get('Pricing', {})
                if pricing.get('RequiresPayment', True):
                    if addon.get('PricingModel') == 'Fixed':
                        total_amount += float(pricing.get('Price', 0)) * addon.get('Quantity', 1)
                    elif addon.get('PricingModel') == 'PerUnit':
                        total_amount += float(pricing.get('PricePerUnit', 0)) * addon.get('Quantity', 1)
        
        # Extract location coordinates if available
        location_str = customer.get('infoFields', {}).get('location', '')
        logger.info(f"DEBUG: Extracting location from customer.infoFields.location: '{location_str}'")
        location_info = self._parse_location_coordinates(location_str)
        logger.info(f"DEBUG: Location info parsed: {location_info}")
        
        # Create billing address from location info with structured fields
        billing_address = {
            'first_name': customer.get('firstName', ''),
            'last_name': customer.get('lastName', ''),
            'address1': location_info.get('address1', ''),
            'address2': location_info.get('address2', ''),
            'city': location_info.get('city', ''),
            'province': location_info.get('province', ''),
            'country': location_info.get('country', ''),
            'zip': location_info.get('zip', ''),
            'latitude': location_info.get('latitude', ''),
            'longitude': location_info.get('longitude', ''),
            'building_number': location_info.get('building_number', ''),
            'street': location_info.get('street', ''),
            'governorate': location_info.get('governorate', '')
        }
        
        logger.info(f"DEBUG: Created billing address: {billing_address}")
        
        # Transform to legacy format
        normalized_data = {
            'payment_id': self._extract_payment_id(payload),
            'customer_email': customer.get('emailAddress', customer.get('infoFields', {}).get('email', '')),
            'customer_name': customer.get('firstName', '') + ' ' + customer.get('lastName', ''),
            'amount': total_amount,
            'currency': 'USD',  # Default currency, could be extracted from plan if available
            'subscription_plan': plan.get('name', plan.get('planCode', 'Unknown Plan')),
            'payment_status': 'confirmed',
            'billing_address': billing_address,
            'metadata': {
                'source': 'subsbase',
                'plan_code': plan.get('planCode'),
                'plan_pricing': float(plan.get('pricing', 0)),
                'billing_cycle': plan.get('billingCycle', {}),
                'addons': addOns,
                'customer_id': customer.get('id'),
                'original_location': customer.get('infoFields', {}).get('location', '')
            }
        }
        
        logger.info(f"DEBUG: Final normalized data keys: {list(normalized_data.keys())}")
        logger.info(f"DEBUG: Billing address in normalized data: {normalized_data.get('billing_address')}")
        
        return normalized_data
    
    def _validate_subsbase_payload(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Validate Subsbase-specific payload format"""
        errors = []
        
        # Validate customer object
        customer = payload.get('customer', {})
        if not isinstance(customer, dict):
            errors.append("Customer must be an object")
        else:
            if not customer.get('emailAddress') and not customer.get('infoFields', {}).get('email'):
                errors.append("Customer email is required")
            if not customer.get('id'):
                errors.append("Customer ID is required")
        
        # Validate plan object
        plan = payload.get('plan', {})
        if not isinstance(plan, dict):
            errors.append("Plan must be an object")
        else:
            if not plan.get('planCode'):
                errors.append("Plan code is required")
            if not plan.get('name'):
                errors.append("Plan name is required")
        
        # Validate addOns if present
        add_ons = payload.get('addOns', [])
        if add_ons and not isinstance(add_ons, list):
            errors.append("AddOns must be an array")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'format': 'subsbase'
        }
    
    def is_duplicate_payment(self, payment_id: str) -> bool:
        """Check if payment has already been processed"""
        try:
            if not self.supabase_client:
                return False
            
            result = self.supabase_client.table('subsbase_payments').select('id').eq('payment_id', payment_id).execute()
            return len(result.data) > 0
            
        except Exception as e:
            logger.error(f"Error checking for duplicate payment: {str(e)}")
            return False
    
    def validate_subscription_payload(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Validate subscription activation payload structure"""
        errors = []
        required_fields = ['subscription_id', 'customer_email', 'plan_name', 'plan_price', 'currency']
        
        # Check required fields
        for field in required_fields:
            if field not in payload or not payload[field]:
                errors.append(f"Missing required field: {field}")
        
        # Validate subscription_id format
        if 'subscription_id' in payload:
            sub_id = payload['subscription_id']
            if not isinstance(sub_id, str) or len(sub_id) < 5:
                errors.append("Subscription ID must be a string with at least 5 characters")
        
        # Validate plan_price
        if 'plan_price' in payload:
            try:
                price = float(payload['plan_price'])
                if price <= 0:
                    errors.append("Plan price must be greater than 0")
            except (ValueError, TypeError):
                errors.append("Plan price must be a valid number")
        
        # Validate customer_email
        if 'customer_email' in payload:
            email = payload['customer_email']
            if not email or '@' not in email:
                errors.append("Invalid email address")
        
        # Validate currency
        if 'currency' in payload:
            valid_currencies = ['USD', 'EUR', 'GBP', 'CAD', 'AUD']
            if payload['currency'].upper() not in valid_currencies:
                errors.append(f"Unsupported currency. Supported: {valid_currencies}")
        
        # Validate plan_name
        if 'plan_name' in payload:
            plan_name = payload['plan_name']
            if not isinstance(plan_name, str) or len(plan_name.strip()) < 2:
                errors.append("Plan name must be a string with at least 2 characters")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors
        }
    
    def is_duplicate_subscription(self, subscription_id: str) -> bool:
        """Check if subscription has already been processed"""
        try:
            if not self.supabase_client:
                return False
            
            # Check in both payments table (for legacy) and potential subscriptions table
            result = self.supabase_client.table('subsbase_payments').select('id').eq('payment_id', subscription_id).execute()
            return len(result.data) > 0
            
        except Exception as e:
            logger.error(f"Error checking for duplicate subscription: {str(e)}")
            return False
    
    def process_subscription_activation(self, subscription_data: Dict[str, Any]) -> Dict[str, Any]:
        """Process subscription activation and create order"""
        try:
            # Store subscription data
            subscription_record = self.store_subscription_data(subscription_data)
            if not subscription_record:
                return {'success': False, 'error': 'Failed to store subscription data'}
            
            # Create Shopify order for subscription
            shopify_order = self.create_shopify_order_from_subscription(subscription_data)
            if not shopify_order:
                return {'success': False, 'error': 'Failed to create Shopify order'}
            
            # Update subscription record with order ID
            self.update_subscription_with_order_id(subscription_record['id'], shopify_order.id)
            
            # Send confirmation email (optional)
            self.send_subscription_confirmation(subscription_data, shopify_order)
            
            return {
                'success': True,
                'subscription_record_id': subscription_record['id'],
                'shopify_order_id': shopify_order.id
            }
            
        except Exception as e:
            logger.error(f"Error processing subscription activation: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def process_payment_confirmation(self, payment_data: Dict[str, Any]) -> Dict[str, Any]:
        """Process payment confirmation and create order"""
        try:
            logger.info("DEBUG: Starting process_payment_confirmation method")
            logger.info("Starting process_payment_confirmation")
            # Transform Subsbase payload to legacy format if needed
            normalized_data = self._normalize_payment_data(payment_data)
            logger.info(f"Normalized data completed, keys: {list(normalized_data.keys())}")
            
            # Store payment data
            payment_record = self.store_payment_data(normalized_data)
            if not payment_record:
                logger.error("Failed to store payment data")
                return {'success': False, 'error': 'Failed to store payment data'}
            logger.info(f"Payment record stored with ID: {payment_record.get('id')}")
            
            # Create Shopify order
            logger.info("About to call create_shopify_order")
            shopify_order = self.create_shopify_order(normalized_data)
            if not shopify_order:
                return {'success': False, 'error': 'Failed to create Shopify order'}
            
            # Update payment record with order ID
            self.update_payment_with_order_id(payment_record['id'], shopify_order['id'])
            
            # Send confirmation email (optional)
            self.send_order_confirmation(normalized_data, shopify_order)
            
            return {
                'success': True,
                'payment_record_id': payment_record['id'],
                'shopify_order_id': shopify_order['id']
            }
            
        except Exception as e:
            logger.error(f"Error processing payment confirmation: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def store_payment_data(self, payment_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Store payment data in Supabase"""
        try:
            if not self.supabase_client:
                raise Exception("Supabase client not initialized")
            
            record_data = {
                'payment_id': payment_data['payment_id'],
                'customer_email': payment_data['customer_email'],
                'customer_name': payment_data.get('customer_name'),
                'amount': float(payment_data['amount']),
                'currency': payment_data['currency'].upper(),
                'subscription_plan': payment_data['subscription_plan'],
                'payment_status': payment_data['payment_status'],
                'billing_address': json.dumps(payment_data.get('billing_address', {})),
                'metadata': json.dumps(payment_data.get('metadata', {})),
                'payment_timestamp': payment_data.get('timestamp', datetime.now().isoformat()),
                'webhook_received_at': datetime.now().isoformat(),
                'created_at': datetime.now().isoformat()
            }
            
            result = self.supabase_client.table('subsbase_payments').insert(record_data).execute()
            
            if result.data:
                logger.info(f"✅ Payment data stored: {result.data[0]['id']}")
                return result.data[0]
            else:
                logger.error("Failed to store payment data")
                return None
                
        except Exception as e:
            logger.error(f"Error storing payment data: {str(e)}")
            return None
    
    def create_shopify_order(self, payment_data: Dict[str, Any]) -> Optional[Any]:
        """Create order in Shopify"""
        try:
            logger.info(f"Creating Shopify order with payment data keys: {list(payment_data.keys())}")
            logger.info(f"Payment data metadata: {payment_data.get('metadata', {})}")
            
            # Extract customer info
            customer_name = payment_data.get('customer_name', '')
            name_parts = customer_name.split(' ', 1) if customer_name else ['Customer', 'User']
            first_name = name_parts[0]
            last_name = name_parts[1] if len(name_parts) > 1 else 'User'
            
            # Prepare line items - start with the main subscription plan
            line_items = [{
                'title': payment_data['subscription_plan'],
                'price': str(payment_data.get('metadata', {}).get('plan_pricing', payment_data['amount'])),
                'quantity': 1,
                'taxable': True,
                'sku': f"SUBSBASE_{payment_data['subscription_plan'].upper().replace(' ', '_')}",
                'vendor': 'Subsbase',
                'product_type': 'Subscription'
            }]
            
            # Add addon items as separate line items if they exist
            metadata = payment_data.get('metadata', {})
            addons = metadata.get('addons', [])
            logger.info(f"Processing {len(addons)} addons from metadata")
            
            for i, addon in enumerate(addons):
                logger.info(f"Addon {i+1}: {addon.get('Name', 'Unknown')} - Status: {addon.get('Status')}")
                if addon.get('Status') == 'Active':
                    pricing = addon.get('Pricing', {})
                    logger.info(f"Addon pricing: {pricing}")
                    if pricing.get('RequiresPayment', True):
                        addon_price = 0
                        quantity = addon.get('Quantity', 1)
                        
                        if addon.get('PricingModel') == 'Fixed':
                            addon_price = float(pricing.get('Price', 0))
                        elif addon.get('PricingModel') == 'PerUnit':
                            addon_price = float(pricing.get('PricePerUnit', 0))
                        
                        logger.info(f"Calculated addon price: {addon_price}")
                        if addon_price > 0:
                            addon_name = addon.get('Name', addon.get('Code', 'Unknown Addon'))
                            addon_item = {
                                'title': f"{addon_name} (Add-on)",
                                'price': str(addon_price),
                                'quantity': quantity,
                                'taxable': True,
                                'sku': f"SUBSBASE_ADDON_{addon.get('Code', 'UNKNOWN').upper().replace(' ', '_')}",
                                'vendor': 'Subsbase',
                                'product_type': 'Subscription Add-on'
                            }
                            line_items.append(addon_item)
                            logger.info(f"Added addon line item: {addon_name} - ${addon_price}")
            
            logger.info(f"Total line items to create: {len(line_items)}")
            
            # Prepare order data
            order_data = {
                'email': payment_data['customer_email'],
                'financial_status': 'paid',
                'fulfillment_status': None,
                'send_receipt': True,
                'send_fulfillment_receipt': True,
                'note': f"Subscription order from Subsbase\nPlan: {payment_data['subscription_plan']}\nPayment ID: {payment_data['payment_id']}",
                'tags': 'subsbase,subscription,automated,webhook',
                'line_items': line_items,
                'customer': {
                    'email': payment_data['customer_email'],
                    'first_name': first_name,
                    'last_name': last_name,
                    'tags': 'subsbase-customer'
                },
                'transactions': [{
                    'kind': 'sale',
                    'status': 'success',
                    'amount': str(payment_data['amount']),
                    'currency': payment_data['currency'].upper(),
                    'gateway': 'subsbase',
                    'source_name': 'subsbase_webhook'
                }]
            }
            
            # Add addresses if provided
            logger.info(f"DEBUG: Checking for billing address in payment_data keys: {list(payment_data.keys())}")
            if payment_data.get('billing_address'):
                billing_addr = payment_data['billing_address']
                logger.info(f"DEBUG: Found billing address in payment data: {billing_addr}")
                
                # Check if billing address has any meaningful data
                has_address_data = any([
                    billing_addr.get('address1'),
                    billing_addr.get('city'),
                    billing_addr.get('country')
                ])
                logger.info(f"DEBUG: Billing address has meaningful data: {has_address_data}")
                
                shopify_billing_address = {
                    'first_name': billing_addr.get('first_name', first_name),
                    'last_name': billing_addr.get('last_name', last_name),
                    'address1': billing_addr.get('address1', ''),
                    'address2': billing_addr.get('address2', ''),
                    'city': billing_addr.get('city', ''),
                    'province': billing_addr.get('province', ''),
                    'country': billing_addr.get('country', ''),
                    'zip': billing_addr.get('zip', ''),
                    'phone': billing_addr.get('phone', '')
                }
                
                logger.info(f"DEBUG: Created Shopify billing address: {shopify_billing_address}")
                order_data['billing_address'] = shopify_billing_address
                
                # Use billing address as shipping address if no separate shipping address
                if not payment_data.get('shipping_address'):
                    logger.info("DEBUG: No shipping address found, using billing address as shipping address")
                    order_data['shipping_address'] = order_data['billing_address'].copy()
            else:
                logger.warning("DEBUG: No billing address found in payment data")
            
            if payment_data.get('shipping_address'):
                shipping_addr = payment_data['shipping_address']
                order_data['shipping_address'] = {
                    'first_name': shipping_addr.get('first_name', first_name),
                    'last_name': shipping_addr.get('last_name', last_name),
                    'address1': shipping_addr.get('address1', ''),
                    'address2': shipping_addr.get('address2', ''),
                    'city': shipping_addr.get('city', ''),
                    'province': shipping_addr.get('province', ''),
                    'country': shipping_addr.get('country', ''),
                    'zip': shipping_addr.get('zip', ''),
                    'phone': shipping_addr.get('phone', '')
                }
            
            # Create order using direct API call
            import requests
            
            shop_url = os.getenv('SHOPIFY_SHOP_DOMAIN')
            access_token = os.getenv('SHOPIFY_ACCESS_TOKEN')
            
            headers = {
                'X-Shopify-Access-Token': access_token,
                'Content-Type': 'application/json'
            }
            
            api_url = f"https://{shop_url}/admin/api/2023-10/orders.json"
            payload = {'order': order_data}
            
            response = requests.post(api_url, json=payload, headers=headers)
            
            if response.status_code == 201:
                order_data = response.json()['order']
                logger.info(f"✅ Shopify order created: {order_data['id']} for payment {payment_data['payment_id']}")
                return order_data
            else:
                logger.error(f"Failed to create Shopify order: {response.status_code} - {response.text}")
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
                'order_created_at': datetime.now().isoformat(),
                'updated_at': datetime.now().isoformat()
            }).eq('id', payment_record_id).execute()
            
            if result.data:
                logger.info(f"✅ Payment record updated with order ID: {shopify_order_id}")
            
        except Exception as e:
            logger.error(f"Error updating payment record: {str(e)}")
    
    def store_subscription_data(self, subscription_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Store subscription data in Supabase"""
        try:
            if not self.supabase_client:
                raise Exception("Supabase client not initialized")
            
            record_data = {
                'payment_id': subscription_data['subscription_id'],
                'customer_email': subscription_data['customer_email'],
                'customer_name': subscription_data.get('customer_name'),
                'amount': float(subscription_data['plan_price']),
                'currency': subscription_data['currency'].upper(),
                'subscription_plan': subscription_data['plan_name'],
                'payment_status': 'activated',
                'billing_address': json.dumps(subscription_data.get('billing_address', {})),
                'metadata': json.dumps(subscription_data.get('metadata', {})),
                'payment_timestamp': subscription_data.get('activation_date', datetime.now().isoformat()),
                'webhook_received_at': datetime.now().isoformat(),
                'created_at': datetime.now().isoformat()
            }
            
            logger.info(f"Attempting to store subscription data: {record_data}")
            result = self.supabase_client.table('subsbase_payments').insert(record_data).execute()
            
            if result.data:
                logger.info(f"[SUCCESS] Subscription data stored: {result.data[0]['id']}")
                return result.data[0]
            else:
                logger.error(f"Failed to store subscription data - No data returned. Result: {result}")
                return None
                
        except Exception as e:
            logger.error(f"Error storing subscription data: {str(e)}")
            return None
    
    def create_shopify_order_from_subscription(self, subscription_data: Dict[str, Any]) -> Optional[Any]:
        """Create order in Shopify from subscription activation"""
        try:
            logger.info(f"Creating Shopify order for subscription: {subscription_data['subscription_id']}")
            
            # Re-establish Shopify session to ensure credentials are fresh
            shop_url = os.getenv('SHOPIFY_SHOP_DOMAIN')
            access_token = os.getenv('SHOPIFY_ACCESS_TOKEN')
            api_version = '2023-10'
            
            if not shop_url or not access_token:
                logger.error("Missing Shopify credentials")
                return None
                
            # Configure Shopify session
            shopify.ShopifyResource.set_site(f"https://{shop_url}/admin/api/{api_version}")
            shopify.ShopifyResource.set_headers({"X-Shopify-Access-Token": access_token})
            
            # Extract customer info
            customer_name = subscription_data.get('customer_name', '')
            name_parts = customer_name.split(' ', 1) if customer_name else ['Customer', 'User']
            first_name = name_parts[0]
            last_name = name_parts[1] if len(name_parts) > 1 else 'User'
            
            # Prepare simplified order data (remove problematic fields)
            plan_name = subscription_data.get('plan_name', 'Unknown Plan')
            plan_price = subscription_data.get('plan_price', 0)
            
            order_data = {
                'email': subscription_data.get('customer_email', 'unknown@example.com'),
                'financial_status': 'paid',
                'note': f"Subscription activated from Subsbase\nPlan: {plan_name}\nSubscription ID: {subscription_data.get('subscription_id', 'unknown')}",
                'tags': 'subsbase,subscription,activated,webhook',
                'line_items': [{
                    'title': plan_name,
                    'price': str(plan_price),
                    'quantity': 1
                }]
            }
            
            # Add addresses if provided
            if subscription_data.get('billing_address'):
                billing_addr = subscription_data['billing_address']
                order_data['billing_address'] = {
                    'first_name': first_name,
                    'last_name': last_name,
                    'address1': billing_addr.get('address1', ''),
                    'address2': billing_addr.get('address2', ''),
                    'city': billing_addr.get('city', ''),
                    'province': billing_addr.get('state', ''),
                    'country': billing_addr.get('country', ''),
                    'zip': billing_addr.get('zip', ''),
                    'phone': billing_addr.get('phone', '')
                }
                order_data['shipping_address'] = order_data['billing_address'].copy()
            
            # Create the order
            order = shopify.Order(order_data)
            
            if order.save():
                logger.info(f"✅ Shopify order created: {order.id} for subscription {subscription_data['subscription_id']}")
                return order
            else:
                logger.error(f"Failed to create Shopify order: {order.errors.full_messages()}")
                return None
                
        except Exception as e:
            logger.error(f"Error creating Shopify order from subscription: {str(e)}")
            return None
    
    def update_subscription_with_order_id(self, subscription_record_id: str, shopify_order_id: int):
        """Update subscription record with Shopify order ID"""
        try:
            if not self.supabase_client:
                return
            
            self.supabase_client.table('subsbase_payments').update({
                'shopify_order_id': shopify_order_id,
                'updated_at': datetime.now().isoformat()
            }).eq('id', subscription_record_id).execute()
            
            logger.info(f"✅ Subscription record {subscription_record_id} updated with order ID {shopify_order_id}")
            
        except Exception as e:
            logger.error(f"Error updating subscription with order ID: {str(e)}")
    
    def send_subscription_confirmation(self, subscription_data: Dict[str, Any], shopify_order: Any):
        """Send subscription confirmation email (placeholder)"""
        try:
            # This is a placeholder for email confirmation logic
            # You can integrate with your email service here
            logger.info(f"Subscription confirmation sent for order {shopify_order.id}")
        except Exception as e:
            logger.error(f"Error sending subscription confirmation: {str(e)}")
    
    def send_order_confirmation(self, payment_data: Dict[str, Any], shopify_order: Any):
        """Send order confirmation (placeholder for email service integration)"""
        try:
            # This is a placeholder for email service integration
            # You can integrate with services like SendGrid, Mailgun, etc.
            order_id = shopify_order['id'] if isinstance(shopify_order, dict) else shopify_order.id
            logger.info(f"Order confirmation would be sent to {payment_data['customer_email']} for order {order_id}")
            
        except Exception as e:
            logger.error(f"Error sending order confirmation: {str(e)}")
    
    def run(self, host='0.0.0.0', port=5001, debug=False):
        """Run the webhook service"""
        logger.info(f"Starting Subsbase webhook service on {host}:{port}")
        
        if not self.initialize_connections():
            logger.error("Failed to initialize connections. Exiting.")
            return
        
        logger.info("[READY] Subsbase webhook service ready!")
        logger.info(f"[ENDPOINT] Health check: http://{host}:{port}/health")
        logger.info(f"[ENDPOINT] Payment webhook: POST http://{host}:{port}/webhook/subsbase/payment-confirmed")
        logger.info(f"[ENDPOINT] Verify response: POST http://{host}:{port}/webhook/verify")
        
        self.app.run(host=host, port=port, debug=debug)

if __name__ == '__main__':
    service = SubsbaseWebhookService()
    service.run()