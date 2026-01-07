"""
Agri-Voice Connect - SIMPLIFIED & WORKING VERSION
Fixed for 24-hour hackathon MVP
Contains fixes for initial call connection errors and data handling robustness.
**This version fixes the SMS 'To' and 'From' error during testing.**
"""

from flask import Flask, request
from twilio.twiml.voice_response import VoiceResponse, Gather
from twilio.rest import Client
from dotenv import load_dotenv
import os
import json
from datetime import datetime
from voice_handler import VoiceHandler
from urllib.parse import urlencode, quote

# Load environment variables
load_dotenv()

# Initialize Flask
app = Flask(__name__)
app.secret_key = os.getenv('FLASK_SECRET_KEY', 'your-secret-key-12345')

# Twilio credentials
TWILIO_ACCOUNT_SID = os.getenv('TWILIO_ACCOUNT_SID')
TWILIO_AUTH_TOKEN = os.getenv('TWILIO_AUTH_TOKEN')
TWILIO_NUMBER = os.getenv('TWILIO_NUMBER')

# Initialize Twilio client
try:
    twilio_client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
    print("✅ Twilio Client initialized successfully")
except Exception as e:
    print(f"❌ ERROR: Could not initialize Twilio Client: {e}")
    twilio_client = None

# Initialize voice handler
voice_handler = VoiceHandler()

# Load market data
try:
    with open('agri_data.json', 'r', encoding='utf-8') as f:
        MARKET_DATA = json.load(f)
    print("✅ Market data loaded successfully")
except Exception as e:
    print(f"❌ ERROR: Could not load agri_data.json: {e}")
    MARKET_DATA = {'prices': {}, 'buyers': {}}


def format_phone_e164(phone):
    if not phone:
        return None
    digits = ''.join(filter(str.isdigit, phone))
    if phone.startswith('+'):
        return '+' + digits
    if len(digits) == 10:
        return f'+91{digits}'
    if len(digits) > 10:
        return f'+{digits}'
    return None


def calculate_best_deal(crop, quantity_quintals):
    crop_normalized = crop.lower().strip()
    
    variations = {
        'tomato': ['tomato', 'tamatar'], 'onion': ['onion', 'pyaaz', 'pyaz'],
        'potato': ['potato', 'aloo'], 'wheat': ['wheat', 'gehun', 'gehu']
    }
    for standard_name, aliases in variations.items():
        if crop_normalized in aliases:
            crop_normalized = standard_name
            break

    crop_data = MARKET_DATA['prices'].get(crop_normalized)
    
    if not crop_data:
        print(f"❌ No data found for crop: {crop_normalized}")
        return None, 0, 0, 0, 0, None, []
    
    best_profit = -float('inf')
    best_mandi, best_details, all_deals = None, {}, []
    
    for mandi_name, mandi_details in crop_data.items():
        price_per_quintal = mandi_details.get('price', 0)
        transport_cost_per_unit = mandi_details.get('transport_cost_per_unit', 0)
        commission_rate = mandi_details.get('commission_rate', 0.0)
        try:
            quantity = float(quantity_quintals)
        except (ValueError, TypeError):
            quantity = 0.0

        transport_cost = transport_cost_per_unit * quantity
        commission = price_per_quintal * quantity * commission_rate
        net_profit = (price_per_quintal * quantity) - transport_cost - commission
        
        deal_info = {'mandi': mandi_name, 'price_per_quintal': price_per_quintal, 'net_profit': net_profit, 'transport_cost': transport_cost, 'commission': commission}
        all_deals.append(deal_info)
        
        if net_profit > best_profit:
            best_profit, best_mandi, best_details = net_profit, mandi_name, deal_info
    
    if not best_mandi:
        return None, 0, 0, 0, 0, None, []

    buyer_key = f"{best_mandi}_{crop_normalized}"
    buyer_info = MARKET_DATA['buyers'].get(buyer_key, {})
    buyer_phone = buyer_info.get('phone')
    
    print(f"✅ Best deal: {best_mandi} with profit ₹{best_profit:.2f}")
    return (best_mandi, best_details.get('net_profit', 0), best_details.get('price_per_quintal', 0), best_details.get('transport_cost', 0), best_details.get('commission', 0), buyer_phone, all_deals)


