# ============================================================
#  agent.py  —  AI Agent (Intelligent Agent + DBMS Integration)
#  Detects emotion, saves to DB, generates response via Groq
# ============================================================

import os, json, urllib.request, urllib.error
from config import GROQ_API_KEY

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"

# Emotional state → confidence mapping for DB
EMOTION_CONFIDENCE = {
    "suicidal": 0.97, "depressed": 0.91, "hopeless": 0.88,
    "sad": 0.85,      "lonely": 0.83,    "anxious": 0.87,
    "stressed": 0.84, "tired": 0.80,     "neutral": 0.70,
    "okay": 0.72,     "content": 0.75,   "calm": 0.78,
    "happy": 0.82,    "joyful": 0.90,    "peaceful": 0.85,
    "hopeful": 0.76,
}

KEYWORD_MAP = {
    "suicidal":  ["suicide","kill myself","want to die","feel like dying","end my life","self harm"],
    "depressed": ["depressed","depression","worthless","empty inside","numb"],
    "hopeless":  ["hopeless","no hope","pointless","giving up","no future"],
    "sad":       ["sad","crying","tears","heartbroken","upset","miserable"],
    "lonely":    ["lonely","alone","isolated","nobody","no one cares"],
    "anxious":   ["anxious","anxiety","panic","worried","scared","nervous"],
    "stressed":  ["stressed","stress","overwhelmed","pressure","burnout"],
    "tired":     ["tired","exhausted","drained","no energy","fatigue"],
    "happy":     ["happy","great","wonderful","fantastic","glad"],
    "calm":      ["calm","relaxed","peaceful","serene"],
    "joyful":    ["joyful","amazing","elated","overjoyed"],
}


def detect_emotion(text: str) -> tuple[str, float]:
    """Detect emotional state from text. Returns (emotion, confidence)."""
    text_lower = text.lower()

    # Crisis override
    for kw in KEYWORD_MAP["suicidal"]:
        if kw in text_lower:
            return "suicidal", 0.97

    best, score = "neutral", 0
    PRIORITY = ["depressed","hopeless","sad","lonely","anxious",
                "stressed","tired","happy","calm","joyful"]
    for state in PRIORITY:
        matches = sum(1 for kw in KEYWORD_MAP.get(state,[]) if kw in text_lower)
        weighted = sum(len(kw.split()) for kw in KEYWORD_MAP.get(state,[]) if kw in text_lower)
        if weighted > score:
            score, best = weighted, state

    return best, EMOTION_CONFIDENCE.get(best, 0.70)


def call_groq(system_prompt: str, user_message: str, history: list) -> str:
    """Call Groq API. Returns response text or None."""
    key = GROQ_API_KEY or os.environ.get("GROQ_API_KEY","")
    if not key:
        return None

    messages = [{"role":"system","content":system_prompt}]
    for m in history[-6:]:
        messages.append({"role": m.get("role","user"), "content": m.get("content","")})
    messages.append({"role":"user","content":user_message})

    import requests
    try:
        resp = requests.post(
            GROQ_URL,
            headers={"Authorization":f"Bearer {key}","Content-Type":"application/json"},
            json={"model":"llama-3.1-8b-instant","messages":messages,"max_tokens":300,"temperature":0.85},
            timeout=15,
        )
        if not resp.ok:
            print(f"[Groq] {resp.status_code}: {resp.text[:200]}")
            return None
        text = resp.json()["choices"][0]["message"]["content"]
        # Parse TIP if present
        tip = None
        lines = text.split("\n")
        clean = []
        for line in lines:
            if line.strip().upper().startswith("TIP:"):
                tip = line.strip()[4:].strip()
            else:
                clean.append(line)
        return "\n".join(clean).strip(), tip
    except Exception as e:
        print(f"[Groq] Error: {e}")
        return None


FALLBACK_RESPONSES = {
    "suicidal":  "I'm really glad you reached out. Please call iCall: 9152987821 right now. You don't have to face this alone.",
    "depressed": "I hear you — depression can feel so heavy. Would you like to talk about what's been weighing on you most?",
    "hopeless":  "It takes real courage to keep going when things feel pointless. What made today especially hard?",
    "sad":       "I'm sorry you're feeling sad. It's okay to feel this way. Do you want to talk about what happened?",
    "lonely":    "Loneliness can be really painful. I'm here and I genuinely want to understand what you're going through.",
    "anxious":   "Anxiety can feel overwhelming. Try breathing in for 4 counts, hold 4, out for 4. How does that feel?",
    "stressed":  "Stress is your body saying you're carrying too much. What's the biggest thing on your plate right now?",
    "tired":     "Rest is not laziness — your mind and body are asking for recovery. What's been draining you most?",
    "neutral":   "I'm here whenever you're ready to share. Is there anything on your mind today?",
    "happy":     "That's wonderful! What's been making you feel good lately?",
    "calm":      "It's great to hear you're feeling calm. What helped you get here?",
    "joyful":    "Your joy is contagious! What's sparking this wonderful feeling?",
}


def generate_response(emotion: str, user_input: str, history: list) -> tuple[str, str | None]:
    """Generate chatbot response. Returns (response_text, tip_or_None)."""
    system = f"""You are Serene, a compassionate AI mental health companion.
The user's emotional state is: {emotion}
Be empathetic, warm and supportive. Keep response to 3-5 sentences.
If state is suicidal, ALWAYS include iCall: 9152987821.
Optionally end with: TIP: [short actionable suggestion with emoji]"""

    result = call_groq(system, user_input, history)
    if result and isinstance(result, tuple):
        return result[0], result[1]
    return FALLBACK_RESPONSES.get(emotion, FALLBACK_RESPONSES["neutral"]), None
