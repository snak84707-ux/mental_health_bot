import sqlite3
from datetime import datetime
import os


class Database:
    def __init__(self, db_path=None):
        """إنشاء اتصال بقاعدة البيانات"""
        if db_path is None:
            # المسار الافتراضي: مجلد المشروع
            db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'mental_health.db')

        self.db_path = db_path
        self.conn = None
        self.connect()
        self.create_tables()

    def connect(self):
        """الاتصال بقاعدة البيانات"""
        self.conn = sqlite3.connect(self.db_path)
        # لاسترجاع النتائج كـ dictionary
        self.conn.row_factory = sqlite3.Row

    def create_tables(self):
        """إنشاء الجداول إذا لم تكن موجودة"""

        # جدول المستخدمين
        self.conn.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                first_name TEXT,
                last_name TEXT,
                language TEXT,
                first_seen TEXT,
                last_seen TEXT
            )
        ''')

        # جدول التحليلات (مرة واحدة فقط مع حقل emotion)
        self.conn.execute('''
            CREATE TABLE IF NOT EXISTS analysis (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                timestamp TEXT,
                depression REAL,
                anxiety REAL,
                stress REAL,
                stability REAL,
                is_positive INTEGER,
                emotion TEXT,
                duration REAL,
                FOREIGN KEY (user_id) REFERENCES users (user_id)
            )
        ''')

        # جدول الإحصائيات (اختياري)
        self.conn.execute('''
            CREATE TABLE IF NOT EXISTS stats (
                user_id INTEGER,
                date TEXT,
                avg_depression REAL,
                avg_anxiety REAL,
                avg_stress REAL,
                count INTEGER,
                PRIMARY KEY (user_id, date)
            )
        ''')

        self.conn.commit()

    def save_user(self, user_id, username=None, first_name=None, last_name=None, language=None):
        """حفظ أو تحديث بيانات المستخدم"""
        now = datetime.now().isoformat()

        # التحقق إذا المستخدم موجود
        cursor = self.conn.execute('SELECT first_seen FROM users WHERE user_id = ?', (user_id,))
        row = cursor.fetchone()

        if row:
            # تحديث آخر ظهور
            self.conn.execute('''
                UPDATE users 
                SET username = ?, first_name = ?, last_name = ?, language = ?, last_seen = ?
                WHERE user_id = ?
            ''', (username, first_name, last_name, language, now, user_id))
        else:
            # إضافة مستخدم جديد
            self.conn.execute('''
                INSERT INTO users (user_id, username, first_name, last_name, language, first_seen, last_seen)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (user_id, username, first_name, last_name, language, now, now))

        self.conn.commit()

    def save_analysis(self, user_id, analysis_result, duration=None):
        """حفظ نتيجة تحليل مع المشاعر"""
        now = datetime.now().isoformat()

        # المشاعر السائدة
        dominant_emotion = analysis_result.get('dominant_emotion', 'unknown')

        self.conn.execute('''
            INSERT INTO analysis 
            (user_id, timestamp, depression, anxiety, stress, stability, is_positive, emotion, duration)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            user_id,
            now,
            analysis_result['depression'],
            analysis_result['anxiety'],
            analysis_result['stress'],
            analysis_result.get('stability', 0.5),
            1 if analysis_result['is_positive'] else 0,
            dominant_emotion,  # 👈 حفظ المشاعر
            duration
        ))

        self.conn.commit()
        return self.conn.execute('SELECT last_insert_rowid()').fetchone()[0]

    def get_user_history(self, user_id, limit=10, offset=0):
        """جلب آخر تحليلات المستخدم"""
        cursor = self.conn.execute('''
                    SELECT id, timestamp, depression, anxiety, stress, stability, is_positive, emotion, duration
                    FROM analysis
                    WHERE user_id = ?
                    ORDER BY timestamp DESC
                    LIMIT ? OFFSET ?
                ''', (user_id, limit, offset))

        return [dict(row) for row in cursor.fetchall()]

    def get_user_stats(self, user_id, days=None):
        """إحصائيات المستخدم"""

        if days:
            # آخر X يوم
            from datetime import datetime, timedelta
            cutoff = (datetime.now() - timedelta(days=days)).isoformat()
            cursor = self.conn.execute('''
                        SELECT 
                            COUNT(*) as total_analysis,
                            AVG(depression) as avg_depression,
                            AVG(anxiety) as avg_anxiety,
                            AVG(stress) as avg_stress,
                            AVG(stability) as avg_stability,
                            MAX(depression) as max_depression,
                            MIN(depression) as min_depression
                        FROM analysis
                        WHERE user_id = ? AND timestamp > ?
                    ''', (user_id, cutoff))
        else:
            # كل التحاليل
            cursor = self.conn.execute('''
                        SELECT 
                            COUNT(*) as total_analysis,
                            AVG(depression) as avg_depression,
                            AVG(anxiety) as avg_anxiety,
                            AVG(stress) as avg_stress,
                            AVG(stability) as avg_stability,
                            MAX(depression) as max_depression,
                            MIN(depression) as min_depression
                        FROM analysis
                        WHERE user_id = ?
                    ''', (user_id,))

        row = cursor.fetchone()
        return dict(row) if row else {}

    def get_last_analysis(self, user_id):
        """آخر تحليل للمستخدم"""
        cursor = self.conn.execute('''
                    SELECT * FROM analysis
                    WHERE user_id = ?
                    ORDER BY timestamp DESC
                    LIMIT 1
                ''', (user_id,))

        row = cursor.fetchone()
        return dict(row) if row else None

    def delete_old_analysis(self, days=30):
        """حذف تحاليل أقدم من X يوم (لتنظيف قاعدة البيانات)"""
        from datetime import datetime, timedelta
        cutoff = (datetime.now() - timedelta(days=days)).isoformat()

        self.conn.execute('''
                    DELETE FROM analysis
                    WHERE timestamp < ?
                ''', (cutoff,))

        self.conn.commit()
        return self.conn.total_changes

    def close(self):
        """إغلاق الاتصال بقاعدة البيانات"""
        if self.conn:
            self.conn.close()

    def enter(self):
        """لدعم with statement"""
        return self

    def exit(self, exc_type, exc_val, exc_tb):
        """لدعم with statement"""
        self.close()