def save_call_log(data):
    try:
        log_file = 'call_logs.json'
        logs = json.load(open(log_file, 'r', encoding='utf-8')) if os.path.exists(log_file) else []
        data['timestamp'] = datetime.now().isoformat()
        logs.append(data)
        with open(log_file, 'w', encoding='utf-8') as f:
            json.dump(logs, f, indent=2, ensure_ascii=False)
        print(f"✅ Call log saved: {data.get('crop', 'N/A')}")
    except Exception as e:
        print(f"❌ Error saving call log: {e}")


# ============== FLASK ROUTES ==============

@app.route('/health', methods=['GET'])
def health():
    return {'status': 'healthy', 'timestamp': datetime.now().isoformat(), 'twilio_connected': twilio_client is not None}


@app.route('/voice', methods=['GET', 'POST'])
def voice_entry():
    response = VoiceResponse()
    
    # --- FIX: Determine the actual user's phone number ---
    # For outbound calls (testing), 'To' is the user. For inbound, 'From' is the user.
    if request.form.get('Direction') == 'outbound-api':
        user_phone = request.form.get('To')
    else:
        user_phone = request.form.get('From')

    # URL-encode the phone number to safely pass it as a parameter
    encoded_user_phone = quote(user_phone) if user_phone else ''

    gather = Gather(num_digits=1, action=f'/select-language?user_phone={encoded_user_phone}', timeout=5)
    gather.say("Welcome to Agri Voice Connect. Press 1 for Hindi. Press 2 for Kannada. Press 3 for English.", language='en-IN', voice='Polly.Aditi')
    response.append(gather)
    response.say("We did not receive a selection. Goodbye.", language='en-IN', voice='Polly.Aditi')
    response.hangup()
    return str(response)


@app.route('/select-language', methods=['POST'])
def select_language():
    response = VoiceResponse()
    digit_pressed = request.form.get('Digits', '3')
    user_phone = request.args.get('user_phone', '') # <-- Receive the user's phone
    
    language_map = {
        '1': {'code': 'hi-IN', 'voice': 'Polly.Aditi', 'prompt': 'Namaste. Kripya apni fasal ka naam aur matra quintal mein boliye.'},
        '2': {'code': 'kn-IN', 'voice': 'Polly.Aditi', 'prompt': 'Namaskara. Dayavittu nimma bele hesaru mattu parimaananu quintal alli heliri.'},
        '3': {'code': 'en-IN', 'voice': 'Polly.Aditi', 'prompt': 'Welcome. Please state your crop name and quantity in quintals.'}
    }
    lang_config = language_map.get(digit_pressed, language_map['3'])
    
    hint_words = [item for sublist in voice_handler.crop_keywords.values() for item in sublist]
    hint_words.extend(voice_handler.number_words.keys())
    hints = ", ".join(sorted(list(set(hint_words))))

    action_url = f'/handle-crop-input?lang={lang_config["code"]}&user_phone={quote(user_phone)}' #<-- Pass it along

    gather = Gather(input='speech', timeout=5, speech_timeout='auto', action=action_url, language=lang_config['code'], hints=hints)
    gather.say(lang_config['prompt'], language=lang_config['code'], voice=lang_config['voice'])
    response.append(gather)
    response.say("Sorry, I didn't hear you. Goodbye.", language=lang_config['code'], voice=lang_config['voice'])
    return str(response)


