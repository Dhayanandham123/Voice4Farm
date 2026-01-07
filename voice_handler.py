import re

class VoiceHandler:
    """
    Handles parsing of spoken text with more robust logic.
    This version tokenizes input to avoid partial matches and uses whole-word matching.
    """
    
    def __init__(self):
        """Initialize with crop and number keywords"""
        self.crop_keywords = {
            'tomato': ['tomato', 'tomatoes', 'tamatar', 'टमाटर', 'ಟೊಮೇಟೊ', 'தக்காளி'],
            'onion': ['onion', 'onions', 'pyaaz', 'pyaz', 'प्याज', 'ಈರುಳ್ಳಿ', 'வெங்காயம்'],
            'potato': ['potato', 'potatoes', 'aloo', 'aaloo', 'आलू', 'ಆಲೂಗಡ್ಡೆ', 'உருளைக்கிழங்கு'],
            'wheat': ['wheat', 'gehun', 'gehu', 'गेहूं', 'ಗೋಧಿ', 'கோதுமை']
        }
        
        # Expanded number words for better matching
        self.number_words = {
            # English
            'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5,
            'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10,
            'eleven': 11, 'twelve': 12, 'thirteen': 13, 'fourteen': 14, 'fifteen': 15,
            'sixteen': 16, 'seventeen': 17, 'eighteen': 18, 'nineteen': 19, 'twenty': 20,
            'thirty': 30, 'forty': 40, 'fifty': 50, 'hundred': 100,
            # Hindi (transliterated)
            'ek': 1, 'do': 2, 'teen': 3, 'char': 4, 'paanch': 5,
            'chhe': 6, 'saat': 7, 'aath': 8, 'nau': 9, 'das': 10,
            'gyarah': 11, 'barah': 12, 'pandrah': 15, 'bees': 20,
            'tees': 30, 'chaalis': 40, 'pachaas': 50, 'sau': 100,
            # Kannada (transliterated)
            'ondu': 1, 'eradu': 2, 'mooru': 3, 'nalku': 4, 'aidu': 5,
            'aaru': 6, 'elu': 7, 'entu': 8, 'ombattu': 9, 'hattu': 10,
        }

    def parse_crop_input(self, spoken_text, language='en-IN'):
        """
        Parse crop and quantity from spoken text using improved keyword matching.
        """
        if not spoken_text:
            return {'crop': None, 'quantity': None}
        
        text_lower = spoken_text.lower()
        
        # Find crop using whole-word matching for better accuracy
        detected_crop = None
        for crop, keywords in self.crop_keywords.items():
            for keyword in keywords:
                if re.search(r'\b' + re.escape(keyword.lower()) + r'\b', text_lower):
                    detected_crop = crop
                    break
            if detected_crop:
                break
        
        # Find quantity using the more robust extraction method
        detected_quantity = self.extract_number(text_lower)
        
        return {
            'crop': detected_crop,
            'quantity': detected_quantity
        }
    
    def extract_number(self, text):
        """
        Extract quantity from text (More Robust Version).
        It prioritizes digits and then tokenizes text to find number words.
        """
        if not text:
            return None
        
        # Strategy 1: Look for digits first (e.g., "5 quintals"). This is most reliable.
        digit_pattern = r'\b(\d+(?:\.\d+)?)\b'
        matches = re.findall(digit_pattern, text)
        if matches:
            try:
                return float(matches[0])
            except ValueError:
                pass
        
        # Strategy 2: Look for number words (e.g., "five quintals").
        # This tokenizes the string to prevent matching parts of words (like "one" in "stone").
        words = re.findall(r'\b\w+\b', text.lower())
        for word in words:
            if word in self.number_words:
                return float(self.number_words[word])
        
        return None
    
    def generate_market_insight(self, crop, quantity, mandi, profit):
        """
        Generate a simple market insight message.
        """
        insights = [
            f"Great news! {mandi} is offering excellent rates for {crop} today.",
            f"Solid performance! Your {quantity} quintals of {crop} will fetch good returns at {mandi}.",
            f"Perfect timing! The {mandi} market is showing strong demand for {crop}.",
            f"Excellent deal! You're getting competitive pricing at {mandi} for your {crop}.",
        ]
        
        if profit > 10000:
            return insights[0]
        elif profit > 5000:
            return insights[1]
        else:
            return insights[2]
