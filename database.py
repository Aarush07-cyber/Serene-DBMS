# ============================================================
#  database.py  —  Database Layer
#  Handles all PostgreSQL / Supabase operations
#  Every function maps to a specific chapter in the report
# ============================================================

import psycopg2
import psycopg2.extras
from contextlib import contextmanager
from config import DB_URL

# ── Connection Pool ──────────────────────────────────────────
def get_connection():
    """Create and return a database connection."""
    try:
        conn = psycopg2.connect(DB_URL)
        conn.autocommit = False
        return conn
    except Exception as e:
        raise ConnectionError(f"Database connection failed: {e}")

@contextmanager
def db_cursor(commit=True):
    """Context manager for database operations."""
    conn = get_connection()
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        yield cur, conn
        if commit:
            conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()


# ════════════════════════════════════════════════════════════
#  CHAPTER 2 — DDL: CREATE TABLES
# ════════════════════════════════════════════════════════════

def chapter2_create_tables():
    """
    Chapter 2.3 — DDL Commands: Create all 6 tables
    as defined in the relational schema.
    """
    ddl_statements = [

        # ── TABLE 1: User ──────────────────────────────────────
        """
        CREATE TABLE IF NOT EXISTS "User" (
            user_id    SERIAL PRIMARY KEY,
            user_name  VARCHAR(50) NOT NULL,
            created_at TIMESTAMPTZ DEFAULT (NOW() AT TIME ZONE 'Asia/Kolkata')
        )
        """,

        # ── TABLE 2: Chat ──────────────────────────────────────
        """
        CREATE TABLE IF NOT EXISTS Chat (
            chat_id    SERIAL PRIMARY KEY,
            user_id    INT NOT NULL,
            message    TEXT NOT NULL,
            sender     VARCHAR(10) CHECK (sender IN ('user', 'bot')),
            timestamp  TIMESTAMPTZ DEFAULT (NOW() AT TIME ZONE 'Asia/Kolkata'),
            FOREIGN KEY (user_id) REFERENCES "User"(user_id)
                ON DELETE CASCADE
        )
        """,

        # ── TABLE 3: Training_Data ─────────────────────────────
        """
        CREATE TABLE IF NOT EXISTS Training_Data (
            data_id     SERIAL PRIMARY KEY,
            text_sample TEXT NOT NULL,
            label       VARCHAR(20) NOT NULL,
            source      VARCHAR(50) DEFAULT 'dataset'
        )
        """,

        # ── TABLE 4: AI_Model ──────────────────────────────────
        """
        CREATE TABLE IF NOT EXISTS AI_Model (
            model_id    SERIAL PRIMARY KEY,
            model_name  VARCHAR(50) NOT NULL,
            algorithm   VARCHAR(50) NOT NULL,
            accuracy    FLOAT CHECK (accuracy BETWEEN 0 AND 1),
            trained_on  TIMESTAMPTZ DEFAULT (NOW() AT TIME ZONE 'Asia/Kolkata')
        )
        """,

        # ── TABLE 5: Emotion ───────────────────────────────────
        """
        CREATE TABLE IF NOT EXISTS Emotion (
            emotion_id       SERIAL PRIMARY KEY,
            chat_id          INT NOT NULL,
            model_version    INT NOT NULL,
            emotion_label    VARCHAR(20) NOT NULL,
            confidence_score FLOAT CHECK (confidence_score BETWEEN 0 AND 1),
            timestamp        TIMESTAMPTZ DEFAULT (NOW() AT TIME ZONE 'Asia/Kolkata'),
            FOREIGN KEY (chat_id) REFERENCES Chat(chat_id)
                ON DELETE CASCADE,
            FOREIGN KEY (model_version) REFERENCES AI_Model(model_id)
        )
        """,

        # ── TABLE 6: Risk_Alert ────────────────────────────────
        """
        CREATE TABLE IF NOT EXISTS Risk_Alert (
            alert_id   SERIAL PRIMARY KEY,
            user_id    INT NOT NULL,
            risk_level VARCHAR(10) CHECK (risk_level IN ('Low','Medium','High','Critical')),
            risk_score FLOAT CHECK (risk_score BETWEEN 0 AND 1),
            timestamp  TIMESTAMPTZ DEFAULT (NOW() AT TIME ZONE 'Asia/Kolkata'),
            FOREIGN KEY (user_id) REFERENCES "User"(user_id)
                ON DELETE CASCADE
        )
        """,
    ]

    with db_cursor() as (cur, conn):
        for stmt in ddl_statements:
            cur.execute(stmt)
    return {"status": "success", "message": "All 6 tables created successfully"}


def chapter2_drop_tables():
    """Drop ALL tables including normalization tables (for full reset)."""
    with db_cursor() as (cur, conn):
        # Drop views and functions first
        cur.execute("DROP VIEW IF EXISTS UserEmotionView CASCADE")
        cur.execute("DROP FUNCTION IF EXISTS auto_risk_alert() CASCADE")
        cur.execute("DROP FUNCTION IF EXISTS get_user_dominant_emotion(INT) CASCADE")
        cur.execute("DROP FUNCTION IF EXISTS sync_user_norm_tables() CASCADE")
        cur.execute("DROP FUNCTION IF EXISTS sync_chat_norm_tables() CASCADE")
        cur.execute("DROP FUNCTION IF EXISTS sync_emotion_norm_tables() CASCADE")

        # Drop normalization tables (4NF, 5NF first — no dependencies)
        cur.execute("DROP TABLE IF EXISTS useremotionmodel_5nf CASCADE")
        cur.execute("DROP TABLE IF EXISTS useremotion_4nf CASCADE")
        cur.execute("DROP TABLE IF EXISTS usermodel_4nf CASCADE")
        cur.execute("DROP TABLE IF EXISTS chat_3nf CASCADE")
        cur.execute("DROP TABLE IF EXISTS emotionrisk_3nf CASCADE")
        cur.execute("DROP TABLE IF EXISTS chat_2nf CASCADE")
        cur.execute("DROP TABLE IF EXISTS model_2nf CASCADE")
        cur.execute("DROP TABLE IF EXISTS user_2nf CASCADE")
        cur.execute("DROP TABLE IF EXISTS chat_1nf CASCADE")
        cur.execute("DROP TABLE IF EXISTS unnormalizedchat CASCADE")

        # Drop main tables (order matters — FK constraints)
        cur.execute("DROP TABLE IF EXISTS Risk_Alert CASCADE")
        cur.execute("DROP TABLE IF EXISTS Emotion CASCADE")
        cur.execute("DROP TABLE IF EXISTS Chat CASCADE")
        cur.execute("DROP TABLE IF EXISTS Training_Data CASCADE")
        cur.execute("DROP TABLE IF EXISTS AI_Model CASCADE")
        cur.execute('DROP TABLE IF EXISTS "User" CASCADE')

    return {"status": "success", "message": "All tables, views and functions dropped successfully"}


