def get_next_question(intent, context):
    """
    จัดการลำดับคำถามต่อไปตาม intent และ context
    """
    # ------------------ restaurant_search / cafe_search ------------------
    if intent in ["restaurant_search", "cafe_search"]:
        if "food_type" not in context:
            return "อยากกินอาหารประเภทไหนคะ (เช่น อาหารทะเล, คาเฟ่, ของหวาน)?"
        elif "price_range" not in context:
            return "งบประมาณต่อมื้ออยู่ประมาณเท่าไหร่ดีคะ? (เช่น 100-300 บาท)"
        elif "min_rating" not in context:
            return "อยากได้ร้านที่มีเรตติ้งขั้นต่ำกี่ดาวดีคะ? (เช่น 4.0)"
        elif "location_keyword" not in context:
            return "อยากได้ร้านแถวไหนคะ? (เช่น หาดบางแสน, ใกล้ม.บูรพา)"
        else:
            return None

    # ------------------ greeting ------------------
    elif intent == "greeting":
        return "สวัสดีค่ะ ยินดีให้บริการ ❤️ อยากให้ช่วยแนะนำร้านอาหารไหมคะ?"

    # ------------------ ask_opening_hours ------------------
    elif intent == "ask_opening_hours":
        return "อยากทราบเวลาเปิดของร้านไหนคะ?"

    # ------------------ ask_budget ------------------
    elif intent == "ask_budget":
        return "งบประมาณต่อมื้อต้องการเท่าไหร่คะ?"

    # ------------------ ask_location ------------------
    elif intent == "ask_location":
        return "อยากได้ร้านแถวไหนคะ? เช่น หาดบางแสน, ใกล้ ม.บูรพา"

    # ------------------ ask_review ------------------
    elif intent == "ask_review":
        return "อยากทราบรีวิวร้านไหนคะ?"

    # ------------------ ask_bot_info ------------------
    elif intent == "ask_bot_info":
        return "ฉันคือ Chatbot แนะนำร้านอาหารบางแสนค่ะ 😊"

    # ------------------ interactive_command ------------------
    elif intent == "interactive_command":
        return "คุณอยากให้ฉันแนะนำร้านแบบไหนคะ? (เช่น 3 ร้านยอดนิยม, ใกล้คุณตอนนี้)"

    # ------------------ general_question ------------------
    else:
        return None


def update_context(intent, keywords, context):
    """
    เก็บข้อมูล context ของผู้ใช้ เพื่อใช้กรองผลลัพธ์
    """
    text = " ".join(keywords)

    # ------------------ ประเภทอาหาร / คาเฟ่ / ของหวาน ------------------
    if any(word in text for word in ["อาหาร", "คาเฟ่", "ของหวาน", "เบเกอรี่", "ซีฟู้ด", "ญี่ปุ่น", "ชาบู", "ปิ้งย่าง", "อีสาน", "เกาหลี"]):
        context["food_type"] = text

    # ------------------ งบประมาณ ------------------
    if any(word in text for word in ["บาท", "งบ", "ราคา"]):
        context["price_range"] = text

    # ------------------ เรตติ้ง ------------------
    if any(word in text for word in ["ดาว", "rating", "เรตติ้ง"]):
        try:
            context["min_rating"] = float("".join([c for c in text if c.isdigit() or c == "."]))
        except:
            pass

    # ------------------ ทำเล / สถานที่ ------------------
    if any(word in text for word in ["ใกล้", "แถว", "หาด", "ม.บูรพา", "เขาสามมุข", "แหลมแท่น", "วงเวียน"]):
        context["location_keyword"] = text

    # ------------------ เวลา / เปิด-ปิด ------------------
    if any(word in text for word in ["เปิด", "ปิด", "เวลา", "วันนี้", "วันไหน"]):
        context["opening_time_request"] = text
