import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier
import joblib
import os


class MentalHealthAnalyzer:
    """محلل متقدم للحالة النفسية من الصوت"""

    def __init__(self):
        self.scaler = StandardScaler()
        self.model_path = 'models/emotion_model.h5'
        self.load_or_create_model()

    def load_or_create_model(self):
        """تحميل أو إنشاء نموذج التعلم الآلي"""
        pass

    def analyze_emotion(self, features):
        """تحليل المشاعر من الميزات الصوتية"""

        depression_score = self._calculate_depression_score(features)
        anxiety_score = self._calculate_anxiety_score(features)
        stress_score = self._calculate_stress_score(features)
        stability_score = self._calculate_stability(features)

        overall_tone = 'positive' if (depression_score + anxiety_score + stress_score) / 3 < 0.4 else 'negative'

        return {
            'depression': round(depression_score, 2),
            'anxiety': round(anxiety_score, 2),
            'stress': round(stress_score, 2),
            'stability': round(stability_score, 2),
            'tone': overall_tone,
            'is_positive': overall_tone == 'positive'
        }

    def _calculate_depression_score(self, features):
        """حساب درجة الاكتئاب"""
        score = 0.2

        if features.get('pitch_mean', 150) < 130:
            score += 0.2
        if features.get('speech_rate', 100) < 90:
            score += 0.2
        if features.get('pitch_std', 30) < 25:
            score += 0.15
        if features.get('energy_mean', 0.05) < 0.03:
            score += 0.15
        if features.get('silence_ratio', 0.2) > 0.3:
            score += 0.15

        return np.clip(score, 0, 1)

    def _calculate_anxiety_score(self, features):
        """حساب درجة القلق - نسخة مضبوطة"""
        score = 0.1  # بداية منخفضة

        # سرعة الكلام - وزن أقل
        speech_rate = features.get('speech_rate', 100)
        if speech_rate > 170:
            score += 0.2
        elif speech_rate > 150:
            score += 0.1
        elif speech_rate > 130:
            score += 0.05

        # نبرة الصوت - وزن أقل
        pitch = features.get('pitch_mean', 150)
        if pitch > 190:
            score += 0.15
        elif pitch > 170:
            score += 0.1

        # تقلبات النبرة
        pitch_std = features.get('pitch_std', 30)
        if pitch_std > 55:
            score += 0.15
        elif pitch_std > 45:
            score += 0.1

        # طاقة الصوت
        energy = features.get('energy_mean', 0.05)
        if energy > 0.09:
            score += 0.1
        elif energy > 0.07:
            score += 0.05

        return np.clip(score, 0, 0.8)  # حد أقصى 80%

    def _calculate_stress_score(self, features):
        """حساب درجة التوتر - نسخة مضبوطة"""
        score = 0.1  # بداية منخفضة

        # طاقة الصوت
        energy = features.get('energy_mean', 0.05)
        if energy > 0.09:
            score += 0.2
        elif energy > 0.07:
            score += 0.1

        # تشويش في الصوت
        zcr = features.get('zcr_mean', 0.1)
        if zcr > 0.16:
            score += 0.15
        elif zcr > 0.13:
            score += 0.1

        # تقلبات حادة
        pitch_std = features.get('pitch_std', 30)
        if pitch_std > 50:
            score += 0.15
        elif pitch_std > 40:
            score += 0.1

        # سرعة الكلام
        speech_rate = features.get('speech_rate', 100)
        if speech_rate > 160:
            score += 0.1

        return np.clip(score, 0, 0.75)  # حد أقصى 75%

    def _calculate_stability(self, features):
        """حساب الاستقرار النفسي - وزن أعلى"""
        stability = 0.3

        # استقرار النبرة
        pitch_std = features.get('pitch_std', 30)
        if pitch_std < 25:
            stability += 0.25
        elif pitch_std < 35:
            stability += 0.15

        # سرعة معتدلة
        speech_rate = features.get('speech_rate', 100)
        if 90 <= speech_rate <= 130:
            stability += 0.2
        elif 80 <= speech_rate <= 140:
            stability += 0.1

        # طاقة معتدلة
        energy = features.get('energy_mean', 0.05)
        if 0.03 <= energy <= 0.06:
            stability += 0.15

        return np.clip(stability, 0, 1)

    # داخل mental_analyzer.py - أضيفي هذه الدوال

    def analyze_with_emotions(self, features):
        """تحليل كامل مع المشاعر"""

        from emotion_analyzer import EmotionAnalyzer

        # إنشاء محلل المشاعر
        emotion_analyzer = EmotionAnalyzer()

        # التحليل الأساسي
        base_analysis = self.analyze_emotion(features)

        # تحليل المشاعر
        emotions = emotion_analyzer.analyze_emotions(features)

        # دمج النتائج
        base_analysis['emotions'] = emotions

        # المشاعر السائدة
        dominant, score = emotion_analyzer.get_dominant_emotion(emotions)
        base_analysis['dominant_emotion'] = dominant
        base_analysis['dominant_score'] = score

        # رسالة المشاعر
        base_analysis['emotion_message'] = emotion_analyzer.get_emotion_message(dominant)
        base_analysis['emotion_emoji'] = emotion_analyzer.get_emotion_emoji(dominant)

        return base_analysis

    def get_detailed_feedback(self, analysis):
        """تغذية راجعة دقيقة"""
        feedback = []

        if analysis['anxiety'] < 0.3:
            feedback.append("✅ مستوى القلق منخفض جداً - ممتاز")
        elif analysis['anxiety'] < 0.5:
            feedback.append("🟡 قلق طبيعي - لا تقلق")
        else:
            feedback.append("🟠 هناك بعض القلق - جرب التنفس العميق")

        if analysis['stress'] < 0.3:
            feedback.append("✅ مستوى التوتر منخفض - أنت مرتاح")
        elif analysis['stress'] < 0.5:
            feedback.append("🟡 توتر طبيعي - استمر")
        else:
            feedback.append("🟠 توتر مرتفع قليلاً - خذ راحة")

        return feedback

    def get_recommendations(self, analysis):
        """توليد توصيات مخصصة"""
        recommendations = []

        # الاكتئاب - 3 توصيات
        if analysis['depression'] > 0.6:
            recommendations.append("🎯 تحدث مع شخص تثق به عن مشاعرك")
            recommendations.append("🌅 حاول التعرض لأشعة الشمس 15 دقيقة يومياً")
            recommendations.append("📝 دوّن 3 أشياء أنت ممتن لها قبل النوم")
        elif analysis['depression'] > 0.4:
            recommendations.append("🚶 امشي 20 دقيقة في الهواء الطلق")
            recommendations.append("🎵 استمع لموسيقى تحسن مزاجك")

        # القلق - 3 توصيات
        if analysis['anxiety'] > 0.5:
            recommendations.append("🧘 جرب تمرين التنفس 4-7-8")
            recommendations.append("📵 ابتعد عن الشاشات قبل النوم بساعة")
            recommendations.append("☕ قلل من الكافيين")
        elif analysis['anxiety'] > 0.3:
            recommendations.append("🎧 استمع لموسيقى هادئة")
            recommendations.append("📋 نظم مهامك")

        # التوتر - 3 توصيات
        if analysis['stress'] > 0.5:
            recommendations.append("⏰ خذ 5 دقائق راحة كل ساعة")
            recommendations.append("🧘‍♂️ جرب تمارين التمدد")
            recommendations.append("🚿 خذ حماماً دافئاً")
        elif analysis['stress'] > 0.3:
            recommendations.append("🌿 اشرب شاي أعشاب")
            recommendations.append("🎯 ركز على مهمة واحدة")

        # الاستقرار المنخفض
        if analysis.get('stability', 0) < 0.5:
            recommendations.append("😴 نم 7-8 ساعات يومياً")
            recommendations.append("🥗 تناول طعاماً صحياً")

        # إذا مافي توصيات
        if len(recommendations) < 2:
            recommendations.append("🌟 حالتك النفسية جيدة! استمر")
            recommendations.append("💪 مارس الرياضة بانتظام")
            recommendations.append("👥 تواصل مع الأصدقاء")

        return recommendations[:5]  # أرجع أول 5 توصيات كحد أقصى