# ════════════════════════════════════════════════════════════
#  CHAPTER 2 — DML: INSERT SAMPLE DATA
# ════════════════════════════════════════════════════════════

def chapter2_insert_sample_data():
    """
    Chapter 2.4 — DML Commands: Insert initial sample data
    into all 6 tables.
    """
    with db_cursor() as (cur, conn):
        # Users
        cur.execute("""
            INSERT INTO "User" (user_name) VALUES
            ('Aarush'), ('Rennie'), ('Duaa'), ('Demo_User')
            ON CONFLICT DO NOTHING
        """)

        # AI Model
        cur.execute("""
            INSERT INTO AI_Model (model_name, algorithm, accuracy) VALUES
            ('EmotionClassifier_v1', 'Naive Bayes',           0.86),
            ('EmotionClassifier_v2', 'Logistic Regression',   0.91),
            ('EmotionClassifier_v3', 'Groq Llama3',           0.95)
            ON CONFLICT DO NOTHING
        """)

        # Training Data
        cur.execute("""
            INSERT INTO Training_Data (text_sample, label, source) VALUES
            ('I feel sad and empty',             'sad',       'dataset'),
            ('I feel very anxious',              'anxious',   'dataset'),
            ('I am stressed about exams',        'stressed',  'dataset'),
            ('I feel happy today',               'happy',     'dataset'),
            ('I feel so lonely',                 'lonely',    'dataset'),
            ('I want to die',                    'suicidal',  'crisis_dataset'),
            ('Everything is hopeless',           'hopeless',  'dataset'),
            ('I am tired and exhausted',         'tired',     'dataset'),
            ('Feeling calm and relaxed',         'calm',      'dataset'),
            ('I am overwhelmed with pressure',   'stressed',  'dataset')
            ON CONFLICT DO NOTHING
        """)

    return {"status": "success", "message": "Sample data inserted"}


# ════════════════════════════════════════════════════════════
#  CHAPTER 3.1 — CONSTRAINTS, AGGREGATE FUNCTIONS, SETS
# ════════════════════════════════════════════════════════════

def chapter3_add_constraints():
    """
    Chapter 3.1 — Add CHECK constraint on confidence_score.
    (Already added during CREATE TABLE, this shows ALTER TABLE version)
    """
    with db_cursor() as (cur, conn):
        # Drop if exists first, then re-add to demonstrate
        cur.execute("""
            ALTER TABLE Emotion
            DROP CONSTRAINT IF EXISTS chk_confidence
        """)
        cur.execute("""
            ALTER TABLE Emotion
            ADD CONSTRAINT chk_confidence
            CHECK (confidence_score BETWEEN 0 AND 1)
        """)
    return {"status": "success", "message": "Constraint chk_confidence added to Emotion table"}


def chapter3_aggregate_functions():
    """
    Chapter 3.1 — Aggregate function queries:
    AVG, COUNT, MAX, MIN, SUM
    """
    results = {}
    with db_cursor(commit=False) as (cur, conn):
        # Q1: Average confidence score
        cur.execute("SELECT ROUND(AVG(confidence_score)::numeric, 4) AS avg_confidence FROM Emotion")
        results["avg_confidence"] = dict(cur.fetchone() or {})

        # Q2: Count of emotions per label
        cur.execute("""
            SELECT emotion_label, COUNT(*) as count
            FROM Emotion
            GROUP BY emotion_label
            ORDER BY count DESC
        """)
        results["emotion_counts"] = [dict(r) for r in cur.fetchall()]

        # Q3: Max risk score
        cur.execute("SELECT MAX(risk_score) AS max_risk FROM Risk_Alert")
        results["max_risk"] = dict(cur.fetchone() or {})

        # Q4: Count of messages per user
        cur.execute("""
            SELECT u.user_name, COUNT(c.chat_id) AS message_count
            FROM "User" u
            LEFT JOIN Chat c ON u.user_id = c.user_id
            GROUP BY u.user_name
            ORDER BY message_count DESC
        """)
        results["messages_per_user"] = [dict(r) for r in cur.fetchall()]

        # Q5: Model accuracy stats
        cur.execute("""
            SELECT
                MIN(accuracy) AS min_acc,
                MAX(accuracy) AS max_acc,
                ROUND(AVG(accuracy)::numeric, 3) AS avg_acc
            FROM AI_Model
        """)
        results["model_accuracy_stats"] = dict(cur.fetchone() or {})

    return results


def chapter3_set_operations():
    """
    Chapter 3.1 — Set operations: UNION, INTERSECT, EXCEPT
    """
    results = {}
    with db_cursor(commit=False) as (cur, conn):
        # INTERSECT: Users who have both chats AND risk alerts
        cur.execute("""
            SELECT user_id FROM Chat
            INTERSECT
            SELECT user_id FROM Risk_Alert
        """)
        results["intersect_chat_and_alert"] = [dict(r) for r in cur.fetchall()]

        # UNION: All user_ids from chat or risk_alert
        cur.execute("""
            SELECT user_id FROM Chat
            UNION
            SELECT user_id FROM Risk_Alert
        """)
        results["union_chat_or_alert"] = [dict(r) for r in cur.fetchall()]

        # EXCEPT: Users with chats but NO risk alerts
        cur.execute("""
            SELECT user_id FROM Chat
            EXCEPT
            SELECT user_id FROM Risk_Alert
        """)
        results["except_chat_not_alert"] = [dict(r) for r in cur.fetchall()]

    return results


# ════════════════════════════════════════════════════════════
#  CHAPTER 3.2 — SUBQUERIES, JOINS, VIEWS
# ════════════════════════════════════════════════════════════

def chapter3_subqueries():
    """Chapter 3.2 — Subquery examples"""
    results = {}
    with db_cursor(commit=False) as (cur, conn):
        # Q1: Users with high-risk alerts (IN subquery)
        cur.execute("""
            SELECT user_id, user_name FROM "User"
            WHERE user_id IN (
                SELECT user_id FROM Risk_Alert WHERE risk_level = 'High'
            )
        """)
        results["high_risk_users"] = [dict(r) for r in cur.fetchall()]

        # Q2: Chats with above-average confidence emotions (correlated)
        cur.execute("""
            SELECT c.message, e.emotion_label, e.confidence_score
            FROM Chat c
            JOIN Emotion e ON c.chat_id = e.chat_id
            WHERE e.confidence_score > (
                SELECT AVG(confidence_score) FROM Emotion
            )
        """)
        results["above_avg_confidence"] = [dict(r) for r in cur.fetchall()]

        # Q3: Users who have never triggered a risk alert (NOT EXISTS)
        cur.execute("""
            SELECT user_id, user_name FROM "User" u
            WHERE NOT EXISTS (
                SELECT 1 FROM Risk_Alert ra WHERE ra.user_id = u.user_id
            )
        """)
        results["safe_users"] = [dict(r) for r in cur.fetchall()]

    return results


