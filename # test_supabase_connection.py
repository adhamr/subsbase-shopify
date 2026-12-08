# test_supabase_connection.py
# Reads SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY from your .env file.
import os
from supabase import create_client, Client
from dotenv import load_dotenv

load_dotenv()

url = os.getenv('SUPABASE_URL')  # e.g. https://<project-ref>.supabase.co
key = os.getenv('SUPABASE_SERVICE_ROLE_KEY')

if not url or not key:
    raise SystemExit("Set SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY in your .env file.")

supabase: Client = create_client(url, key)

try:
    result = supabase.table('subscription_plans').select('*').execute()
    print(f"✅ Connected to Supabase! Found {len(result.data)} subscription plans.")
except Exception as e:
    print(f"❌ Connection failed: {e}")
