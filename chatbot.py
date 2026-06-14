from flask import Flask, jsonify, request, render_template
from googletrans import Translator
from gtts import gTTS
from difflib import SequenceMatcher
import unicodedata
import json
import os
import uuid

app = Flask(__name__)
translator = Translator()

# ------------------ Load FAQ ------------------
with open("faq.json", "r", encoding="utf-8") as f:
    faqs = json.load(f)["faqs"]

# ------------------ Helpers ------------------
def normalize_text(text):
    return unicodedata.normalize('NFKC', text).strip().lower()

def is_similar(a, b, threshold=0.75):
    return SequenceMatcher(None, a, b).ratio() >= threshold


# ------------------ UPDATED get_faq_reply ------------------
def get_faq_reply(user_msg, lang="en"):
    user_msg_norm = normalize_text(user_msg)

    for faq in faqs:
        # Match both keywords and questions
        all_texts = faq["keyword"].split(",") + [
            faq["question"]["en"],
            faq["question"]["kn"],
            faq["question"]["hi"]
        ]

        for text in all_texts:
            if is_similar(user_msg_norm, normalize_text(text)):
                return faq["answer"].get(lang, faq["answer"]["en"])

    # Fallback message in 3 languages
    fallback = {
        "en": "Sorry, I didn’t understand. Please try again.",
        "kn": "ಕ್ಷಮಿಸಿ, ನನಗೆ ಅರ್ಥವಾಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಮತ್ತೊಮ್ಮೆ ಪ್ರಯತ್ನಿಸಿ.",
        "hi": "माफ कीजिए, मैं समझ नहीं पाया। कृपया फिर से कोशिश करें।"
    }

    return fallback.get(lang, fallback["en"])


# ------------------ Routes ------------------
@app.route('/')
def home():
    return render_template('chat.html')

@app.route('/chat', methods=['POST'])
def chat():
    data = request.json
    user_msg = data['message']
    lang = data.get('lang', 'en')

    reply = get_faq_reply(user_msg, lang)

    # Create replies folder
    os.makedirs("static/replies", exist_ok=True)

    # Create unique voice filename
    filename = f"reply_{uuid.uuid4().hex}.mp3"
    audio_file = os.path.join("static/replies", filename)

    # Generate voice output
    try:
        tts = gTTS(text=reply, lang=lang)
        tts.save(audio_file)
    except Exception:
        reply = "Sorry, voice generation failed."
        audio_file = ""

    return jsonify({"reply": reply, "audio": audio_file})

if __name__ == '__main__':
    app.run(debug=True)