def chapter3_joins():
    """Chapter 3.2 — JOIN examples (INNER, LEFT, RIGHT, FULL)"""
    results = {}
    with db_cursor(commit=False) as (cur, conn):
        # INNER JOIN: chat messages with emotions and model names
        cur.execute("""
            SELECT c.message, e.emotion_label, e.confidence_score, a.model_name
            FROM Chat c
            JOIN Emotion e ON c.chat_id = e.chat_id
            JOIN AI_Model a ON e.model_version = a.model_id
        """)
        results["inner_join"] = [dict(r) for r in cur.fetchall()]

        # LEFT JOIN: All users and their risk alerts (including those with none)
        cur.execute("""
            SELECT u.user_name, ra.risk_level, ra.risk_score
            FROM "User" u
            LEFT JOIN Risk_Alert ra ON u.user_id = ra.user_id
        """)
        results["left_join"] = [dict(r) for r in cur.fetchall()]

        # 3-table JOIN: Full conversation thread
        cur.execute("""
            SELECT u.user_name, c.message, e.emotion_label,
                   e.confidence_score, a.model_name
            FROM "User" u
            JOIN Chat c ON u.user_id = c.user_id
            JOIN Emotion e ON c.chat_id = e.chat_id
            JOIN AI_Model a ON e.model_version = a.model_id
            ORDER BY c.timestamp DESC
            LIMIT 20
        """)
        results["three_table_join"] = [dict(r) for r in cur.fetchall()]

    return results


def chapter3_create_view():
    """Chapter 3.2 — Create UserEmotionView"""
    with db_cursor() as (cur, conn):
        cur.execute("DROP VIEW IF EXISTS UserEmotionView")
        cur.execute("""
            CREATE VIEW UserEmotionView AS
            SELECT
                u.user_name,
                c.message,
                e.emotion_label,
                e.confidence_score,
                c.timestamp
            FROM "User" u
            JOIN Chat c ON u.user_id = c.user_id
            JOIN Emotion e ON c.chat_id = e.chat_id
        """)
    return {"status": "success", "message": "UserEmotionView created"}


def chapter3_query_view():
    """Chapter 3.2 — Query the view"""
    with db_cursor(commit=False) as (cur, conn):
        cur.execute("SELECT * FROM UserEmotionView ORDER BY timestamp DESC LIMIT 20")
        return [dict(r) for r in cur.fetchall()]


# ════════════════════════════════════════════════════════════
#  CHAPTER 3.3 — TRIGGERS, FUNCTIONS, CURSORS
# ════════════════════════════════════════════════════════════

def chapter3_create_trigger():
    """
    Chapter 3.3 — Trigger: Auto-insert Risk_Alert when
    a 'sad' or 'suicidal' emotion with high confidence is detected.
    PostgreSQL uses PL/pgSQL (not MySQL DELIMITER syntax).
    """
    with db_cursor() as (cur, conn):
        # First create the trigger function
        cur.execute("""
            CREATE OR REPLACE FUNCTION auto_risk_alert()
            RETURNS TRIGGER AS $$
            DECLARE
                v_user_id INT;
                v_risk_level VARCHAR(10);
            BEGIN
                -- Only fire for high-confidence negative emotions
                IF NEW.emotion_label IN ('sad', 'suicidal', 'depressed', 'hopeless')
                   AND NEW.confidence_score > 0.85 THEN

                    -- Get the user_id from the chat
                    SELECT user_id INTO v_user_id
                    FROM Chat WHERE chat_id = NEW.chat_id;

                    -- Set risk level based on emotion
                    IF NEW.emotion_label = 'suicidal' THEN
                        v_risk_level := 'Critical';
                    ELSIF NEW.confidence_score > 0.90 THEN
                        v_risk_level := 'High';
                    ELSE
                        v_risk_level := 'Medium';
                    END IF;

                    -- Insert the risk alert
                    INSERT INTO Risk_Alert (user_id, risk_level, risk_score, timestamp)
                    VALUES (v_user_id, v_risk_level, NEW.confidence_score,
                            NOW() AT TIME ZONE 'Asia/Kolkata');

                END IF;
                RETURN NEW;
            END;
            $$ LANGUAGE plpgsql;
        """)

        # Then create the trigger
        cur.execute("""
            DROP TRIGGER IF EXISTS risk_trigger ON Emotion
        """)
        cur.execute("""
            CREATE TRIGGER risk_trigger
            AFTER INSERT ON Emotion
            FOR EACH ROW
            EXECUTE FUNCTION auto_risk_alert()
        """)

    return {"status": "success", "message": "Trigger risk_trigger created on Emotion table"}


def chapter3_create_function():
    """
    Chapter 3.3 — Stored Function:
    Returns the dominant emotion for a given user.
    """
    with db_cursor() as (cur, conn):
        cur.execute("""
            CREATE OR REPLACE FUNCTION get_user_dominant_emotion(p_user_id INT)
            RETURNS VARCHAR AS $$
            DECLARE
                v_emotion VARCHAR(20);
            BEGIN
                SELECT e.emotion_label INTO v_emotion
                FROM Emotion e
                JOIN Chat c ON e.chat_id = c.chat_id
                WHERE c.user_id = p_user_id
                GROUP BY e.emotion_label
                ORDER BY COUNT(*) DESC
                LIMIT 1;

                RETURN COALESCE(v_emotion, 'neutral');
            END;
            $$ LANGUAGE plpgsql;
        """)
    return {"status": "success", "message": "Function get_user_dominant_emotion created"}


def chapter3_use_cursor():
    """
    Chapter 3.3 — Cursor: Iterate through all emotion records
    using a PL/pgSQL cursor and return results.
    PostgreSQL cursors work inside functions/DO blocks.
    """
    with db_cursor() as (cur, conn):
        cur.execute("""
            DO $$
            DECLARE
                emotion_rec RECORD;
                cur CURSOR FOR
                    SELECT emotion_id, emotion_label, confidence_score
                    FROM Emotion
                    ORDER BY emotion_id;
                result_text TEXT := '';
            BEGIN
                OPEN cur;
                LOOP
                    FETCH cur INTO emotion_rec;
                    EXIT WHEN NOT FOUND;
                    result_text := result_text ||
                        emotion_rec.emotion_id || ': ' ||
                        emotion_rec.emotion_label || ' (' ||
                        emotion_rec.confidence_score || ')' || E'\\n';
                END LOOP;
                CLOSE cur;
                RAISE NOTICE '%', result_text;
            END;
            $$;
        """)

    # Also return the data as a query result
    with db_cursor(commit=False) as (cur, conn):
        cur.execute("""
            SELECT emotion_id, emotion_label, confidence_score, timestamp
            FROM Emotion ORDER BY emotion_id
        """)
        return {
            "status": "success",
            "message": "Cursor iterated through all emotion records",
            "records": [dict(r) for r in cur.fetchall()]
        }


