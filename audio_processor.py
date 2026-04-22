import librosa
import numpy as np
import soundfile as sf
import tempfile
import os
from io import BytesIO
from config import SAMPLE_RATE, DURATION


class AudioProcessor:
    def __init__(self):
        self.sample_rate = SAMPLE_RATE
        self.duration = DURATION

    def convert_to_wav(self, audio_bytes, file_extension):
        """تحويل أي صوت لـ WAV"""
        try:
            # اكتب البايتات لملف مؤقت
            with tempfile.NamedTemporaryFile(suffix=file_extension, delete=False) as temp_in:
                temp_in.write(audio_bytes)
                temp_in_path = temp_in.name

            # اقرأ الصوت باستخدام librosa مباشرة
            y, sr = librosa.load(temp_in_path, sr=self.sample_rate)

            # احفظ كـ WAV
            with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_out:
                sf.write(temp_out.name, y, sr)

            # احذف الملف المؤقت
            os.unlink(temp_in_path)
            return temp_out.name

        except Exception as e:
            print(f"خطأ في التحويل: {e}")
            return None

    def extract_features_deep(self, audio_path):
        """استخراج الميزات من الصوت"""
        try:
            y, sr = librosa.load(audio_path, sr=self.sample_rate, duration=self.duration)
            y = librosa.util.normalize(y)

            features = {}

            # MFCCs
            mfccs = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=13)
            for i in range(13):
                features[f'mfcc_{i}_mean'] = np.mean(mfccs[i])

            # Pitch
            pitches, magnitudes = librosa.piptrack(y=y, sr=sr)
            pitches = pitches[magnitudes > np.max(magnitudes) / 2]
            features['pitch_mean'] = np.mean(pitches) if len(pitches) > 0 else 150
            features['pitch_std'] = np.std(pitches) if len(pitches) > 0 else 30
            features['pitch_range'] = np.max(pitches) - np.min(pitches) if len(pitches) > 0 else 100

            # Energy
            features['energy_mean'] = np.mean(librosa.feature.rms(y=y))
            features['energy_std'] = np.std(librosa.feature.rms(y=y))

            # Zero Crossing Rate
            features['zcr_mean'] = np.mean(librosa.feature.zero_crossing_rate(y))
            features['zcr_std'] = np.std(librosa.feature.zero_crossing_rate(y))

            # Speech rate
            tempo, _ = librosa.beat.beat_track(y=y, sr=sr)
            features['speech_rate'] = tempo if isinstance(tempo, (int, float)) else tempo[0]

            # Silence ratio
            non_silent = librosa.effects.split(y, top_db=30)
            speech_duration = sum([end - start for start, end in non_silent]) / sr
            total_duration = len(y) / sr
            features['silence_ratio'] = (total_duration - speech_duration) / total_duration

            # Spectral features
            features['spectral_centroid_mean'] = np.mean(librosa.feature.spectral_centroid(y=y, sr=sr))
            features['spectral_bandwidth_mean'] = np.mean(librosa.feature.spectral_bandwidth(y=y, sr=sr))
            features['spectral_rolloff_mean'] = np.mean(librosa.feature.spectral_rolloff(y=y, sr=sr))

            return features

        except Exception as e:
            print(f"خطأ في استخراج الميزات: {e}")
            return None

    def get_audio_duration(self, audio_path):
        try:
            y, sr = librosa.load(audio_path, sr=None)
            return librosa.get_duration(y=y, sr=sr)
        except:
            return 0