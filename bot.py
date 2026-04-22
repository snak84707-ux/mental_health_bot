import logging
import os
import io
import matplotlib.pyplot as plt
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes, CallbackQueryHandler
from telegram.constants import ParseMode
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from config import TELEGRAM_BOT_TOKEN, WELCOME_MESSAGE, ERROR_MESSAGES, SUPPORTED_AUDIO_FORMATS, MAX_AUDIO_DURATION
from audio_processor import AudioProcessor
from mental_analyzer import MentalHealthAnalyzer
from database.db_handler import Database

os.makedirs('database',exist_ok= True)

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

audio_processor = AudioProcessor()
analyzer = MentalHealthAnalyzer()
db = Database()

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(WELCOME_MESSAGE, parse_mode=ParseMode.MARKDOWN)


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    help_text = """
🆘 مساعدة البوت

🎤 لتحليل صوتك:
- أرسل رسالة صوتية مباشرة
- أو أرسل ملفاً صوتياً بالصيغ المدعومة

📊 النتائج:
- درجة الاكتئاب
- درجة القلق
- درجة التوتر
- نصائح مخصصة

🔐 خصوصيتك:
يتم حذف الملفات الصوتية فور التحليل
"""
    await update.message.reply_text(help_text, parse_mode=ParseMode.MARKDOWN)