# ════════════════════════════════════════════════════════════
#  CHAPTER 4 — NORMALIZATION (1NF → 5NF)
# ════════════════════════════════════════════════════════════

def chapter4_normalization_demo():
    """
    Chapter 4 — Create unnormalized tables and progressively
    normalize them to show 1NF, 2NF, 3NF, BCNF, 4NF, 5NF.
    """
    with db_cursor() as (cur, conn):

        # ── UNNORMALIZED (0NF) ─────────────────────────────────
        cur.execute("DROP TABLE IF EXISTS UnnormalizedChat CASCADE")
        cur.execute("""
            CREATE TABLE UnnormalizedChat (
                chat_id    INT,
                user_id    INT,
                user_name  VARCHAR(50),
                messages   TEXT,
                emotions   TEXT,
                risk_level VARCHAR(10),
                model_name VARCHAR(50),
                accuracy   FLOAT
            )
        """)
        # No sample data — click "Normalize Tables" button to populate from real chats

        # ── 1NF ────────────────────────────────────────────────
        cur.execute("DROP TABLE IF EXISTS Chat_1NF CASCADE")
        cur.execute("""
            CREATE TABLE Chat_1NF (
                id         SERIAL PRIMARY KEY,
                chat_id    INT UNIQUE,
                user_id    INT,
                user_name  VARCHAR(50),
                message    TEXT,
                emotion    VARCHAR(20),
                risk_level VARCHAR(10),
                model_name VARCHAR(50),
                accuracy   FLOAT
            )
        """)

        # ── 2NF ────────────────────────────────────────────────
        cur.execute("DROP TABLE IF EXISTS User_2NF CASCADE")
        cur.execute("""
            CREATE TABLE User_2NF (
                user_id   INT PRIMARY KEY,
                user_name VARCHAR(50)
            )
        """)

        cur.execute("DROP TABLE IF EXISTS Model_2NF CASCADE")
        cur.execute("""
            CREATE TABLE Model_2NF (
                model_name VARCHAR(50) PRIMARY KEY,
                accuracy   FLOAT
            )
        """)

        cur.execute("DROP TABLE IF EXISTS Chat_2NF CASCADE")
        cur.execute("""
            CREATE TABLE Chat_2NF (
                id         SERIAL PRIMARY KEY,
                chat_id    INT UNIQUE,
                user_id    INT,
                message    TEXT,
                emotion    VARCHAR(20),
                risk_level VARCHAR(10),
                model_name VARCHAR(50)
            )
        """)

        # ── 3NF ────────────────────────────────────────────────
        cur.execute("DROP TABLE IF EXISTS EmotionRisk_3NF CASCADE")
        cur.execute("""
            CREATE TABLE EmotionRisk_3NF (
                emotion    VARCHAR(20) PRIMARY KEY,
                risk_level VARCHAR(10)
            )
        """)
        # Reference data — required by sync trigger to map emotion → risk_level
        cur.execute("""
            INSERT INTO EmotionRisk_3NF VALUES
            ('suicidal','Critical'),('depressed','High'),
            ('sad','High'),        ('hopeless','High'),
            ('anxious','Medium'),  ('stressed','Medium'),
            ('lonely','Medium'),   ('tired','Low'),
            ('neutral','Low'),     ('happy','Low'),
            ('calm','Low'),        ('joyful','Low'),
            ('unknown','Low'),     ('detecting...','Low')
        """)

        cur.execute("DROP TABLE IF EXISTS Chat_3NF CASCADE")
        cur.execute("""
            CREATE TABLE Chat_3NF (
                id         SERIAL PRIMARY KEY,
                chat_id    INT UNIQUE,
                user_id    INT,
                message    TEXT,
                emotion    VARCHAR(20),
                model_name VARCHAR(50)
            )
        """)

        # ── 4NF ────────────────────────────────────────────────
        cur.execute("DROP TABLE IF EXISTS UserEmotion_4NF CASCADE")
        cur.execute("""
            CREATE TABLE UserEmotion_4NF (
                user_id INT,
                emotion VARCHAR(20),
                PRIMARY KEY (user_id, emotion)
            )
        """)

        cur.execute("DROP TABLE IF EXISTS UserModel_4NF CASCADE")
        cur.execute("""
            CREATE TABLE UserModel_4NF (
                user_id    INT,
                model_name VARCHAR(50),
                PRIMARY KEY (user_id, model_name)
            )
        """)

        # ── 5NF ────────────────────────────────────────────────
        cur.execute("DROP TABLE IF EXISTS UserEmotionModel_5NF CASCADE")
        cur.execute("""
            CREATE TABLE UserEmotionModel_5NF (
                user_id    INT,
                emotion    VARCHAR(20),
                model_name VARCHAR(50),
                PRIMARY KEY (user_id, emotion, model_name)
            )
        """)

    return {"status": "success", "message": "All normalization tables created (0NF → 5NF)"}


