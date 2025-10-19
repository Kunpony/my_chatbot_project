import json
import re
import torch
from sentence_transformers import SentenceTransformer, util
from pythainlp.util import normalize

# ----------------------------
# โหลดโมเดล multilingual
# ----------------------------
model = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")

# ----------------------------
# โหลด intent training data
# ----------------------------
def load_intents(path="intent_train.json"):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

intents_data = load_intents()

# ----------------------------
# เตรียม embeddings ล่วงหน้า (cache)
# ----------------------------
intent_embeddings = {}
intent_texts = {}

for intent in intents_data:
    examples = [normalize(e.lower().strip()) for e in intent["examples"]]
    example_vecs = model.encode(examples, convert_to_tensor=True)
    intent_embeddings[intent["intent"]] = example_vecs
    intent_texts[intent["intent"]] = examples

# ----------------------------
# ฟังก์ชันตรวจจับ intent
# ----------------------------
def detect_intent(user_input, threshold=0.42):
    """
    คืนค่า intent ที่ใกล้เคียงที่สุดจาก intent_train.json
    ถ้าความคล้ายต่ำกว่า threshold จะคืนค่า "general_question"
    """

    text = normalize(user_input.lower().strip())

    # ---------- Shortcut Regex ----------
    regex_shortcuts = {
        "restaurant_search": r"(อยากกิน|หาร้าน|แนะนำร้าน|มีร้าน|ร้านไหนดี|ของกิน|คาเฟ่|ร้านอาหาร)",
        "ask_opening_hours": r"(เปิด|ปิด|เวลา|ทำการ|หยุดวันไหน|กี่โมง|วันนี้เปิดไหม)",
        "greeting": r"(สวัสดี|ดีไหม|ไงบ้าง|หวัดดี|เฮ้|ฮัลโหล|ยินดีที่ได้รู้จัก)"
    }

    for intent_name, pattern in regex_shortcuts.items():
        if re.search(pattern, text):
            return intent_name

    # ---------- ใช้ Embedding Similarity ----------
    user_vec = model.encode(text, convert_to_tensor=True)

    best_intent = None
    best_score = -1.0

    for intent_name, example_vecs in intent_embeddings.items():
        # คำนวณ similarity กับทุกตัวอย่าง แล้วเลือกค่าสูงสุด
        cosine_scores = util.cos_sim(user_vec, example_vecs)
        max_score = torch.max(cosine_scores).item()
        if max_score > best_score:
            best_score = max_score
            best_intent = intent_name

    # ---------- Debug log ----------
    print(f"[DEBUG] '{text}' -> {best_intent} ({best_score:.3f})")

    # ---------- Dynamic threshold ----------
    dynamic_threshold = threshold
    if len(text) < 6:
        dynamic_threshold += 0.05  # ข้อความสั้น → เข้มงวดขึ้น
    if "?" in text:
        dynamic_threshold -= 0.02  # ถ้ามีคำถาม → ผ่อน threshold ลงเล็กน้อย

    # ---------- ตัดสินใจ ----------
    if best_score < dynamic_threshold:
        return "general_question"

    return best_intent


# ----------------------------
# ทดสอบรันตรง ๆ
# ----------------------------
if __name__ == "__main__":
    print("=== ทดสอบระบบตรวจจับ intent (พิมพ์ exit เพื่อออก) ===")
    while True:
        text = input("คุณ: ")
        if text.lower() in ["ออก", "exit", "quit"]:
            break
        intent = detect_intent(text)
        print(f"👉 Intent ที่ตรวจจับได้: {intent}")
