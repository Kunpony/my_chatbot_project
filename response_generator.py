# response_generator.py

def generate_response(intent, results=None):
    """
    สร้างข้อความตอบกลับตาม intent
    """

    if intent == "greeting":
        return "สวัสดีครับ 👋🏻🌞 วันนี้อยากทานอะไรดีครับ "

    elif intent == "restaurant_search":
        if not results:
            return "ขอโทษครับ 😅 ไม่พบร้านที่ตรงกับคำค้นของคุณเลย"

        reply = "แนะนำร้านอาหารที่ตรงกับความต้องการของคุณครับ 🍽️\n\n"
        for r, _ in results:
            reply += (
                f"🍴 **{r['name']}** ({r['type']})\n"
                f"⭐ คะแนน {r['rating']} จาก {r['reviews']} รีวิว\n"
                f"📍 [เปิดแผนที่ดูร้านนี้]({r['map_url']})\n\n"
            )
        return reply

    elif intent == "ask_opening_hours":
        return "คุณอยากทราบเวลาเปิดของร้านไหนครับ? (พิมพ์ชื่อร้านได้เลย เช่น 'ครัวลุงเชย')"

    elif intent == "ask_menu":
        if not results:
            return "ร้านนี้มีเมนูแนะนำหลายอย่างครับ 🍲 เช่น ข้าวผัดปู ต้มยำกุ้ง และน้ำมะพร้าวปั่น"
        menu_list = ", ".join(results)
        return f"เมนูแนะนำของร้านนี้คือ: {menu_list} 🍽️"

    elif intent == "ask_price":
        if not results:
            return "ราคาของเมนูต่าง ๆ แตกต่างกันครับ ลองเลือกเมนูที่สนใจเพื่อดูราคา"
        price_info = "\n".join([f"{item['name']}: {item['price']} บาท" for item in results])
        return f"ราคาของเมนูร้านนี้:\n{price_info}"

    elif intent == "ask_location":
        if not results:
            return "ขอโทษครับ ไม่พบข้อมูลที่ตั้งร้านนี้"
        return f"ร้านตั้งอยู่ที่: {results} 📍"

    else:
        return (
            "ขอโทษครับ 😅 ผมยังไม่เข้าใจคำถาม ลองถามเรื่องร้านอาหารบางแสน "
            "หรือถามเมนูแนะนำดูไหมครับ?"
        )