def chapter4_create_sync_triggers():
    """
    Create triggers that keep all normalization tables in sync
    with live chatbot data. Uses EXCEPTION blocks so a failure
    in one table never kills the main insert.
    """
    with db_cursor() as (cur, conn):

        # ── Sync User → user_2nf ───────────────────────────────
        cur.execute("""
            CREATE OR REPLACE FUNCTION sync_user_norm_tables()
            RETURNS TRIGGER AS $$
            BEGIN
                INSERT INTO user_2nf (user_id, user_name)
                VALUES (NEW.user_id, NEW.user_name)
                ON CONFLICT (user_id) DO UPDATE SET user_name = EXCLUDED.user_name;
                RETURN NEW;
            EXCEPTION WHEN OTHERS THEN
                RETURN NEW;
            END;
            $$ LANGUAGE plpgsql;
        """)
        cur.execute('DROP TRIGGER IF EXISTS sync_user_norm ON "User"')
        cur.execute("""
            CREATE TRIGGER sync_user_norm
            AFTER INSERT OR UPDATE ON "User"
            FOR EACH ROW EXECUTE FUNCTION sync_user_norm_tables();
        """)

        # ── Sync Chat → all chat norm tables ──────────────────
        cur.execute("""
            CREATE OR REPLACE FUNCTION sync_chat_norm_tables()
            RETURNS TRIGGER AS $$
            DECLARE
                v_user_name VARCHAR(50);
            BEGIN
                -- Only sync user messages, skip bot messages
                IF NEW.sender != 'user' THEN RETURN NEW; END IF;

                -- Get username
                SELECT user_name INTO v_user_name
                FROM "User" WHERE user_id = NEW.user_id;
                v_user_name := COALESCE(v_user_name, 'Unknown');

                -- user_2nf: ensure user exists
                BEGIN
                    INSERT INTO user_2nf (user_id, user_name)
                    VALUES (NEW.user_id, v_user_name)
                    ON CONFLICT (user_id) DO UPDATE SET user_name = EXCLUDED.user_name;
                EXCEPTION WHEN OTHERS THEN NULL; END;

                -- unnormalizedchat: include chat_id so emotion can be updated later
                BEGIN
                    INSERT INTO unnormalizedchat
                        (chat_id, user_id, user_name, messages, emotions, model_name, accuracy)
                    VALUES (NEW.chat_id, NEW.user_id, v_user_name, NEW.message, 'detecting...', 'EmotionClassifier', 0.86);
                EXCEPTION WHEN OTHERS THEN NULL; END;

                -- chat_1nf: DO UPDATE so real data overwrites demo rows if chat_id clashes
                BEGIN
                    INSERT INTO chat_1nf
                        (chat_id, user_id, user_name, message, emotion, risk_level, model_name, accuracy)
                    VALUES (NEW.chat_id, NEW.user_id, v_user_name, NEW.message,
                            'detecting...', 'Low', 'EmotionClassifier', 0.86)
                    ON CONFLICT (chat_id) DO UPDATE
                        SET user_id   = EXCLUDED.user_id,
                            user_name = EXCLUDED.user_name,
                            message   = EXCLUDED.message;
                EXCEPTION WHEN OTHERS THEN NULL; END;

                -- chat_2nf: DO UPDATE so real data overwrites demo rows if chat_id clashes
                BEGIN
                    INSERT INTO chat_2nf
                        (chat_id, user_id, message, emotion, risk_level, model_name)
                    VALUES (NEW.chat_id, NEW.user_id, NEW.message,
                            'detecting...', 'Low', 'EmotionClassifier')
                    ON CONFLICT (chat_id) DO UPDATE
                        SET user_id = EXCLUDED.user_id,
                            message = EXCLUDED.message;
                EXCEPTION WHEN OTHERS THEN NULL; END;

                -- chat_3nf: DO UPDATE so real data overwrites demo rows if chat_id clashes
                BEGIN
                    INSERT INTO chat_3nf
                        (chat_id, user_id, message, emotion, model_name)
                    VALUES (NEW.chat_id, NEW.user_id, NEW.message,
                            'detecting...', 'EmotionClassifier')
                    ON CONFLICT (chat_id) DO UPDATE
                        SET user_id = EXCLUDED.user_id,
                            message = EXCLUDED.message;
                EXCEPTION WHEN OTHERS THEN NULL; END;

                RETURN NEW;
            END;
            $$ LANGUAGE plpgsql;
        """)
        cur.execute("DROP TRIGGER IF EXISTS sync_chat_norm ON Chat")
        cur.execute("""
            CREATE TRIGGER sync_chat_norm
            AFTER INSERT ON Chat
            FOR EACH ROW EXECUTE FUNCTION sync_chat_norm_tables();
        """)

        # ── Sync Emotion → UPSERT into all norm tables (self-sufficient)
        cur.execute("""
            CREATE OR REPLACE FUNCTION sync_emotion_norm_tables()
            RETURNS TRIGGER AS $$
            DECLARE
                v_user_id   INT;
                v_user_name VARCHAR(50);
                v_message   TEXT;
                v_risk      VARCHAR(10);
            BEGIN
                -- Fetch full chat + user context (needed for UPSERT, not just UPDATE)
                SELECT c.user_id, COALESCE(u.user_name, 'Unknown'), c.message
                INTO v_user_id, v_user_name, v_message
                FROM Chat c
                LEFT JOIN "User" u ON c.user_id = u.user_id
                WHERE c.chat_id = NEW.chat_id;

                -- If no chat found, nothing to do
                IF v_user_id IS NULL THEN RETURN NEW; END IF;

                v_risk := CASE NEW.emotion_label
                    WHEN 'suicidal'  THEN 'Critical'
                    WHEN 'depressed' THEN 'High'
                    WHEN 'hopeless'  THEN 'High'
                    WHEN 'sad'       THEN 'High'
                    WHEN 'anxious'   THEN 'Medium'
                    WHEN 'stressed'  THEN 'Medium'
                    WHEN 'lonely'    THEN 'Medium'
                    WHEN 'tired'     THEN 'Low'
                    ELSE 'Low'
                END;

                -- emotionrisk_3nf: must exist before chat_3nf references it
                BEGIN
                    INSERT INTO emotionrisk_3nf (emotion, risk_level)
                    VALUES (NEW.emotion_label, v_risk)
                    ON CONFLICT (emotion) DO NOTHING;
                EXCEPTION WHEN OTHERS THEN NULL; END;

                -- unnormalizedchat: UPDATE if row exists, INSERT if not
                BEGIN
                    UPDATE unnormalizedchat
                    SET emotions = NEW.emotion_label, risk_level = v_risk
                    WHERE chat_id = NEW.chat_id;

                    IF NOT FOUND THEN
                        INSERT INTO unnormalizedchat
                            (chat_id, user_id, user_name, messages, emotions, risk_level, model_name, accuracy)
                        VALUES (NEW.chat_id, v_user_id, v_user_name, v_message,
                                NEW.emotion_label, v_risk, 'EmotionClassifier', 0.86);
                    END IF;
                EXCEPTION WHEN OTHERS THEN NULL; END;

                -- chat_1nf: full UPSERT — creates row if missing, updates emotion if exists
                BEGIN
                    INSERT INTO chat_1nf
                        (chat_id, user_id, user_name, message, emotion, risk_level, model_name, accuracy)
                    VALUES (NEW.chat_id, v_user_id, v_user_name, v_message,
                            NEW.emotion_label, v_risk, 'EmotionClassifier', 0.86)
                    ON CONFLICT (chat_id) DO UPDATE
                        SET emotion    = EXCLUDED.emotion,
                            risk_level = EXCLUDED.risk_level,
                            user_name  = EXCLUDED.user_name,
                            message    = EXCLUDED.message;
                EXCEPTION WHEN OTHERS THEN NULL; END;

                -- chat_2nf: full UPSERT
                BEGIN
                    INSERT INTO chat_2nf
                        (chat_id, user_id, message, emotion, risk_level, model_name)
                    VALUES (NEW.chat_id, v_user_id, v_message,
                            NEW.emotion_label, v_risk, 'EmotionClassifier')
                    ON CONFLICT (chat_id) DO UPDATE
                        SET emotion    = EXCLUDED.emotion,
                            risk_level = EXCLUDED.risk_level,
                            message    = EXCLUDED.message;
                EXCEPTION WHEN OTHERS THEN NULL; END;

                -- chat_3nf: full UPSERT
                BEGIN
                    INSERT INTO chat_3nf
                        (chat_id, user_id, message, emotion, model_name)
                    VALUES (NEW.chat_id, v_user_id, v_message,
                            NEW.emotion_label, 'EmotionClassifier')
                    ON CONFLICT (chat_id) DO UPDATE
                        SET emotion  = EXCLUDED.emotion,
                            message  = EXCLUDED.message;
                EXCEPTION WHEN OTHERS THEN NULL; END;

                -- 4NF: user → emotion and user → model (independent multi-valued deps)
                BEGIN
                    INSERT INTO useremotion_4nf (user_id, emotion)
                    VALUES (v_user_id, NEW.emotion_label)
                    ON CONFLICT DO NOTHING;
                EXCEPTION WHEN OTHERS THEN NULL; END;

                BEGIN
                    INSERT INTO usermodel_4nf (user_id, model_name)
                    VALUES (v_user_id, 'EmotionClassifier')
                    ON CONFLICT DO NOTHING;
                EXCEPTION WHEN OTHERS THEN NULL; END;

                -- 5NF: ternary decomposition
                BEGIN
                    INSERT INTO useremotionmodel_5nf (user_id, emotion, model_name)
                    VALUES (v_user_id, NEW.emotion_label, 'EmotionClassifier')
                    ON CONFLICT DO NOTHING;
                EXCEPTION WHEN OTHERS THEN NULL; END;

                RETURN NEW;
            END;
            $$ LANGUAGE plpgsql;
        """)
        cur.execute("DROP TRIGGER IF EXISTS sync_emotion_norm ON Emotion")
        cur.execute("""
            CREATE TRIGGER sync_emotion_norm
            AFTER INSERT ON Emotion
            FOR EACH ROW EXECUTE FUNCTION sync_emotion_norm_tables();
        """)

    return {"status": "success", "message": "Normalization sync triggers created"}


