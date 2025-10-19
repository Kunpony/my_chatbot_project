# app.py
import streamlit as st
import json
import re
import base64
from langchain_ollama import ChatOllama
from intent_detection import detect_intent
from restaurant_ranking import rank_restaurants
from response_generator import generate_response
from dialogue_manager import update_context

# -------------------------------------------------
# 🧭 PAGE CONFIG
# -------------------------------------------------
st.set_page_config(
    page_title="Bangsaen-chan Chatbot °•🪸🪼⁠〰°•",
    page_icon="°:•.🐠*.•🪸.•:°",
    layout="wide"
)

# -------------------------------------------------
# 🔹 ฟังก์ชันแปลงรูปเป็น Base64
# -------------------------------------------------
def get_image_base64(path):
    with open(path, "rb") as f:
        data = f.read()
    return "data:image/png;base64," + base64.b64encode(data).decode()

# -------------------------------------------------
# 🌈 CUSTOM CSS (โปรไฟล์วงกลม + ฝั่งข้อความ + ไอคอนร้าน)
# -------------------------------------------------
st.markdown("""
<style>
[data-testid="stAppViewContainer"] {
    background: linear-gradient(to bottom, #E1F5FE, #FFF1F9);
    background-attachment: fixed;
    padding: 40px 60px;
}

/* Header */
.chat-header {
    background: linear-gradient(90deg, #4FC3F7, #0288D1);
    color: white;
    text-align: center;
    padding: 20px 0;
    font-size: 2em;
    font-weight: 700;
    border-radius: 20px;
    margin-bottom: 30px;
    box-shadow: 0 3px 10px rgba(0,0,0,0.15);
}

/* Chat box */
.chat-box {
    display: flex;
    flex-direction: column;
    gap: 10px;
    padding: 0 15%;
    max-height: 70vh;
    overflow-y: auto;
}

/* Profile circles */
.msg-wrapper {
    display: flex;
    align-items: flex-start;
    gap: 10px;
    max-width: 80%;
}
.user-wrapper {
    flex-direction: row-reverse;
    align-self: flex-end;
}
.assistant-wrapper {
    flex-direction: row;
    align-self: flex-start;
}
.profile-pic {
    width: 40px;
    height: 40px;
    border-radius: 50%;
    border: 2px solid #fff;
    background-size: cover;
    box-shadow: 0 2px 6px rgba(0,0,0,0.2);
}

/* Messages */
.msg-bubble {
    padding: 14px 18px;
    border-radius: 18px;
    line-height: 1.6;
    word-wrap: break-word;
    white-space: pre-wrap;
    box-shadow: 0 3px 6px rgba(0,0,0,0.1);
    max-width: 70%;
}
.assistant-msg {
    background-color: #E1F5FE;
    border-radius: 18px 18px 18px 0;
}
.user-msg {
    background-color: #F8BBD0;
    border-radius: 18px 18px 0 18px;
}

/* Restaurant card */
.restaurant-card {
    background: linear-gradient(135deg, #FFECB3, #FFF9C4);
    border-radius: 20px;
    padding: 16px 16px 12px 16px; /* เว้นที่ไอคอน */
    margin: 10px 0;
    border: 2px solid #FFD54F;
    box-shadow: 0 4px 12px rgba(255, 193, 7, 0.3);
    word-wrap: break-word;
    overflow-wrap: break-word;
    position: relative;
    transition: transform 0.2s, box-shadow 0.2s;
}

/* ไอคอนวงกลมมุมซ้ายบน */
.restaurant-card::before {
    content: "🍽️";
    font-size: 1em;
    position: absolute;
    top: 10px;
    left: 10px;
    width: 28px;
    height: 28px;
    text-align: center;
    line-height: 28px;
    border-radius: 50%;
    background-color: #FFD54F;
    box-shadow: 0 2px 4px rgba(0,0,0,0.2);
}

/* เว้นชื่อร้านจากไอคอน */
.restaurant-card b {
    display: inline-block;
    margin-left: 40px;
}

.restaurant-card:hover {
    transform: translateY(-3px);
    box-shadow: 0 6px 16px rgba(255, 193, 7, 0.4);
}

/* Scrollbar */
.chat-box::-webkit-scrollbar {
    width: 10px;
}
.chat-box::-webkit-scrollbar-thumb {
    background: #bbb;
    border-radius: 10px;
}

@media (max-width: 900px) {
    .chat-box {
        padding: 0 5%;
    }
    .msg-bubble, .restaurant-card {
        max-width: 90%;
    }
}
</style>
""", unsafe_allow_html=True)

# -------------------------------------------------
# 💬 HEADER
# -------------------------------------------------
st.markdown('<div class="chat-header">🔆🌴 Bangsaen-chan Chatbot</div>', unsafe_allow_html=True)

