import os
from dotenv import load_dotenv

load_dotenv()

# توكن بوت التيليغرام
TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')

# إعدادات الصوت
SUPPORTED_AUDIO_FORMATS = ['.wav', '.mp3', '.ogg', '.m4a', '.flac', '.opus']
MAX_AUDIO_DURATION = 60  # أقصى مدة للصوت بالثواني
SAMPLE_RATE = 22050
DURATION = 30  # مدة التحليل بالثواني

# عتبات التحليل
THRESHOLDS = {
    'depression': {'low': 0.3, 'medium': 0.5, 'high': 0.7},
    'anxiety': {'low': 0.3, 'medium': 0.5, 'high': 0.7},
    'stress': {'low': 0.3, 'medium': 0.5, 'high': 0.7}
}

# رسائل البوت
WELCOME_MESSAGE = """
🧠 مرحباً بك في مساعد الصحة النفسية الذكي!

أستطيع تحليل حالتك النفسية من خلال صوتك وتقديم نصائح مخصصة.

🎤 كيف يعمل؟
1. أرسل لي رسالة صوتية
2. سأقوم بتحليل نبرة صوتك
3. سأقدم لك تقييماً للحالة ونصائح مناسبة

✨ فقط أرسل لي صوتك وسأبدأ التحليل!
"""

ERROR_MESSAGES = {
    'no_audio': "❌ لم يتم استقبال ملف صوتي. الرجاء إرسال رسالة صوتية.",
    'long_audio': f"⚠️ المدة الصوتية طويلة جداً. الرجاء إرسال ملف لا يتجاوز {MAX_AUDIO_DURATION} ثانية.",
    'processing': "⚠️ حدث خطأ أثناء معالجة الصوت. الرجاء المحاولة مرة أخرى.",
    'format': "❌ صيغة الملف غير مدعومة. الصيغ المدعومة: " + ", ".join(SUPPORTED_AUDIO_FORMATS)
}