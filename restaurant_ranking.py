from typing import List, Tuple, Union
from sentence_transformers import util
from nlp_utils import get_embeddings

# ----------------------------
# รายการเมนูหลัก (ฐานข้อมูลคำอาหาร)
# ----------------------------
MENU_KEYWORDS = [
    "ข้าวมันไก่", "ข้าวมันไก่ทอด", "กะเพรา", "กะเพราเนื้อ", "ก๋วยเตี๋ยว",
    "เย็นตาโฟ", "ราดหน้า", "ข้าวผัด", "ส้มตำ", "ต้มยำกุ้ง", "ชาบู",
    "หมูกระทะ", "ปิ้งย่าง", "อาหารทะเล", "ข้าวต้ม", "ของหวาน",
    "ชาไข่มุก", "กาแฟ", "คาเฟ่", "เบเกอรี่", "โรตี", "ขนมจีน"
]

# เตรียม embeddings ของเมนูทั้งหมด (ทำครั้งเดียว)
MENU_EMBEDS = {kw: get_embeddings(kw) for kw in MENU_KEYWORDS}

# ----------------------------
# ฟังก์ชันตรวจจับเมนูเฉพาะ
# ----------------------------
def detect_similar_menu(query: str, threshold: float = 0.60) -> str:
    """หาคำเมนูที่ใกล้เคียงกับ query มากที่สุด"""
    q_vec = get_embeddings(query)
    best_match: Union[str, None] = None
    best_score = 0.0

    for menu, emb in MENU_EMBEDS.items():
        score = util.cos_sim(q_vec, emb).item()
        if score > best_score:
            best_score = score
            best_match = menu

    if best_match and best_score >= threshold:
        print(f"[AI] พบคำใกล้เคียง: '{best_match}' (similarity={best_score:.2f})")
        return best_match
    else:
        print("[AI] ไม่พบคำอาหารที่ใกล้เคียงมากพอ")
        return ""  # คืนค่าเป็น string ว่างแทน None

# ----------------------------
# ฟังก์ชันจัดอันดับร้านอาหาร
# ----------------------------
def rank_restaurants(
    query: str,
    restaurants: List[dict],
    min_rating: Union[int, float] = 0.0,
    food_type: str = "",
    top_n: int = 10
) -> List[Tuple[dict, float]]:
    """
    จัดอันดับร้านอาหารโดยใช้การตรวจจับเมนูเฉพาะ (AI)
    และความคล้ายของประโยค (sentence embeddings)
    """

    query_lower = query.lower().strip()
    query_vec = get_embeddings(query_lower)

    # ✅ ใช้ AI ตรวจจับเมนูใกล้เคียง
    specific_menu = detect_similar_menu(query_lower)

    scores: List[Tuple[dict, float]] = []

    for r in restaurants:
        name = r.get("name", "").lower()
        type_ = r.get("type", "").lower()
        location = r.get("location", "").lower()
        desc = f"{name} {type_} {location}"

        # กรอง rating
        if r.get("rating", 0) < min_rating:
            continue

        # กรองประเภทอาหาร (ถ้ามี)
        if food_type and food_type not in type_:
            continue

        # ถ้าพบเมนูเฉพาะ → ต้องมีในชื่อหรือคำอธิบาย
        if specific_menu and specific_menu not in desc:
            continue

        # คำนวณ similarity
        score = util.cos_sim(query_vec, get_embeddings(desc)).item()
        scores.append((r, score))

    # จัดอันดับ
    ranked = sorted(scores, key=lambda x: x[1], reverse=True)
    return ranked[:top_n]

# ----------------------------
# ตัวอย่างการทดสอบ
# ----------------------------
if __name__ == "__main__":
    restaurants = [
        {"name": "ข้าวมันไก่เจ๊เล็ก บางแสน", "type": "อาหารจานเดียว", "location": "บางแสน", "rating": 4.6, "map_url": "https://maps.example.com/1"},
        {"name": "ครัวป้าไหม อาหารทะเล", "type": "อาหารทะเล", "location": "อ่างศิลา", "rating": 4.7, "map_url": "https://maps.example.com/2"},
        {"name": "ร้านเจ๊แดง กะเพราเนื้อ", "type": "อาหารตามสั่ง", "location": "บางแสน", "rating": 4.5, "map_url": "https://maps.example.com/3"},
        {"name": "บ้านโคโค่ คาเฟ่", "type": "คาเฟ่", "location": "บางแสน", "rating": 4.3, "map_url": "https://maps.example.com/4"},
    ]

    test_queries = [
        "อยากกินข้าวมันไก่ทอด",
        "อยากกินกะเพราเนื้อ",
        "อยากกินอาหารทะเล",
        "อยากดื่มกาแฟ",
    ]

    for query in test_queries:
        print(f"\n🔎 คำค้นหา: {query}")
        results = rank_restaurants(query, restaurants, min_rating=4.0)
        if not results:
            print("❌ ไม่พบร้านที่ตรงกับคำค้น")
        else:
            for r, score in results:
                print(f"✅ {r['name']} ({r['type']}) - {score:.3f}")