def chapter4_backfill_normalization():
    """
    Backfill all normalization tables from existing Chat + Emotion data.
    Run this if norm tables are out of sync (e.g. data was inserted before triggers existed).
    """
    with db_cursor() as (cur, conn):

        # ── user_2nf: sync all users ───────────────────────────
        cur.execute("""
            INSERT INTO user_2nf (user_id, user_name)
            SELECT user_id, user_name FROM "User"
            ON CONFLICT (user_id) DO UPDATE SET user_name = EXCLUDED.user_name
        """)

        # ── emotionrisk_3nf: MUST be populated FIRST (chat_3nf FK → this table) ──
        cur.execute("""
            INSERT INTO emotionrisk_3nf (emotion, risk_level)
            SELECT DISTINCT
                e.emotion_label,
                CASE e.emotion_label
                    WHEN 'suicidal'  THEN 'Critical'
                    WHEN 'depressed' THEN 'High'
                    WHEN 'sad'       THEN 'High'
                    WHEN 'hopeless'  THEN 'High'
                    WHEN 'anxious'   THEN 'Medium'
                    WHEN 'stressed'  THEN 'Medium'
                    WHEN 'lonely'    THEN 'Medium'
                    ELSE 'Low'
                END
            FROM Emotion e
            ON CONFLICT (emotion) DO NOTHING
        """)

        # ── Sync all user messages into norm chat tables ───────
        cur.execute("""
            INSERT INTO unnormalizedchat (chat_id, user_id, user_name, messages, emotions, model_name, accuracy)
            SELECT c.chat_id,
                   c.user_id, COALESCE(u.user_name,'Unknown'),
                   c.message,
                   COALESCE(e.emotion_label, 'unknown'),
                   'EmotionClassifier', 0.86
            FROM Chat c
            LEFT JOIN "User" u  ON c.user_id  = u.user_id
            LEFT JOIN Emotion e ON c.chat_id  = e.chat_id
            WHERE c.sender = 'user'
            ON CONFLICT DO NOTHING
        """)

        cur.execute("""
            INSERT INTO chat_1nf (chat_id, user_id, user_name, message, emotion, risk_level, model_name, accuracy)
            SELECT
                c.chat_id, c.user_id,
                COALESCE(u.user_name,'Unknown'),
                c.message,
                COALESCE(e.emotion_label,'unknown'),
                COALESCE(
                    CASE e.emotion_label
                        WHEN 'suicidal'  THEN 'Critical'
                        WHEN 'depressed' THEN 'High'
                        WHEN 'sad'       THEN 'High'
                        WHEN 'hopeless'  THEN 'High'
                        WHEN 'anxious'   THEN 'Medium'
                        WHEN 'stressed'  THEN 'Medium'
                        WHEN 'lonely'    THEN 'Medium'
                        ELSE 'Low'
                    END, 'Low'),
                'EmotionClassifier', 0.86
            FROM Chat c
            LEFT JOIN "User" u  ON c.user_id = u.user_id
            LEFT JOIN Emotion e ON c.chat_id = e.chat_id
            WHERE c.sender = 'user'
            ON CONFLICT (chat_id) DO UPDATE
                SET emotion    = EXCLUDED.emotion,
                    risk_level = EXCLUDED.risk_level,
                    user_name  = EXCLUDED.user_name
        """)

        cur.execute("""
            INSERT INTO chat_2nf (chat_id, user_id, message, emotion, risk_level, model_name)
            SELECT
                c.chat_id, c.user_id, c.message,
                COALESCE(e.emotion_label,'unknown'),
                COALESCE(
                    CASE e.emotion_label
                        WHEN 'suicidal'  THEN 'Critical'
                        WHEN 'depressed' THEN 'High'
                        WHEN 'sad'       THEN 'High'
                        WHEN 'hopeless'  THEN 'High'
                        WHEN 'anxious'   THEN 'Medium'
                        WHEN 'stressed'  THEN 'Medium'
                        WHEN 'lonely'    THEN 'Medium'
                        ELSE 'Low'
                    END, 'Low'),
                'EmotionClassifier'
            FROM Chat c
            LEFT JOIN Emotion e ON c.chat_id = e.chat_id
            WHERE c.sender = 'user'
            ON CONFLICT (chat_id) DO UPDATE
                SET emotion    = EXCLUDED.emotion,
                    risk_level = EXCLUDED.risk_level
        """)

        cur.execute("""
            INSERT INTO chat_3nf (chat_id, user_id, message, emotion, model_name)
            SELECT c.chat_id, c.user_id, c.message,
                   COALESCE(e.emotion_label,'unknown'),
                   'EmotionClassifier'
            FROM Chat c
            LEFT JOIN Emotion e ON c.chat_id = e.chat_id
            WHERE c.sender = 'user'
            ON CONFLICT (chat_id) DO UPDATE
                SET emotion = EXCLUDED.emotion
        """)

        # ── 4NF + 5NF ─────────────────────────────────────────
        cur.execute("""
            INSERT INTO useremotion_4nf (user_id, emotion)
            SELECT DISTINCT c.user_id, e.emotion_label
            FROM Emotion e JOIN Chat c ON e.chat_id = c.chat_id
            ON CONFLICT DO NOTHING
        """)

        cur.execute("""
            INSERT INTO usermodel_4nf (user_id, model_name)
            SELECT DISTINCT c.user_id, 'EmotionClassifier'
            FROM Chat c WHERE c.sender = 'user'
            ON CONFLICT DO NOTHING
        """)

        cur.execute("""
            INSERT INTO useremotionmodel_5nf (user_id, emotion, model_name)
            SELECT DISTINCT c.user_id, e.emotion_label, 'EmotionClassifier'
            FROM Emotion e JOIN Chat c ON e.chat_id = c.chat_id
            ON CONFLICT DO NOTHING
        """)

        # Count what was synced
        cur.execute("SELECT COUNT(*) AS n FROM chat_1nf")
        c1 = cur.fetchone()["n"]
        cur.execute("SELECT COUNT(*) AS n FROM chat_3nf")
        c3 = cur.fetchone()["n"]
        cur.execute("SELECT COUNT(*) AS n FROM useremotionmodel_5nf")
        c5 = cur.fetchone()["n"]

    return {
        "status": "success",
        "message": f"Backfill complete — chat_1nf: {c1} rows, chat_3nf: {c3} rows, 5NF: {c5} rows"
    }