@app.route('/handle-crop-input', methods=['POST'])
def handle_crop_input():
    response, spoken_text = VoiceResponse(), request.form.get('SpeechResult', '')
    language, user_phone = request.args.get('lang', 'en-IN'), request.args.get('user_phone', '') # <-- Receive it again
    
    print(f"📞 Received speech: '{spoken_text}' in {language}")
    if not spoken_text:
        response.say("I didn't hear that. Please call again.", language=language, voice='Polly.Aditi')
        return str(response)
    
    parsed = voice_handler.parse_crop_input(spoken_text, language)
    crop, quantity = parsed.get('crop'), parsed.get('quantity')
    print(f"🌾 Parsed: crop={crop}, quantity={quantity}")
    
    if not crop or not quantity or quantity <= 0:
        response.say("I could not understand the crop and quantity. Please call again and speak clearly.", language=language, voice='Polly.Aditi')
        return str(response)
    
    best_mandi, net_profit, price, transport, commission, buyer_phone, _ = calculate_best_deal(crop, quantity)
    if not best_mandi:
        response.say(f"Sorry, we don't have buyer data for {crop} right now.", language=language, voice='Polly.Aditi')
        return str(response)

    profit_text, price_text = f"{int(net_profit):,}", f"{int(price):,}"
    
    lang_text = {
        'hi-IN': (f"Humne aapke {crop} ke liye sabse achha deal dhoondha hai...", f"Kya aap buyer se judna chahte hain? Ek dabaaye..."),
        'kn-IN': (f"Nimage {crop} ge uttama vyavahaara kandukonditiddevi...", f"Neevu buyer jothe jodisalu icchisuttira? Ondu ottiri..."),
        'en-IN': (f"We found the best deal for your {crop}. At {best_mandi}, you will get {price_text} rupees per quintal. Your total net profit is {profit_text} rupees.", "Press 1 to connect to the buyer. Press 2 for an SMS summary.")
    }
    deal_text, choice_text = lang_text.get(language, lang_text['en-IN'])
    
    params = {"crop": crop, "quantity": quantity, "mandi": best_mandi, "profit": net_profit, "price": price, "transport": transport, "commission": commission, "buyer_phone": buyer_phone or '', "lang": language, "user_phone": user_phone} # <-- Pass it
    action_url = f'/connect-buyer?{urlencode(params)}'

    gather = Gather(num_digits=1, action=action_url, timeout=10)
    gather.say(deal_text, language=language, voice='Polly.Aditi')
    gather.pause(length=1)
    gather.say(choice_text, language=language, voice='Polly.Aditi')
    response.append(gather)
    response.say("Goodbye.", language=language, voice='Polly.Aditi')
    return str(response)


@app.route('/connect-buyer', methods=['POST'])
def connect_buyer():
    response = VoiceResponse()
    args = request.args
    digits, lang = request.form.get('Digits', ''), args.get('lang', 'en-IN')
    
    # --- FIX: Use the 'user_phone' passed in the URL for the SMS recipient ---
    user_phone = args.get('user_phone')
    call_from_number = request.form.get('From', 'Unknown') # This is just for logging now
    
    print(f"👤 Caller ID: {call_from_number}, User Phone: {user_phone}, Choice: {digits}")
    
    save_call_log({'farmer_number': user_phone, 'crop': args.get('crop'), 'quantity': args.get('quantity'), 'best_mandi': args.get('mandi'), 'net_profit': args.get('profit'), 'price_per_quintal': args.get('price'), 'choice': 'connect' if digits == '1' else 'sms'})
    
    if digits == '1':
        buyer_phone = args.get('buyer_phone')
        if buyer_phone and twilio_client:
            response.say("Connecting you to the buyer.", language=lang, voice='Polly.Aditi')
            response.dial(format_phone_e164(buyer_phone))
        else:
            response.say("Buyer connection is unavailable.", language=lang, voice='Polly.Aditi')
    elif digits == '2':
        if twilio_client and TWILIO_NUMBER:
            sms_recipient = format_phone_e164(user_phone) # <-- Use the correct number
            if not sms_recipient:
                response.say("Cannot send SMS, your number is invalid.", language=lang, voice='Polly.Aditi')
                return str(response)
            
            insight = voice_handler.generate_market_insight(args.get('crop'), args.get('quantity'), args.get('mandi'), float(args.get('profit', 0)))
            sms_body = (f"🌾 Agri-Voice Connect\n💡 {insight}\n\n📊 BEST DEAL:\n"
                        f"Crop: {args.get('crop', '').title()} ({args.get('quantity')}q)\n"
                        f"Market: {args.get('mandi')}\nPrice: ₹{int(float(args.get('price',0))):,}/q\n"
                        f"Net Profit: ₹{int(float(args.get('profit',0))):,}\n\n"
                        f"📞 Call back to connect to buyer! {TWILIO_NUMBER}")
            try:
                twilio_client.messages.create(to=sms_recipient, from_=TWILIO_NUMBER, body=sms_body)
                print(f"✅ SMS sent to {sms_recipient}!")
                response.say("The summary has been sent to your phone. Goodbye.", language=lang, voice='Polly.Aditi')
            except Exception as e:
                print(f"❌ SMS Error: {e}")
                response.say("Sorry, there was an error sending the SMS. Goodbye.", language=lang, voice='Polly.Aditi')
        else:
            response.say("SMS service is unavailable. Goodbye.", language=lang, voice='Polly.Aditi')
    else:
        response.say("Invalid selection. Goodbye.", language=lang, voice='Polly.Aditi')
    return str(response)

