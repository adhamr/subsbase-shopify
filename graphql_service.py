#!/usr/bin/env python3
"""
Subsbase GraphQL Service

Provides GraphQL functionality for the Subsbase webhook service.
Includes schema loading, query execution, and integration with Supabase.
"""

import os
import json
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime
import graphene
from graphene import ObjectType, String, Int, Float, Boolean, DateTime, List as GrapheneList, Field
from supabase import Client
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

logger = logging.getLogger(__name__)

class SubsbaseGraphQLService:
    """GraphQL service for Subsbase operations"""
    
    def __init__(self, supabase_client: Client):
        self.supabase_client = supabase_client
        self.schema_path = os.path.join(os.path.dirname(__file__), 'subsbase_schema.graphql')
        self.schema_content = self._load_schema()
        
    def _load_schema(self) -> str:
        """Load the GraphQL schema from file"""
        try:
            with open(self.schema_path, 'r', encoding='utf-8') as f:
                return f.read()
        except FileNotFoundError:
            logger.error(f"GraphQL schema file not found at {self.schema_path}")
            return ""
        except Exception as e:
            logger.error(f"Error loading GraphQL schema: {e}")
            return ""

# GraphQL Types based on Subsbase schema
class CustomerType(ObjectType):
    """Customer GraphQL type"""
    id = String()
    email = String()
    first_name = String()
    last_name = String()
    company = String()
    phone = String()
    created_date = DateTime()
    updated_date = DateTime()
    status = String()

class PlanType(ObjectType):
    """Plan GraphQL type"""
    id = String()
    name = String()
    code = String()
    description = String()
    billing_model = String()
    pricing_model = String()
    base_currency_code = String()
    status = String()
    created_date = DateTime()
    updated_date = DateTime()

class SubscriptionType(ObjectType):
    """Subscription GraphQL type"""
    id = String()
    customer_id = String()
    plan_id = String()
    status = String()
    start_date = DateTime()
    end_date = DateTime()
    next_billing_date = DateTime()
    created_date = DateTime()
    updated_date = DateTime()

class InvoiceType(ObjectType):
    """Invoice GraphQL type"""
    id = String()
    customer_id = String()
    subscription_id = String()
    invoice_number = String()
    status = String()
    total_amount = Float()
    currency_code = String()
    due_date = DateTime()
    created_date = DateTime()
    updated_date = DateTime()

class PaymentType(ObjectType):
    """Payment GraphQL type"""
    id = String()
    invoice_id = String()
    customer_id = String()
    amount = Float()
    currency_code = String()
    payment_method = String()
    status = String()
    transaction_id = String()
    created_date = DateTime()
    updated_date = DateTime()