def chapter4_get_normalization_data():
    """Return all normalization table data for display."""
    tables = ["unnormalizedchat", "chat_1nf", "user_2nf", "model_2nf",
              "chat_2nf", "emotionrisk_3nf", "chat_3nf",
              "useremotion_4nf", "usermodel_4nf", "useremotionmodel_5nf"]
    display_keys = {
        "unnormalizedchat":    "UnnormalizedChat",
        "chat_1nf":            "Chat_1NF",
        "user_2nf":            "User_2NF",
        "model_2nf":           "Model_2NF",
        "chat_2nf":            "Chat_2NF",
        "emotionrisk_3nf":     "EmotionRisk_3NF",
        "chat_3nf":            "Chat_3NF",
        "useremotion_4nf":     "UserEmotion_4NF",
        "usermodel_4nf":       "UserModel_4NF",
        "useremotionmodel_5nf":"UserEmotionModel_5NF",
    }
    results = {}
    # Use a separate connection per table so one error doesn't abort the rest
    for table in tables:
        display_key = display_keys[table]
        conn = None
        try:
            conn = get_connection()
            conn.autocommit = True   # each query is independent
            cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
            cur.execute(f"SELECT * FROM {table} LIMIT 20")
            results[display_key] = [dict(r) for r in cur.fetchall()]
        except Exception as e:
            print(f"[DB] Chapter 4 — {table}: {e}")
            results[display_key] = []
        finally:
            if conn:
                try: conn.close()
                except: pass
    return results


# ════════════════════════════════════════════════════════════
#  CHAPTER 5 — TRANSACTIONS & CONCURRENCY CONTROL
# ════════════════════════════════════════════════════════════

def chapter5_transaction_demo():
    """
    Chapter 5 — Demonstrates SAVEPOINT, COMMIT, ROLLBACK.
    Transaction: Register new user + insert chat + detect emotion.
    """
    log = []
    conn = get_connection()
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

        # ── Transaction 1: New user + chat ─────────────────────
        log.append("START TRANSACTION 1: Register user + insert chat")

        # Insert (or fetch) the user and COMMIT immediately so it survives any later rollback
        cur.execute("""
            INSERT INTO "User" (user_name)
            VALUES ('Transaction_User')
            ON CONFLICT DO NOTHING
            RETURNING user_id, user_name
        """)
        row = cur.fetchone()
        if row:
            user = dict(row)
            conn.commit()   # ← commit user NOW so rollback below won't lose it
            log.append(f"  INSERTED User: {user}")
        else:
            conn.rollback()   # clear any pending state
            cur.execute('SELECT user_id, user_name FROM "User" WHERE user_name = %s', ('Transaction_User',))
            user = dict(cur.fetchone())
            log.append(f"  User already exists, fetched: {user}")

        # Begin the savepoint block for chat + emotion
        cur.execute("SAVEPOINT after_user_insert")
        log.append("  SAVEPOINT after_user_insert created")

        cur.execute("""
            INSERT INTO Chat (user_id, message, sender)
            VALUES (%s, 'I feel very anxious today', 'user')
            RETURNING chat_id
        """, (user["user_id"],))
        chat = dict(cur.fetchone())
        log.append(f"  INSERTED Chat: {chat}")

        # Simulate error — insert emotion with invalid confidence score (1.5 violates CHECK 0–1)
        try:
            cur.execute("""
                INSERT INTO Emotion (chat_id, model_version, emotion_label, confidence_score)
                VALUES (%s, 1, 'anxious', 1.5)
            """, (chat["chat_id"],))
        except psycopg2.Error as e:
            log.append(f"  ERROR caught: confidence_score=1.5 violates CHECK (0 to 1)")
            # ROLLBACK TO SAVEPOINT: rolls back to where savepoint was set.
            # Chat insert is undone. Transaction stays ALIVE (unlike full conn.rollback()).
            # User is safe — it was committed before the savepoint.
            cur.execute("ROLLBACK TO SAVEPOINT after_user_insert")
            log.append("  ROLLBACK TO SAVEPOINT after_user_insert")
            log.append("  -> Chat row undone. Transaction still alive. User preserved.")

        # Re-insert chat (it was rolled back to savepoint) then insert valid emotion
        cur.execute("""
            INSERT INTO Chat (user_id, message, sender)
            VALUES (%s, 'I feel very anxious today', 'user')
            RETURNING chat_id
        """, (user["user_id"],))
        chat = dict(cur.fetchone())
        log.append(f"  Re-inserted Chat after ROLLBACK TO SAVEPOINT: {chat}")

        cur.execute("""
            INSERT INTO Emotion (chat_id, model_version, emotion_label, confidence_score)
            VALUES (%s, 1, 'anxious', 0.87)
        """, (chat["chat_id"],))
        log.append("  INSERTED valid Emotion (confidence=0.87)")

        conn.commit()
        log.append("  COMMIT — Transaction 1 complete")

        # ── Transaction 2: Update model accuracy + rollback ────
        log.append("\nSTART TRANSACTION 2: Update model accuracy")
        cur.execute("UPDATE AI_Model SET accuracy = 0.99 WHERE model_id = 1")
        log.append("  UPDATE AI_Model accuracy to 0.99")
        cur.execute("SAVEPOINT before_rollback")
        cur.execute("UPDATE AI_Model SET accuracy = 0.10 WHERE model_id = 1")
        log.append("  UPDATE AI_Model accuracy to 0.10 (bad value)")
        cur.execute("ROLLBACK TO SAVEPOINT before_rollback")
        log.append("  ROLLBACK TO before_rollback — accuracy restored to 0.99")
        conn.commit()
        log.append("  COMMIT — Transaction 2 complete")

        # ── Transaction 3: Bulk risk score update ──────────────
        log.append("\nSTART TRANSACTION 3: Bulk risk score normalization")
        cur.execute("UPDATE Risk_Alert SET risk_score = LEAST(risk_score, 1.0)")
        log.append("  UPDATE: cap all risk scores to max 1.0")
        conn.commit()
        log.append("  COMMIT — Transaction 3 complete")

        return {"status": "success", "log": log}

    except Exception as e:
        conn.rollback()
        log.append(f"FATAL ERROR — ROLLBACK: {str(e)}")
        return {"status": "error", "log": log, "error": str(e)}
    finally:
        conn.close()