@app.route('/dashboard', methods=['GET'])
def dashboard():
    try:
        logs = json.load(open('call_logs.json', 'r', encoding='utf-8'))
    except:
        logs = []
    
    total_calls, total_profit = len(logs), sum(float(log.get('net_profit', 0)) for log in logs)
    
    rows = "".join(f"<tr><td>{log.get('timestamp', 'N/A')[:19].replace('T', ' ')}</td><td>{log.get('crop', '-').title()}</td><td>{log.get('quantity', '-')}q</td><td>{log.get('best_mandi', '-')}</td><td>₹{int(float(log.get('net_profit', 0))):,}</td><td>{log.get('choice', '-').title()}</td></tr>" for log in reversed(logs[-20:]))
    
    html = f"""<!DOCTYPE html><html lang="en"><head><title>Dashboard</title><meta charset="utf-8"><style>body{{font-family:sans-serif;margin:20px;background:#f7fafc;}}h1{{color:#2f855a;}}.stats{{display:flex;gap:20px;margin:20px 0;}}.card{{background:white;padding:20px;border-radius:8px;flex:1;box-shadow:0 4px 6px rgba(0,0,0,0.1);text-align:center;}}.value{{font-size:32px;font-weight:bold;color:#2f855a;}}table{{width:100%;border-collapse:collapse;background:white;box-shadow:0 4px 6px rgba(0,0,0,0.1);}}th,td{{padding:12px 15px;text-align:left;border-bottom:1px solid #edf2f7;}}th{{background:#48bb78;color:white;}}</style></head><body><h1>🌾 Agri-Voice Connect Dashboard</h1><div class="stats"><div class="card"><div class="value">{total_calls}</div><div>Total Calls</div></div><div class="card"><div class="value">₹{int(total_profit):,}</div><div>Total Profit</div></div></div><h2>Recent Transactions</h2><table><tr><th>Time</th><th>Crop</th><th>Quantity</th><th>Market</th><th>Net Profit</th><th>Action</th></tr>{rows}</table></body></html>"""
    return html

if __name__ == '__main__':
    if not os.path.exists('call_logs.json'):
        with open('call_logs.json', 'w', encoding='utf-8') as f: json.dump([], f)
    print("="*50 + "\n🚀 Agri-Voice Connect Server Starting...\n" + "="*50)
    print(f"✅ Twilio SID: {TWILIO_ACCOUNT_SID[:10]}..." if TWILIO_ACCOUNT_SID else "❌ Twilio SID missing")
    print(f"✅ Twilio Number: {TWILIO_NUMBER}" if TWILIO_NUMBER else "❌ Twilio Number missing")
    print("="*50)
    app.run(host='0.0.0.0', port=5000, debug=True)