class Query(ObjectType):
    """GraphQL Query root"""
    
    # Customer queries
    customer = Field(CustomerType, id=String(required=True))
    customers = GrapheneList(CustomerType, limit=Int(default_value=10), offset=Int(default_value=0))
    
    # Plan queries
    plan = Field(PlanType, id=String(required=True))
    plans = GrapheneList(PlanType, limit=Int(default_value=10), offset=Int(default_value=0))
    
    # Subscription queries
    subscription = Field(SubscriptionType, id=String(required=True))
    subscriptions = GrapheneList(SubscriptionType, customer_id=String(), limit=Int(default_value=10), offset=Int(default_value=0))
    
    # Invoice queries
    invoice = Field(InvoiceType, id=String(required=True))
    invoices = GrapheneList(InvoiceType, customer_id=String(), limit=Int(default_value=10), offset=Int(default_value=0))
    
    # Payment queries
    payment = Field(PaymentType, id=String(required=True))
    payments = GrapheneList(PaymentType, customer_id=String(), invoice_id=String(), limit=Int(default_value=10), offset=Int(default_value=0))

    def resolve_customer(self, info, id):
        """Resolve single customer by ID"""
        try:
            result = info.context['supabase_client'].table('customers').select('*').eq('id', id).execute()
            if result.data:
                return CustomerType(**result.data[0])
            return None
        except Exception as e:
            logger.error(f"Error fetching customer {id}: {e}")
            return None

    def resolve_customers(self, info, limit, offset):
        """Resolve list of customers"""
        try:
            result = info.context['supabase_client'].table('customers').select('*').range(offset, offset + limit - 1).execute()
            return [CustomerType(**customer) for customer in result.data]
        except Exception as e:
            logger.error(f"Error fetching customers: {e}")
            return []

    def resolve_plan(self, info, id):
        """Resolve single plan by ID"""
        try:
            result = info.context['supabase_client'].table('plans').select('*').eq('id', id).execute()
            if result.data:
                return PlanType(**result.data[0])
            return None
        except Exception as e:
            logger.error(f"Error fetching plan {id}: {e}")
            return None

    def resolve_plans(self, info, limit, offset):
        """Resolve list of plans"""
        try:
            result = info.context['supabase_client'].table('plans').select('*').range(offset, offset + limit - 1).execute()
            return [PlanType(**plan) for plan in result.data]
        except Exception as e:
            logger.error(f"Error fetching plans: {e}")
            return []

    def resolve_subscription(self, info, id):
        """Resolve single subscription by ID"""
        try:
            result = info.context['supabase_client'].table('subscriptions').select('*').eq('id', id).execute()
            if result.data:
                return SubscriptionType(**result.data[0])
            return None
        except Exception as e:
            logger.error(f"Error fetching subscription {id}: {e}")
            return None

    def resolve_subscriptions(self, info, customer_id, limit, offset):
        """Resolve list of subscriptions"""
        try:
            query = info.context['supabase_client'].table('subscriptions').select('*')
            if customer_id:
                query = query.eq('customer_id', customer_id)
            result = query.range(offset, offset + limit - 1).execute()
            return [SubscriptionType(**subscription) for subscription in result.data]
        except Exception as e:
            logger.error(f"Error fetching subscriptions: {e}")
            return []

    def resolve_invoice(self, info, id):
        """Resolve single invoice by ID"""
        try:
            result = info.context['supabase_client'].table('invoices').select('*').eq('id', id).execute()
            if result.data:
                return InvoiceType(**result.data[0])
            return None
        except Exception as e:
            logger.error(f"Error fetching invoice {id}: {e}")
            return None

    def resolve_invoices(self, info, customer_id, limit, offset):
        """Resolve list of invoices"""
        try:
            query = info.context['supabase_client'].table('invoices').select('*')
            if customer_id:
                query = query.eq('customer_id', customer_id)
            result = query.range(offset, offset + limit - 1).execute()
            return [InvoiceType(**invoice) for invoice in result.data]
        except Exception as e:
            logger.error(f"Error fetching invoices: {e}")
            return []

    def resolve_payment(self, info, id):
        """Resolve single payment by ID"""
        try:
            result = info.context['supabase_client'].table('subsbase_payments').select('*').eq('id', id).execute()
            if result.data:
                return PaymentType(**result.data[0])
            return None
        except Exception as e:
            logger.error(f"Error fetching payment {id}: {e}")
            return None

    def resolve_payments(self, info, customer_id, invoice_id, limit, offset):
        """Resolve list of payments"""
        try:
            query = info.context['supabase_client'].table('subsbase_payments').select('*')
            if customer_id:
                query = query.eq('customer_id', customer_id)
            if invoice_id:
                query = query.eq('invoice_id', invoice_id)
            result = query.range(offset, offset + limit - 1).execute()
            return [PaymentType(**payment) for payment in result.data]
        except Exception as e:
            logger.error(f"Error fetching payments: {e}")
            return []

# Create the GraphQL schema (mutations can be added later when needed)
schema = graphene.Schema(query=Query)

class GraphQLExecutor:
    """Execute GraphQL queries with proper context"""
    
    def __init__(self, supabase_client: Client):
        self.supabase_client = supabase_client
        
    def execute_query(self, query: str, variables: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Execute a GraphQL query"""
        try:
            context = {
                'supabase_client': self.supabase_client
            }
            
            result = schema.execute(
                query,
                variables=variables or {},
                context=context
            )
            
            if result.errors:
                logger.error(f"GraphQL execution errors: {result.errors}")
                return {
                    'errors': [str(error) for error in result.errors],
                    'data': None
                }
            
            return {
                'data': result.data,
                'errors': None
            }
            
        except Exception as e:
            logger.error(f"Error executing GraphQL query: {e}")
            return {
                'errors': [str(e)],
                'data': None
            }

def create_graphql_executor(supabase_client: Client) -> GraphQLExecutor:
    """Factory function to create GraphQL executor"""
    return GraphQLExecutor(supabase_client)