def chapter5_concurrency_demo():
    """
    Chapter 5 — Concurrency control using row-level locking.
    Demonstrates SELECT FOR UPDATE and LOCK TABLE.
    """
    results = {}
    with db_cursor() as (cur, conn):
        # Row-level lock: SELECT FOR UPDATE
        cur.execute("""
            SELECT user_id, user_name FROM "User"
            WHERE user_id = 1
            FOR UPDATE
        """)
        locked_row = cur.fetchone()
        results["row_lock"] = {
            "type": "SELECT FOR UPDATE (row-level lock)",
            "locked_row": dict(locked_row) if locked_row else None,
            "description": "This row is now locked for update. Other transactions cannot modify it until COMMIT."
        }

        # Update within the lock
        cur.execute("""
            UPDATE "User" SET user_name = 'Aarush_Locked'
            WHERE user_id = 1
        """)
        # Commit releases the lock
        conn.commit()
        results["lock_released"] = "Lock released after COMMIT"

        # Restore name
        cur.execute("""
            UPDATE "User" SET user_name = 'Aarush' WHERE user_id = 1
        """)
        conn.commit()

    return results


# ════════════════════════════════════════════════════════════
#  CHATBOT OPERATIONS (Chapter 6 — App Integration)
# ════════════════════════════════════════════════════════════

def user_exists(user_id: int) -> bool:
    """Check if a user_id is still valid in the DB (tables may have been reset)."""
    try:
        with db_cursor(commit=False) as (cur, conn):
            cur.execute('SELECT 1 FROM "User" WHERE user_id = %s', (user_id,))
            return cur.fetchone() is not None
    except Exception:
        return False


def get_or_create_user(username: str) -> int:
    """Get existing user or create new one. Returns user_id."""
    with db_cursor() as (cur, conn):
        cur.execute('SELECT user_id FROM "User" WHERE user_name = %s', (username,))
        row = cur.fetchone()
        if row:
            return row["user_id"]
        cur.execute('INSERT INTO "User" (user_name) VALUES (%s) RETURNING user_id', (username,))
        return cur.fetchone()["user_id"]


def save_chat(user_id: int, message: str, sender: str) -> int:
    """Save a chat message and return chat_id."""
    with db_cursor() as (cur, conn):
        cur.execute("""
            INSERT INTO Chat (user_id, message, sender)
            VALUES (%s, %s, %s) RETURNING chat_id
        """, (user_id, message, sender))
        return cur.fetchone()["chat_id"]


def save_emotion(chat_id: int, model_id: int, emotion: str, confidence: float) -> int:
    """Save detected emotion (triggers auto_risk_alert if needed)."""
    with db_cursor() as (cur, conn):
        cur.execute("""
            INSERT INTO Emotion (chat_id, model_version, emotion_label, confidence_score)
            VALUES (%s, %s, %s, %s) RETURNING emotion_id
        """, (chat_id, model_id, emotion, confidence))
        return cur.fetchone()["emotion_id"]


def get_chat_history(user_id: int, limit: int = 20) -> list:
    """Get recent chat history for a user."""
    with db_cursor(commit=False) as (cur, conn):
        cur.execute("""
            SELECT c.message, c.sender, e.emotion_label, e.confidence_score, c.timestamp
            FROM Chat c
            LEFT JOIN Emotion e ON c.chat_id = e.chat_id
            WHERE c.user_id = %s
            ORDER BY c.timestamp DESC
            LIMIT %s
        """, (user_id, limit))
        return [dict(r) for r in cur.fetchall()]


def get_risk_alerts(user_id: int) -> list:
    """Get risk alerts for a user."""
    with db_cursor(commit=False) as (cur, conn):
        cur.execute("""
            SELECT alert_id, risk_level, risk_score, timestamp
            FROM Risk_Alert WHERE user_id = %s
            ORDER BY timestamp DESC LIMIT 10
        """, (user_id,))
        return [dict(r) for r in cur.fetchall()]


def get_dashboard_stats() -> dict:
    """Get overall stats for the dashboard. Returns zeros if tables don't exist yet."""
    stats = {
        "total_users": 0, "total_messages": 0,
        "total_emotions": 0, "high_risk_alerts": 0,
        "top_emotions": [], "high_risk_users": [],
        "db_ready": False
    }
    def safe_query(query, default=None):
        conn = None
        try:
            conn = get_connection()
            conn.autocommit = True
            cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
            cur.execute(query)
            return cur.fetchall()
        except Exception:
            return default if default is not None else []
        finally:
            if conn:
                try: conn.close()
                except: pass

    r1 = safe_query('SELECT COUNT(*) AS total FROM "User"')
    if r1:
        stats["total_users"]    = r1[0]["total"]
        stats["db_ready"]       = True

    r2 = safe_query("SELECT COUNT(*) AS total FROM Chat WHERE sender = 'user'")
    if r2: stats["total_messages"]   = r2[0]["total"]

    r3 = safe_query("SELECT COUNT(*) AS total FROM Emotion")
    if r3: stats["total_emotions"]   = r3[0]["total"]

    r4 = safe_query("SELECT COUNT(*) AS total FROM Risk_Alert WHERE risk_level IN ('High','Critical')")
    if r4: stats["high_risk_alerts"] = r4[0]["total"]

    r5 = safe_query("""
        SELECT emotion_label, COUNT(*) AS count
        FROM Emotion GROUP BY emotion_label
        ORDER BY count DESC LIMIT 5
    """)
    stats["top_emotions"] = [dict(r) for r in (r5 or [])]

    r6 = safe_query("""
        SELECT u.user_name, COUNT(ra.alert_id) AS alerts
        FROM "User" u
        JOIN Risk_Alert ra ON u.user_id = ra.user_id
        WHERE ra.risk_level IN ('High','Critical')
        GROUP BY u.user_name ORDER BY alerts DESC LIMIT 5
    """)
    stats["high_risk_users"] = [dict(r) for r in (r6 or [])]

    return stats


def get_all_table_data(table: str) -> list:
    """Generic: fetch all rows from any table (for DB viewer)."""
    ALLOWED = ['"User"', 'Chat', 'Emotion', 'Risk_Alert',
               'AI_Model', 'Training_Data', 'UserEmotionView']
    if table not in [t.strip('"') for t in ALLOWED]:
        return []
    tname = f'"{table}"' if table == "User" else table
    with db_cursor(commit=False) as (cur, conn):
        cur.execute(f"SELECT * FROM {tname} ORDER BY 1 DESC LIMIT 50")
        return [dict(r) for r in cur.fetchall()]