async def handle_audio(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # أرسل رسالة المعالجة
    processing_msg = await update.message.reply_text("🔄 جاري معالجة الصوت وتحليله...")

    try:
        audio_file = None
        file_extension = ''

        if update.message.voice:
            audio_file = await update.message.voice.get_file()
            file_extension = '.ogg'
        elif update.message.audio:
            audio_file = await update.message.audio.get_file()
            file_extension = os.path.splitext(update.message.audio.file_name)[1]
        elif update.message.document:
            file_name = update.message.document.file_name
            file_extension = os.path.splitext(file_name)[1].lower()

            if file_extension not in SUPPORTED_AUDIO_FORMATS:
                await processing_msg.edit_text(ERROR_MESSAGES['format'])
                return

            audio_file = await update.message.document.get_file()
        else:
            await processing_msg.edit_text(ERROR_MESSAGES['no_audio'])
            return

        audio_bytes = await audio_file.download_as_bytearray()
        wav_path = audio_processor.convert_to_wav(audio_bytes, file_extension)

        if not wav_path:
            await processing_msg.edit_text(ERROR_MESSAGES['processing'])
            return

        duration = audio_processor.get_audio_duration(wav_path)
        if duration > MAX_AUDIO_DURATION:
            await processing_msg.edit_text(ERROR_MESSAGES['long_audio'])
            os.unlink(wav_path)
            return

        features = audio_processor.extract_features_deep(wav_path)

        if not features:
            await processing_msg.edit_text(ERROR_MESSAGES['processing'])
            os.unlink(wav_path)
            return

        analysis_result = analyzer.analyze_with_emotions(features)
        recommendations = analyzer.get_recommendations(analysis_result)
        # حفظ التحليل في قاعدة البيانات
        db.save_analysis(update.effective_user.id, analysis_result)

        os.unlink(wav_path)

        user = update.effective_user
        result_message = create_result_message(
            analysis_result,
            recommendations,
            user_first_name=user.first_name,
            username=user.username
        )
        chart_buffer = create_mental_state_chart(analysis_result)

        # ✅ الحل: احذف رسالة المعالجة أولاً
        await processing_msg.delete()

        # ثم أرسل النتائج
        # أولاً: أرسل الرسم البياني
        await update.message.reply_photo(photo=chart_buffer, caption="📊 رسم بياني لحالتك النفسية")

        # ثانياً: أرسل النتيجة النصية (إذا كانت طويلة، نقصها)
        if len(result_message) > 3500:
            # إذا كانت طويلة جداً، نقصها
            short_message = result_message[:3500] + "\n\n✂️ تم اختصار الرسالة للطول"
            await update.message.reply_text(short_message, parse_mode=ParseMode.MARKDOWN)
        else:
            await update.message.reply_text(result_message, parse_mode=ParseMode.MARKDOWN)

    except Exception as e:
        logger.error(f"Error: {e}")
        # ✅ إذا صار خطأ، امسح رسالة المعالجة وأرسل رسالة خطأ جديدة
        try:
            await processing_msg.delete()
        except:
            pass
        await update.message.reply_text(ERROR_MESSAGES['processing'])


def create_result_message(analysis, recommendations, user_first_name=None, username=None):
    """واجهة بدون مكعبات - بسيطة وسريعة"""

    name = user_first_name if user_first_name else "عزيزي المستخدم"
    user_tag = f"@{username}" if username else ""
    greeting = f"مرحباً {name} {user_tag}".strip()

    def get_level_text(score):
        if score < 0.3:
            return "🟢 منخفض"
        elif score < 0.6:
            return "🟡 متوسط"
        else:
            return "🔴 مرتفع"

    # مؤشرات نفسية (بدون مكعبات)
    psych_text = f"""
• 😔 الاكتئاب: {analysis['depression'] * 100:.0f}% ({get_level_text(analysis['depression'])})
• 😰 القلق: {analysis['anxiety'] * 100:.0f}% ({get_level_text(analysis['anxiety'])})
• 😤 التوتر: {analysis['stress'] * 100:.0f}% ({get_level_text(analysis['stress'])})
• 🧘 الاستقرار: {analysis.get('stability', 0) * 100:.0f}% ({get_level_text(analysis.get('stability', 0))})
"""

    # المشاعر
    emotions_text = ""
    emotions_icons = {
        'happiness': '😊', 'sadness': '😢', 'anger': '😠',
        'fear': '😨', 'surprise': '😲', 'disgust': '🤢', 'calmness': '😌'
    }
    emotions_names = {
        'happiness': 'السعادة', 'sadness': 'الحزن', 'anger': 'الغضب',
        'fear': 'الخوف', 'surprise': 'المفاجأة', 'disgust': 'الاشمئزاز', 'calmness': 'الهدوء'
    }

    if 'emotions' in analysis:
        emotions = analysis['emotions']
        emotions_text = "\n💭 مشاعرك الآن:\n"

        for key, name in emotions_names.items():
            if key in emotions:
                score = emotions[key]
                icon = emotions_icons.get(key, '💚')
                emotions_text += f"\n{icon} {name}: {score * 100:.0f}% ({get_level_text(score)})"

        emotions_text += "\n\n━━━━━━━━━━━━━━━━━━━━━━"

    # المشاعر السائدة
    dominant_text = ""
    if 'dominant_emotion' in analysis:
        dom = analysis['dominant_emotion']
        dom_icon = emotions_icons.get(dom, '💚')
        dom_name = emotions_names.get(dom, dom)
        dom_score = analysis.get('dominant_score', 0)

        dominant_text = f"""
🌟 أبرز مشاعرك: {dom_icon} {dom_name} ({dom_score * 100:.0f}%)
💬 رسالة لك: {analysis.get('emotion_message', 'مشاعرك جميلة')}
━━━━━━━━━━━━━━━━━━━━━━"""

    # النبرة العامة
    mood_icon = "😊" if analysis['is_positive'] else "😔"
    mood_text = "إيجابية" if analysis['is_positive'] else "سلبية"

    # التوصيات
    recs_text = ""
    for i, rec in enumerate(recommendations[:5], 1):
        recs_text += f"\n{i}. {rec}"

    # الرسالة النهائية
    message = f"""
╭────────────────────────────────╮
│   🌸 {greeting} 🌸   │
╰────────────────────────────────╯

📈 مؤشراتك النفسية:
{psych_text}

━━━━━━━━━━━━━━━━━━━━━━
{emotions_text}
{dominant_text}

🎭 النبرة العامة: {mood_icon} {mood_text}

💚 نصائح خفيفة:{recs_text}

━━━━━━━━━━━━━━━━━━━━━━
⭐️ تذكر: مشاعرك مؤقتة، وأنت أقوى مما تتصور.
"""

    return message

def create_mental_state_chart(analysis):
    fig = make_subplots(
        rows=1, cols=2,
        subplot_titles=('مستويات الاكتئاب والقلق والتوتر', 'تحليل النبرة العامة'),
        specs=[[{"type": "bar"}, {"type": "pie"}]]
        )

    categories = ['الاكتئاب', 'القلق', 'التوتر']
    values = [analysis['depression'] * 100, analysis['anxiety'] * 100, analysis['stress'] * 100]

    fig.add_trace(
        go.Bar(x=categories, y=values,
               marker_color=['#FF6B6B', '#4ECDC4', '#45B7D1'],
               text=[f'{v:.0f}%' for v in values],
               textposition='auto'),
        row=1, col=1
    )

    positive_score = 1 - (analysis['depression'] + analysis['anxiety'] + analysis['stress']) / 3
    negative_score = 1 - positive_score

    fig.add_trace(
        go.Pie(labels=['إيجابي', 'سلبي'],
               values=[positive_score * 100, negative_score * 100],
               marker_colors=['#66BB6A', '#FF7043'],
               textinfo='label+percent'),
        row=1, col=2
    )

    fig.update_layout(
        showlegend=False,
        height=400,
        width=800,
        font=dict(family="Arial", size=12)
    )

    fig.update_yaxes(title_text="النسبة المئوية", row=1, col=1)

    buf = io.BytesIO()
    fig.write_image(buf, format='png', width=800, height=400)
    buf.seek(0)

    return buf

async def history(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    history = db.get_user_history(user_id, limit=5)

    if not history:
        await update.message.reply_text("📭 لا يوجد تحليلات سابقة.")
        return

    msg = "📊 آخر تحاليلك:\n\n"
    for i, h in enumerate(history, 1):
        mood = "😊" if h['is_positive'] else "😔"
        msg += f"{i}. {h['timestamp'][:16]} {mood}\n"
        msg += f"   • اكتئاب: {h['depression']*100:.0f}%\n"
        msg += f"   • قلق: {h['anxiety']*100:.0f}%\n"
        msg += f"   • توتر: {h['stress']*100:.0f}%\n\n"

    await update.message.reply_text(msg, parse_mode=ParseMode.MARKDOWN)

async def avg(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """إحصائيات معدل التحليلات"""
    user_id = update.effective_user.id
    history = db.get_user_history(user_id, limit=5)  # آخر 5 تحاليل

    if len(history) < 2:
        await update.message.reply_text("📊 تحتاج على الأقل تحليلين لعرض المعدلات.")
        return

    # حساب المعدلات
    avg_dep = sum(h['depression'] for h in history) / len(history)
    avg_anx = sum(h['anxiety'] for h in history) / len(history)
    avg_str = sum(h['stress'] for h in history) / len(history)
    avg_stb = sum(h['stability'] for h in history) / len(history)

    # التحليل الأحدث والأقدم
    latest = history[0]
    oldest = history[-1]

    # التغير
    dep_change = latest['depression'] - oldest['depression']
    anx_change = latest['anxiety'] - oldest['anxiety']
    str_change = latest['stress'] - oldest['stress']

    def change_icon(change):
        if change < -0.1:
            return "📉 تحسن"
        elif change < 0:
            return "↘️ تحسن بسيط"
        elif change > 0.1:
            return "📈 تدهور"
        elif change > 0:
            return "↗️ تدهور بسيط"
        else:
            return "➖ ثابت"

    message = f"""
📊 معدلات آخر 5 تحاليل
━━━━━━━━━━━━━━━━━━━━━

📈 المتوسط:

🟦 اكتئاب: {avg_dep*100:.1f}%
🟩 قلق: {avg_anx*100:.1f}%
🟨 توتر: {avg_str*100:.1f}%
🟪 استقرار: {avg_stb*100:.1f}%

━━━━━━━━━━━━━━━━━━━━━
📉 التغير من أول تحليل:

• اكتئاب: {dep_change*100:+.1f}% {change_icon(dep_change)}
• قلق: {anx_change*100:+.1f}% {change_icon(anx_change)}
• توتر: {str_change*100:+.1f}% {change_icon(str_change)}

━━━━━━━━━━━━━━━━━━━━━
🔝 أعلى نسبة:
• اكتئاب: {max(h['depression'] for h in history)*100:.0f}%
• قلق: {max(h['anxiety'] for h in history)*100:.0f}%
• توتر: {max(h['stress'] for h in history)*100:.0f}%

🔻 أقل نسبة:
• اكتئاب: {min(h['depression'] for h in history)*100:.0f}%
• قلق: {min(h['anxiety'] for h in history)*100:.0f}%
• توتر: {min(h['stress'] for h in history)*100:.0f}%
"""
    await update.message.reply_text(message, parse_mode=ParseMode.MARKDOWN)


def main():
    if not TELEGRAM_BOT_TOKEN:
        logger.error("لم يتم العثور على توكن البوت. الرجاء إضافته في ملف .env")
        return

    application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()

    # أوامر البوت
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("history", history))
    application.add_handler(CommandHandler("avg", avg))

    # استقبال الصوت
    application.add_handler(MessageHandler(
        filters.VOICE | filters.AUDIO | filters.Document.AUDIO,
        handle_audio
    ))

    logger.info("✅ تم تشغيل البوت بنجاح!")

    application.run_polling(
        timeout=120,
        drop_pending_updates=True,
        read_timeout=120,
        write_timeout=120,
        connect_timeout=120,
        pool_timeout=120
    )


if __name__ == '__main__':
    main()