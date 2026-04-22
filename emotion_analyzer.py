# analysis/emotion_analyzer.py

class EmotionAnalyzer:
    """
    محلل المشاعر السبع من الصوت
    """

    def __init__(self):
        self.emotions = [
            'happiness',  # 😊 سعادة
            'sadness',  # 😢 حزن
            'anger',  # 😠 غضب
            'fear',  # 😨 خوف
            'surprise',  # 😲 مفاجأة
            'disgust',  # 🤢 اشمئزاز
            'calmness'  # 😌 هدوء
        ]

        # رسائل المشاعر
        self.emotion_messages = {
            'happiness': [
                "😊 صوتك ينبض بالحياة!",
                "✨ تفاؤلك يضيء المكان",
                "🌟 سعادتك معدية!"
            ],
            'sadness': [
                "😢 تمر بلحظة هدوء، هذا طبيعي",
                "💙 خذ وقتك، المشاعر مؤقتة",
                "🌧️ بعد المطر تشرق الشمس"
            ],
            'anger': [
                "😤 أشعر ببعض الغضب، تعال نتنفس سوية",
                "🌪️ خذ نفساً عميقاً... أبطأ",
                "💪 الغضب طاقة، وجهها صح"
            ],
            'fear': [
                "😨 لا تخف، أنا هنا معك",
                "🫂 الخوف طبيعي، لكنك أقوى",
                "🌟 أنت أشجع مما تتصور"
            ],
            'surprise': [
                "😲 واو! مفاجأة سارة؟",
                "✨ لحظات الدهشة تذكرنا بالحياة",
                "🎁 كل يوم يحمل جديد"
            ],
            'disgust': [
                "🤢 صوتك معبر، هل شيء مزعج؟",
                "🌿 ابتعد عن ما يزعجك",
                "💚 اختر ما يريح قلبك"
            ],
            'calmness': [
                "😌 هدوؤك يبعث الطمأنينة",
                "🌊 صوتك كالماء الجاري",
                "🧘 في سكونك قوة عظيمة"
            ]
        }

    def analyze_emotions(self, features):
        """
        تحليل المشاعر من الميزات الصوتية
        ترجع قاموس بدرجات المشاعر الـ 7
        """

        emotions = {}

        # 1. السعادة: نبرة متنوعة + طاقة معتدلة + سرعة معتدلة
        emotions['happiness'] = self._calculate_happiness(features)

        # 2. الحزن: نبرة منخفضة + طاقة منخفضة + صمت
        emotions['sadness'] = self._calculate_sadness(features)

        # 3. الغضب: نبرة حادة + طاقة عالية + تقلبات
        emotions['anger'] = self._calculate_anger(features)

        # 4. الخوف: نبرة عالية + سرعة سريعة + طاقة منخفضة
        emotions['fear'] = self._calculate_fear(features)

        # 5. المفاجأة: نبرة مرتفعة فجأة + طاقة لحظية
        emotions['surprise'] = self._calculate_surprise(features)

        # 6. الاشمئزاز: نبرة منخفضة + تشويش + طاقة غير مستقرة
        emotions['disgust'] = self._calculate_disgust(features)

        # 7. الهدوء: استقرار + طاقة منخفضة + سرعة بطيئة
        emotions['calmness'] = self._calculate_calmness(features)

        return emotions

    def _calculate_happiness(self, f):
        """😊 السعادة"""
        score = 0.3  # قيمة افتراضية

        # نبرة متنوعة
        if f.get('pitch_std', 30) > 35:
            score += 0.15

        # طاقة معتدلة
        energy = f.get('energy_mean', 0.05)
        if 0.04 <= energy <= 0.07:
            score += 0.15

        # سرعة معتدلة
        speech = f.get('speech_rate', 100)
        if 110 <= speech <= 150:
            score += 0.15

        # استقرار
        if f.get('stability', 0.5) > 0.6:
            score += 0.1

        return min(score, 1.0)

    def _calculate_sadness(self, f):
        """😢 الحزن"""
        score = 0.2

        # نبرة منخفضة
        if f.get('pitch_mean', 150) < 130:
            score += 0.2
        elif f.get('pitch_mean', 150) < 145:
            score += 0.1

        # طاقة منخفضة
        if f.get('energy_mean', 0.05) < 0.03:
            score += 0.2
        elif f.get('energy_mean', 0.05) < 0.04:
            score += 0.1

            # صمت طويل
        if f.get('silence_ratio', 0.2) > 0.3:
            score += 0.15

            # سرعة بطيئة
        if f.get('speech_rate', 100) < 90:
            score += 0.15

        return min(score, 1.0)

    def _calculate_anger(self, f):
        """😠 الغضب"""
        score = 0.15

            # طاقة عالية
        if f.get('energy_mean', 0.05) > 0.08:
            score += 0.2
        elif f.get('energy_mean', 0.05) > 0.06:
            score += 0.1

            # تقلبات حادة
        if f.get('pitch_std', 30) > 50:
            score += 0.2
        elif f.get('pitch_std', 30) > 40:
            score += 0.1

            # تشويش
        if f.get('zcr_mean', 0.1) > 0.14:
            score += 0.15

            # سرعة سريعة
        if f.get('speech_rate', 100) > 150:
            score += 0.15

            # نبرة حادة
        if f.get('pitch_mean', 150) > 170:
            score += 0.1

        return min(score, 1.0)

    def _calculate_fear(self, f):
        """😨 الخوف"""
        score = 0.15

            # نبرة مرتفعة
        if f.get('pitch_mean', 150) > 165:
            score += 0.15

            # سرعة سريعة
        if f.get('speech_rate', 100) > 140:
            score += 0.15

            # تقلبات
        if f.get('pitch_std', 30) > 40:
            score += 0.15

            # طاقة منخفضة (خوف يخفض الطاقة أحياناً)
        if f.get('energy_mean', 0.05) < 0.04:
            score += 0.1

        return min(score, 1.0)

    def _calculate_surprise(self, f):
        """😲 المفاجأة"""
        score = 0.2

            # تغير مفاجئ في النبرة
        if f.get('pitch_std', 30) > 45:
            score += 0.2

            # طاقة لحظية
        if f.get('energy_mean', 0.05) > 0.06:
            score += 0.15

        return min(score, 1.0)

    def _calculate_disgust(self, f):
        """🤢 الاشمئزاز"""
        score = 0.15

            # نبرة منخفضة
        if f.get('pitch_mean', 150) < 135:
            score += 0.15

            # تشويش
        if f.get('zcr_mean', 0.1) > 0.12:
            score += 0.15

            # طاقة غير مستقرة
        if f.get('energy_std', 0.02) > 0.03:
            score += 0.1

        return min(score, 1.0)

    def _calculate_calmness(self, f):
        """😌 الهدوء"""
        score = 0.4

            # استقرار نبرة
        if f.get('pitch_std', 30) < 30:
            score += 0.2
        elif f.get('pitch_std', 30) < 35:
            score += 0.1

            # سرعة منخفضة
        if f.get('speech_rate', 100) < 110:
            score += 0.2
        elif f.get('speech_rate', 100) < 120:
            score += 0.1

            # طاقة منخفضة
        if f.get('energy_mean', 0.05) < 0.04:
            score += 0.1

        return min(score, 1.0)

    def get_dominant_emotion(self, emotions):
        """المشاعر السائدة (أعلى درجة)"""
        dominant = max(emotions, key=emotions.get)
        return dominant, emotions[dominant]

    def get_emotion_message(self, emotion):
        """رسالة لطيفة للمشاعر"""
        import random
        messages = self.emotion_messages.get(emotion, ["💚 مشاعرك جميلة"])
        return random.choice(messages)

    def get_emotion_emoji(self, emotion):
        """إيموجي المشاعر"""
        emojis = {
            'happiness': '😊',
            'sadness': '😢',
            'anger': '😠',
            'fear': '😨',
            'surprise': '😲',
            'disgust': '🤢',
            'calmness': '😌'
            }
        return emojis.get(emotion, '💚')