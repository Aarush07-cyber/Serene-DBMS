# ============================================================
#  app.py  —  Flask Web Server
#  Routes for chatbot + DB chapter demos
# ============================================================

import os
from flask import Flask, render_template, request, jsonify, session
from config import SECRET_KEY
from agent import detect_emotion, generate_response
import database as db

app = Flask(__name__)
app.secret_key = SECRET_KEY

# ── Session management ───────────────────────────────────────
def get_session_user():
    if "user_id" not in session:
        session["user_id"] = db.get_or_create_user("Guest_User")
        session["history"] = []
    else:
        # Verify the user still exists in DB (tables may have been reset)
        try:
            if not db.user_exists(session["user_id"]):
                username = "Guest_User"
                session["user_id"] = db.get_or_create_user(username)
                session["history"] = []
        except Exception:
            session["user_id"] = db.get_or_create_user("Guest_User")
            session["history"] = []
    return session["user_id"]


# ════════════════════════════════════════════════════════════
#  MAIN PAGES
# ════════════════════════════════════════════════════════════

@app.route("/")
def index():
    return render_template("index.html")


# ════════════════════════════════════════════════════════════
#  CHAT API
# ════════════════════════════════════════════════════════════

@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json()
    msg  = (data.get("message") or "").strip()
    if not msg: return jsonify({"error":"empty"}), 400

    user_id = get_session_user()
    history = session.get("history", [])

    # Save user message to DB
    chat_id = db.save_chat(user_id, msg, "user")

    # Detect emotion
    emotion, confidence = detect_emotion(msg)

    # Save emotion to DB (triggers auto_risk_alert if needed)
    try:
        db.save_emotion(chat_id, 3, emotion, confidence)  # model_id=3 (Groq)
    except Exception as e:
        print(f"[DB] Emotion save error: {e}")

    # Generate response
    response_text, tip = generate_response(emotion, msg, history)

    # Save bot response to DB
    bot_chat_id = db.save_chat(user_id, response_text, "bot")

    # Update history
    history.append({"role":"user","content":msg})
    history.append({"role":"assistant","content":response_text})
    session["history"] = history[-12:]

    # Get risk alerts for this user
    alerts = db.get_risk_alerts(user_id)

    return jsonify({
        "response":   response_text,
        "emotion":    emotion,
        "confidence": round(confidence, 2),
        "tip":        tip,
        "chat_id":    chat_id,
        "alerts":     alerts,
    })


@app.route("/set_username", methods=["POST"])
def set_username():
    data = request.get_json()
    name = (data.get("username") or "").strip()
    if not name: return jsonify({"error":"empty"}), 400
    user_id = db.get_or_create_user(name)
    session["user_id"] = user_id
    session["history"] = []
    return jsonify({"user_id": user_id, "username": name})


@app.route("/reset", methods=["POST"])
def reset():
    session.clear()
    return jsonify({"status":"ok"})


# ════════════════════════════════════════════════════════════
#  DATABASE VIEWER API
# ════════════════════════════════════════════════════════════

@app.route("/db/table/<table_name>")
def view_table(table_name):
    try:
        rows = db.get_all_table_data(table_name)
        return jsonify({"table": table_name, "rows": rows, "count": len(rows)})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/db/stats")
def dashboard_stats():
    try:
        return jsonify(db.get_dashboard_stats())
    except Exception as e:
        return jsonify({
            "total_users": 0, "total_messages": 0,
            "total_emotions": 0, "high_risk_alerts": 0,
            "top_emotions": [], "high_risk_users": [],
            "db_ready": False
        })


# ════════════════════════════════════════════════════════════
#  CHAPTER DEMO ROUTES
# ════════════════════════════════════════════════════════════

@app.route("/chapter/setup", methods=["POST"])
def setup_db():
    """Chapter 2 — Create tables + insert sample data"""
    try:
        r1 = db.chapter2_create_tables()
        r2 = db.chapter3_create_view()
        r3 = db.chapter3_create_trigger()
        r4 = db.chapter3_create_function()
        r5 = db.chapter4_normalization_demo()
        r6 = db.chapter4_create_sync_triggers()
        return jsonify({"status":"success","steps":[r1,r2,r3,r4,r5,r6]})
    except Exception as e:
        return jsonify({"error":str(e)}), 500

@app.route("/chapter/reset", methods=["POST"])
def reset_db():
    """Drop and recreate everything"""
    try:
        db.chapter2_drop_tables()
        return jsonify({"status":"success","message":"All tables dropped"})
    except Exception as e:
        return jsonify({"error":str(e)}), 500

@app.route("/chapter/2/ddl")
def ch2_ddl():
    try: return jsonify(db.chapter2_create_tables())
    except Exception as e: return jsonify({"error":str(e)}), 500

@app.route("/chapter/3/aggregates")
def ch3_aggregates():
    try: return jsonify(db.chapter3_aggregate_functions())
    except Exception as e: return jsonify({"error":str(e)}), 500

@app.route("/chapter/3/sets")
def ch3_sets():
    try: return jsonify(db.chapter3_set_operations())
    except Exception as e: return jsonify({"error":str(e)}), 500

@app.route("/chapter/3/subqueries")
def ch3_subqueries():
    try: return jsonify(db.chapter3_subqueries())
    except Exception as e: return jsonify({"error":str(e)}), 500

@app.route("/chapter/3/joins")
def ch3_joins():
    try: return jsonify(db.chapter3_joins())
    except Exception as e: return jsonify({"error":str(e)}), 500

@app.route("/chapter/3/view")
def ch3_view():
    try: return jsonify(db.chapter3_query_view())
    except Exception as e: return jsonify({"error":str(e)}), 500

@app.route("/chapter/3/cursor")
def ch3_cursor():
    try: return jsonify(db.chapter3_use_cursor())
    except Exception as e: return jsonify({"error":str(e)}), 500

@app.route("/chapter/4/normalization")
def ch4_norm():
    try: return jsonify(db.chapter4_get_normalization_data())
    except Exception as e: return jsonify({"error":str(e)}), 500

@app.route("/chapter/4/backfill", methods=["POST"])
def ch4_backfill():
    try: return jsonify(db.chapter4_backfill_normalization())
    except Exception as e: return jsonify({"error":str(e)}), 500

@app.route("/chapter/5/transactions", methods=["POST"])
def ch5_transactions():
    try: return jsonify(db.chapter5_transaction_demo())
    except Exception as e: return jsonify({"error":str(e)}), 500

@app.route("/chapter/5/concurrency", methods=["POST"])
def ch5_concurrency():
    try: return jsonify(db.chapter5_concurrency_demo())
    except Exception as e: return jsonify({"error":str(e)}), 500


if __name__ == "__main__":
    print("\n" + "="*55)
    print("  🌿  Serene — AI Mental Health Chatbot + DBMS")
    print("  http://127.0.0.1:5000")
    print("  Make sure to run /chapter/setup first!")
    print("="*55 + "\n")
    app.run(debug=True, port=5000)