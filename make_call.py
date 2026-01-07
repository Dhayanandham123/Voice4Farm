"""
Script to initiate outbound call for testing
Run this AFTER starting your Flask app and ngrok
"""
from twilio.rest import Client
from dotenv import load_dotenv
import os

load_dotenv()

# Get credentials from .env
ACCOUNT_SID = os.getenv('TWILIO_ACCOUNT_SID')
AUTH_TOKEN = os.getenv('TWILIO_AUTH_TOKEN')
TWILIO_NUMBER = os.getenv('TWILIO_NUMBER')

# Your verified phone number (the one receiving the call)
YOUR_PHONE = "+916380842526"  # CHANGE THIS to your verified number

# Your ngrok URL (get this from terminal where ngrok is running)
NGROK_URL = "https://42b0804fb328.ngrok-free.app"  # CHANGE THIS

def make_test_call():
    """Initiate a test call to your verified number"""
    
    if NGROK_URL == "https://YOUR-NGROK-URL.ngrok-free.app":
        print("\n❌ ERROR: Please update NGROK_URL in make_call.py")
        print("   Run 'ngrok http 5000' in another terminal")
        print("   Copy the HTTPS URL and paste it here\n")
        return
    
    if not all([ACCOUNT_SID, AUTH_TOKEN, TWILIO_NUMBER]):
        print("\n❌ ERROR: Missing Twilio credentials in .env file")
        print("   Make sure TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, and TWILIO_NUMBER are set\n")
        return
    
    print("\n" + "="*60)
    print("📞 INITIATING TEST CALL")
    print("="*60)
    print(f"From: {TWILIO_NUMBER}")
    print(f"To: {YOUR_PHONE}")
    print(f"Webhook: {NGROK_URL}/voice")
    print("="*60 + "\n")
    
    try:
        client = Client(ACCOUNT_SID, AUTH_TOKEN)
        
        call = client.calls.create(
            to=YOUR_PHONE,
            from_=TWILIO_NUMBER,
            url=f'{NGROK_URL}/voice'
        )
        
        print(f"✅ Call initiated successfully!")
        print(f"   Call SID: {call.sid}")
        print(f"\n📱 Your phone should ring in a few seconds...")
        print(f"   Follow the voice prompts to test the system\n")
        
    except Exception as e:
        print(f"\n❌ ERROR: Failed to initiate call")
        print(f"   Error: {e}\n")
        print("   Troubleshooting:")
        print("   1. Check your Twilio credentials in .env")
        print("   2. Verify your phone number is verified in Twilio")
        print("   3. Make sure ngrok URL is correct")
        print("   4. Ensure Flask app is running\n")


if __name__ == "__main__":
    make_test_call()