import json
import re
from datetime import datetime
from pythainlp import word_tokenize
from sklearn.feature_extraction.text import TfidfVectorizer
from sentence_transformers import SentenceTransformer, util

# ---------------- Load Embedding Model ----------------
model = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")

# ---------------- Load Restaurants JSON ----------------
with open("restaurants.json", "r", encoding="utf-8") as f:
    restaurants = json.load(f)

# ---------------- Intent Detection ----------------
def detect_intent(text):
    text = text.lower()

    # ✅ ตรวจสอบเวลาทำการก่อน (priority สูงสุด)
    if any(w in text for w in ["เวลาเปิด", "เปิดกี่โมง", "ปิดกี่โมง", "เวลาเปิดปิด", "เปิดปิด"]):
        return "ask_opening_hours"

    # ✅ ตรวจสอบร้านที่เปิดอยู่ตอนนี้
    elif any(w in text for w in ["ตอนนี้ร้านไหนเปิด", "เปิดไหม", "ร้านเปิดไหม", "ร้านไหนเปิดตอนนี้"]):
        return "check_open_status"

    # ✅ ตรวจสอบคำที่เกี่ยวข้องกับการค้นหาร้านอาหาร
    elif any(w in text for w in ["ร้านอาหาร", "กิน", "หิว", "แนะนำร้าน", "อยากกิน", "คาเฟ่", "ของหวาน", "อาหารทะเล","ตามสั่ง"]):
        return "restaurant_search"

    # ✅ ทักทาย
    elif any(w in text for w in ["สวัสดี", "หวัดดี", "ดีครับ", "ดีค่ะ"]):
        return "greeting"

    else:
        return "general_question"

# ---------------- Keyword Extraction ----------------
def extract_keywords(text, top_k=3):
    """
    ดึง keyword จากข้อความผู้ใช้
    - แยก token
    - แยกคำที่มี / หรือ , เช่น 'คาเฟ่/เบเกอรี่' -> 'คาเฟ่', 'เบเกอรี่'
    """
    tokens = [t for t in word_tokenize(text) if len(t) > 1 and re.match(r"[ก-๙A-Za-z]+", t)]
    expanded_tokens = []
    for t in tokens:
        if "/" in t:
            expanded_tokens.extend(t.split("/"))
        elif "," in t:
            expanded_tokens.extend(t.split(","))
        else:
            expanded_tokens.append(t)
    if not expanded_tokens:
        return []

    vectorizer = TfidfVectorizer()
    X = vectorizer.fit_transform([" ".join(expanded_tokens)])
    feature_array = vectorizer.get_feature_names_out()
    return list(feature_array[:top_k])

# ---------------- Embedding ----------------
def get_embeddings(text):
    return model.encode(text, convert_to_tensor=True)

# ---------------- Rank Restaurants ----------------
def rank_restaurants(query, restaurants, min_rating=0, food_type=""):
    """
    จัดอันดับร้านอาหารตามความเหมาะสม
    - รองรับ filter min_rating
    - รองรับ filter food_type แบบ partial match + case-insensitive
    """
    query_vec = get_embeddings(query)
    scores = []

    for r in restaurants:
        if r["rating"] < min_rating:
            continue
        if food_type:
            food_type_lower = food_type.lower()
            restaurant_type_lower = r["type"].lower()
            if food_type_lower not in restaurant_type_lower:
                continue
        desc = f"{r.get('name','')} {r.get('type','')} {r.get('location','')}"
        score = util.cos_sim(query_vec, get_embeddings(desc)).item()
        scores.append((r, score))

    ranked = sorted(scores, key=lambda x: x[1], reverse=True)
    return ranked[:3]

