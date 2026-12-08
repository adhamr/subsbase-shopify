#!/usr/bin/env python3
"""
Script to get the current ngrok public URL for the webhook service
"""

import requests
import json
import time

def get_ngrok_url():
    """Get the public ngrok URL"""
    try:
        # ngrok exposes a local API on port 4040
        response = requests.get('http://localhost:4040/api/tunnels')
        
        if response.status_code == 200:
            tunnels = response.json()['tunnels']
            
            for tunnel in tunnels:
                if tunnel['config']['addr'] == 'http://localhost:5001':
                    public_url = tunnel['public_url']
                    print(f"\n🌐 Ngrok Public URL: {public_url}")
                    print(f"\n📋 Webhook URL for Subsbase: {public_url}/webhook/subsbase/payment-confirmed")
                    print(f"\n🔍 Health Check URL: {public_url}/health")
                    print("\n" + "="*60)
                    return public_url
            
            print("❌ No tunnel found for port 5001")
            return None
        else:
            print(f"❌ Failed to connect to ngrok API: {response.status_code}")
            return None
            
    except requests.exceptions.ConnectionError:
        print("❌ Could not connect to ngrok API. Make sure ngrok is running.")
        return None
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        return None

if __name__ == "__main__":
    print("🔍 Checking for ngrok tunnel...")
    
    # Try a few times in case ngrok is still starting up
    for attempt in range(5):
        url = get_ngrok_url()
        if url:
            break
        
        if attempt < 4:
            print(f"⏳ Attempt {attempt + 1}/5 - Waiting for ngrok to start...")
            time.sleep(2)
    
    if not url:
        print("\n💡 To start ngrok manually:")
        print("   ngrok http 5001")
        print("\n💡 Or use the batch file:")
        print("   start_webhook_with_ngrok.bat")