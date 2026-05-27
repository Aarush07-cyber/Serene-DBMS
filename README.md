# 🌿 Serene — AI Mental Health Chatbot + DBMS
### 21CSC205P Database Management Systems Mini Project

---

## 📁 Project Files

```
chatbot_dbms/
├── config.py          ← Supabase credentials + API keys (EDIT THIS)
├── database.py        ← All DB operations — every chapter SQL
├── agent.py           ← AI emotion detection + Groq responses
├── app.py             ← Flask web server
├── requirements.txt   ← Python dependencies
└── templates/
    └── index.html     ← Full frontend UI
```

---

## 🚀 Setup Steps

### Step 1 — Get Supabase credentials
1. Go to **supabase.com** → Sign in → Open your project
2. Go to **Settings → Database → Connection string**
3. Copy the **URI** (starts with `postgresql://postgres:...`)

### Step 2 — Edit config.py
```python
DB_URL = "postgresql://postgres:[PASSWORD]@[HOST].supabase.co:5432/postgres"
GROQ_API_KEY = "gsk_..."   # from console.groq.com (free)
```

### Step 3 — Install dependencies
```bash
pip install flask psycopg2-binary requests
```

### Step 4 — Run
```bash
python app.py
```

### Step 5 — Open browser
```
http://127.0.0.1:5000
```

### Step 6 — Setup Database (IMPORTANT)
- Go to **📚 Chapters** tab
- Click **"⚙️ Database Setup"** → **"▶ Run Full Setup"**
- This creates all 6 tables + sample data + trigger + view

---

## 📚 What Each Chapter Demonstrates

| Chapter | What runs in the DB |
|---------|-------------------|
| 2 — DDL/DML | CREATE TABLE, FOREIGN KEY, INSERT for all 6 tables |
| 3.1 | AVG, COUNT, MAX, MIN + INTERSECT, UNION, EXCEPT |
| 3.2 | Subqueries (IN, NOT EXISTS) + INNER/LEFT JOIN + VIEW |
| 3.3 | PL/pgSQL TRIGGER + FUNCTION + CURSOR |
| 4 | Tables for 0NF→1NF→2NF→3NF→BCNF→4NF→5NF |
| 5 | SAVEPOINT + COMMIT + ROLLBACK + SELECT FOR UPDATE |

---

## 🗄️ Database Tables

| Table | Purpose |
|-------|---------|
| User | Stores chatbot users |
| Chat | Every message sent/received |
| Emotion | Detected emotions per message |
| Risk_Alert | Auto-generated for high-risk emotions |
| AI_Model | Model versions (Naive Bayes, Groq Llama3...) |
| Training_Data | Sample training data for the emotion classifier |

---

## 🔗 How to Show in Supabase
1. After running Setup, go to **supabase.com → Table Editor**
2. All 6 tables will be visible with live data
3. Chat with the bot — watch rows appear in real time!
4. The **risk_trigger** will auto-insert Risk_Alert rows
   when sad/suicidal emotions are detected with confidence > 0.85

---

## 👥 Team
- Aarush Choudhary — RA2411026011128
- Rennie Emmanuel — RA2411026011126
- Duaa Mohammed Ali — RA2411026011134

**Guide:** Dr. Beaulah Jeyavathana R  
**Course:** 21CSC205P Database Management Systems  
**SRM Institute of Science and Technology**