# ---------------- Get Opening Hours ----------------
def get_opening_hours(restaurant_name):
    """
    ค้นหาร้านจากชื่อ ถ้าไม่พบ จะเสนอร้านใกล้เคียงแทน
    """
    found_restaurant = None
    for r in restaurants:
        if restaurant_name.lower() in r["name"].lower():
            found_restaurant = r
            break

    if found_restaurant:
        closed_days = ", ".join(found_restaurant["closed_days"]) if found_restaurant["closed_days"] else "ไม่มีวันปิด"
        return (
            f"{found_restaurant['name']} เปิดเวลา {found_restaurant['opening_hours']} "
            f"(ปิดวัน: {closed_days})\n📍 ดูแผนที่: {found_restaurant['map_url']}"
        )
    else:
        # 🔍 หาร้านใกล้เคียง (similarity search)
        query_vec = get_embeddings(restaurant_name)
        candidates = []
        for r in restaurants:
            name_vec = get_embeddings(r["name"])
            score = util.cos_sim(query_vec, name_vec).item()
            candidates.append((r, score))
        candidates = sorted(candidates, key=lambda x: x[1], reverse=True)

        suggestion_text = ""
        if candidates and candidates[0][1] > 0.4:
            suggestion_text = f"ไม่พบร้าน '{restaurant_name}' ครับ แต่ร้านใกล้เคียงคือ '{candidates[0][0]['name']}' ⭐ {candidates[0][0]['rating']} คะแนน"
        else:
            suggestion_text = f"ไม่พบข้อมูลร้าน '{restaurant_name}' ในระบบครับ 😅"

        return suggestion_text

# ---------------- Check Which Restaurants Are Open Now ----------------
def get_open_restaurants():
    """
    ตรวจสอบว่าร้านไหนเปิดอยู่ตอนนี้ จากเวลาในระบบ
    โดยใช้ฟิลด์ opening_hours เช่น "08:00-18:00"
    """
    now = datetime.now().time()
    open_now = []

    for r in restaurants:
        if "opening_hours" in r and "-" in r["opening_hours"]:
            try:
                open_str, close_str = r["opening_hours"].split("-")
                open_time = datetime.strptime(open_str.strip(), "%H:%M").time()
                close_time = datetime.strptime(close_str.strip(), "%H:%M").time()

                # รองรับร้านที่เปิดข้ามวัน เช่น 18:00-02:00
                if open_time < close_time:
                    is_open = open_time <= now <= close_time
                else:
                    is_open = now >= open_time or now <= close_time

                if is_open:
                    open_now.append(r)
            except Exception:
                continue

    return open_now

# ---------------- Main Chatbot Function ----------------
def chatbot_reply(user_text):
    intent = detect_intent(user_text)

    if intent == "greeting":
        return "สวัสดีครับ! คุณอยากให้ช่วยแนะนำร้านอาหาร หรืออยากรู้ว่าร้านไหนเปิดอยู่ตอนนี้ครับ?"

    elif intent == "restaurant_search":
        keywords = extract_keywords(user_text)
        food_type = keywords[0] if keywords else ""
        ranked = rank_restaurants(user_text, restaurants, min_rating=0, food_type=food_type)
        if not ranked:
            return "ไม่พบร้านอาหารที่ตรงกับคำค้นของคุณครับ"
        reply = "นี่คือร้านอาหารที่ตรงกับความสนใจของคุณ:\n"
        for r, score in ranked:
            reply += f"- {r['name']} ({r['type']}) ⭐ {r['rating']} จาก {r['reviews']} รีวิว\n📍 {r['map_url']}\n"
        return reply

    elif intent == "ask_opening_hours":
        restaurant_name = re.sub(r"(เวลาเปิด|เปิดกี่โมง|ปิดกี่โมง|เปิดปิด|เวลาเปิด-ปิด)", "", user_text, flags=re.IGNORECASE).strip()
        if not restaurant_name:
            return "คุณอยากทราบเวลาเปิดของร้านไหนครับ?"
        return get_opening_hours(restaurant_name)

    elif intent == "check_open_status":
        open_now = get_open_restaurants()
        if not open_now:
            return "ตอนนี้ดูเหมือนว่าร้านส่วนใหญ่จะปิดแล้วครับ 😅"
        reply = "ตอนนี้ร้านที่เปิดอยู่มี:\n"
        for r in open_now[:5]:
            reply += f"- {r['name']} ({r['type']}) ⭐ {r['rating']} จาก {r['reviews']} รีวิว\n📍 {r['map_url']}\n"
        return reply

    else:
        return "ขอโทษครับ ผมยังไม่เข้าใจคำถามของคุณ คุณอยากให้ช่วยแนะนำร้านอาหารไหม?"

# ---------------- Test Chatbot ----------------
if __name__ == "__main__":
    print("🍜 Bangsaen Chatbot พร้อมทำงานแล้ว! (พิมพ์ 'ออก' เพื่อหยุด)\n")
    while True:
        user_input = input("คุณ: ")
        if user_input.lower() in ["ออก", "exit", "quit"]:
            print("บอท: ขอบคุณที่คุยกันนะครับ 😊")
            break
        print("บอท:", chatbot_reply(user_input))