# -------------------------------------------------
# 🧠 SESSION STATE
# -------------------------------------------------
if "messages" not in st.session_state:
    st.session_state.messages = []
if "context" not in st.session_state:
    st.session_state.context = {}

# -------------------------------------------------
# 📦 โหลดข้อมูลร้านอาหาร
# -------------------------------------------------
with open("restaurants.json", "r", encoding="utf-8") as f:
    restaurant_data = json.load(f)

# -------------------------------------------------
# 🗨️ แสดงข้อความแชท
# -------------------------------------------------
st.markdown('<div class="chat-box">', unsafe_allow_html=True)
for msg in st.session_state.messages:
    role = msg["role"]
    content = msg["content"]
    
    # ใช้รูปจากเครื่อง
    profile_url = get_image_base64("images/bot.png") if role=="assistant" else get_image_base64("images/user.png")
    
    wrapper_class = "assistant-wrapper" if role=="assistant" else "user-wrapper"
    bubble_class = "assistant-msg" if role=="assistant" else "user-msg"
    
    st.markdown(f"""
    <div class="msg-wrapper {wrapper_class}">
        <div class="profile-pic" style="background-image: url('{profile_url}');"></div>
        <div class="msg-bubble {bubble_class}">{content}</div>
    </div>
    """, unsafe_allow_html=True)
st.markdown('</div>', unsafe_allow_html=True)

# -------------------------------------------------
# 📝 ช่องพิมพ์ข้อความ
# -------------------------------------------------
prompt = st.chat_input("พิมพ์ข้อความของคุณ...")

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})

    # 🔍 วิเคราะห์ Intent
    intent = detect_intent(prompt)
    update_context(intent, prompt, st.session_state.context)

    # 🧩 สร้างคำตอบจาก Intent
    response = ""
    if intent == "restaurant_search":
        top_n = 5
        match = re.search(r'(\d+)\s*ร้าน', prompt)
        if match:
            top_n = int(match.group(1))

        ranked = rank_restaurants(prompt, restaurant_data, min_rating=0, top_n=top_n)

        if ranked:
            cards = ""
            for r, sim_score in ranked:
                cards += (
                    f"<div class='restaurant-card'>"
                    f"<b>{r['name']}</b><br>"
                    f"⭐ {r['rating']} | {r['type']}<br>"
                    f"📍 <a href='{r['map_url']}' target='_blank'>ดูใน Google Maps</a><br>"
                    f"</div>"
                )
            response = f"นี่คือร้านอาหารที่แนะนำสำหรับคุณ:<br>{cards}"
        else:
            response = "ขอโทษค่ะ ไม่พบร้านอาหารที่ตรงกับคำค้น ลองพิมพ์คำอื่นดูได้ค่ะ"

    elif intent == "ask_opening_hours":
        found = False
        for r in restaurant_data:
            if r["name"] in prompt:
                found = True
                closed_days = ", ".join(r.get("closed_days", [])) or "ไม่มีวันปิด"
                response = (
                    f"🕓 ร้าน **{r['name']}** เปิดเวลา {r['opening_hours']} "
                    f"(ปิดวัน: {closed_days})<br>"
                    f"<div class='restaurant-card'>"
                    f"<b>{r['name']}</b><br>"
                    f"⭐ {r['rating']} | {r['type']}<br>"
                    f"📍 <a href='{r['map_url']}' target='_blank'>ดูใน Google Maps</a>"
                    f"</div>"
                )
                break
        if not found:
            response = "ขอโทษค่ะ ยังไม่ทราบเวลาปิด-เปิดของร้านนั้น ลองพิมพ์ชื่อร้านให้ชัดอีกครั้งได้ไหมคะ?"

    else:
        response = generate_response(intent)

    # 🧠 ใช้ LLM ตอบภาษาธรรมชาติ
    llm = ChatOllama(model="llama3.1", temperature=0.7)
    chat_context = [{"role": m["role"], "content": m["content"]} for m in st.session_state.messages]
    chat_context.append({"role": "system", "content": f"Intent: {intent}"})

    llm_response = ""
    placeholder = st.empty()
    for chunk in llm.stream(input=chat_context):
        content = chunk.content
        if isinstance(content, list):
            content = " ".join(map(str, content))
        llm_response += str(content)
        placeholder.markdown(f"""
        <div class="msg-wrapper assistant-wrapper">
            <div class="profile-pic" style="background-image: url('{get_image_base64("images/bot.png")}');"></div>
            <div class="msg-bubble assistant-msg">{llm_response}</div>
        </div>
        """, unsafe_allow_html=True)

    final_response = f"{response}<br><br>{llm_response}"
    st.session_state.messages.append({"role": "assistant", "content": final_response})
    st.rerun()
