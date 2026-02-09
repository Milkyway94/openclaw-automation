#!/usr/bin/env python3
"""
Daily Standup Bot - Conversation Flow
Bot hỏi từng câu, user trả lời, tổng hợp và post vào topic
"""

import os
import json
import time
import requests
from datetime import datetime

BOT_TOKEN = "8305092853:AAFJEMce0TPjU2NTFcmLqbnlGJaXC-ZeU1Q"
CHAT_ID = "-1003773551774"
THREAD_ID = 7
API_URL = f"https://api.telegram.org/bot{BOT_TOKEN}"

# State storage (in-memory, simple)
user_states = {}

QUESTIONS = [
    "1️⃣ Hôm trước bạn làm các công việc gì?\n(Liệt kê các tasks đã hoàn thành)",
    "2️⃣ Hôm nay bạn làm gì?\n(Kế hoạch công việc hôm nay)",
    "3️⃣ Bạn có đang theo đúng tiến độ không?\nGửi: 'đúng' hoặc 'chậm'",
    "4️⃣ Có vướng mắc gì không?\n(Nếu không có, gửi: 'không')"
]

def send_message(chat_id, text, reply_markup=None):
    """Gửi message"""
    url = f"{API_URL}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text
    }
    if reply_markup:
        payload["reply_markup"] = reply_markup
    
    try:
        response = requests.post(url, json=payload)
        return response.json()
    except Exception as e:
        print(f"Error sending message: {e}")
        return {"ok": False}

def post_to_topic(user_name, user_id, answers):
    """Post báo cáo vào topic Daily Meeting"""
    date = datetime.now().strftime('%d/%m/%Y')
    project = "FS.XLite.Develop"
    
    # Parse status
    status_text = answers[2].lower()
    if "đúng" in status_text or "ok" in status_text or "yes" in status_text:
        status = "✅ Đúng tiến độ"
    else:
        status = "⚠️ Chậm tiến độ"
    
    # Parse blockers
    blockers = answers[3].strip()
    if not blockers or blockers.lower() in ['không', 'không có', 'none', 'no']:
        blockers = "Không có"
    
    message = f"""📊 **Daily Standup Report**

👤 **Người báo cáo:** {user_name}
📅 **Ngày:** {date}
📁 **Dự án:** {project}

**1️⃣ Hôm trước làm gì?**
{answers[0]}

**2️⃣ Hôm nay làm gì?**
{answers[1]}

**3️⃣ Tiến độ:** {status}

**4️⃣ Vướng mắc:**
{blockers}

---
✅ Đã gửi lúc {datetime.now().strftime('%H:%M:%S')}"""
    
    # Send to topic
    url = f"{API_URL}/sendMessage"
    payload = {
        "chat_id": CHAT_ID,
        "message_thread_id": THREAD_ID,
        "text": message,
        "parse_mode": "Markdown"
    }
    
    try:
        response = requests.post(url, json=payload)
        result = response.json()
        if result.get("ok"):
            print(f"✅ Posted report for {user_name}")
            # Send confirmation to user
            send_message(user_id, "✅ Báo cáo của bạn đã được gửi vào topic Daily Meeting!")
            return True
        else:
            print(f"❌ Failed to post: {result}")
            send_message(user_id, "❌ Có lỗi khi gửi báo cáo. Vui lòng thử lại!")
            return False
    except Exception as e:
        print(f"Error posting to topic: {e}")
        send_message(user_id, "❌ Có lỗi khi gửi báo cáo.")
        return False

def handle_message(message):
    """Handle incoming message"""
    chat_id = message.get("chat", {}).get("id")
    user_id = message.get("from", {}).get("id")
    user_name = message.get("from", {}).get("first_name", "Unknown")
    text = message.get("text", "").strip()
    
    # Check if private chat
    if message.get("chat", {}).get("type") != "private":
        return  # Ignore group messages
    
    # Handle /start command
    if text.lower() == "/start":
        keyboard = {
            "inline_keyboard": [[
                {"text": "📝 Bắt đầu điền báo cáo", "callback_data": "start_report"}
            ]]
        }
        send_message(chat_id, 
                    "Chào bạn! 👋\n\nTôi sẽ giúp bạn điền báo cáo Daily Standup.\n\nClick button bên dưới để bắt đầu!",
                    keyboard)
        return
    
    # Handle /cancel
    if text.lower() == "/cancel":
        if user_id in user_states:
            del user_states[user_id]
            send_message(chat_id, "❌ Đã hủy báo cáo. Gửi /start để bắt đầu lại.")
        else:
            send_message(chat_id, "Không có báo cáo nào đang chạy. Gửi /start để bắt đầu.")
        return
    
    # Check if user is in conversation
    if user_id not in user_states:
        send_message(chat_id, "Gửi /start để bắt đầu điền báo cáo nhé!")
        return
    
    # Get user state
    state = user_states[user_id]
    question_index = state["question_index"]
    
    # Save answer
    state["answers"].append(text)
    
    # Check if done
    if question_index >= len(QUESTIONS) - 1:
        # Post to topic
        post_to_topic(user_name, chat_id, state["answers"])
        # Clear state
        del user_states[user_id]
    else:
        # Next question
        state["question_index"] += 1
        next_question = QUESTIONS[state["question_index"]]
        send_message(chat_id, next_question)

def handle_callback_query(callback_query):
    """Handle button callback"""
    query_id = callback_query.get("id")
    chat_id = callback_query.get("message", {}).get("chat", {}).get("id")
    user_id = callback_query.get("from", {}).get("id")
    data = callback_query.get("data")
    
    # Answer callback
    url = f"{API_URL}/answerCallbackQuery"
    requests.post(url, json={"callback_query_id": query_id})
    
    if data == "start_report":
        # Initialize user state
        user_states[user_id] = {
            "question_index": 0,
            "answers": []
        }
        
        # Send first question
        send_message(chat_id, f"Bắt đầu nào! 🚀\n\n{QUESTIONS[0]}")

def get_updates(offset=None):
    """Get updates từ Telegram"""
    url = f"{API_URL}/getUpdates"
    params = {"timeout": 30}
    if offset:
        params["offset"] = offset
    
    try:
        response = requests.get(url, params=params, timeout=35)
        return response.json()
    except Exception as e:
        print(f"Error getting updates: {e}")
        return {"ok": False}

def main():
    """Main loop"""
    print("🤖 Daily Standup Bot - Conversation Mode")
    print("📍 Ready to collect reports and post to topic")
    print("=" * 60)
    
    offset = None
    
    while True:
        try:
            result = get_updates(offset)
            
            if not result.get("ok"):
                time.sleep(5)
                continue
            
            updates = result.get("result", [])
            
            for update in updates:
                update_id = update.get("update_id")
                offset = update_id + 1
                
                # Handle message
                if "message" in update:
                    handle_message(update["message"])
                
                # Handle callback query
                if "callback_query" in update:
                    handle_callback_query(update["callback_query"])
            
            time.sleep(0.5)
            
        except KeyboardInterrupt:
            print("\n👋 Stopping bot...")
            break
        except Exception as e:
            print(f"Error in main loop: {e}")
            time.sleep(5)

if __name__ == "__main__":
    main()
