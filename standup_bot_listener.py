#!/usr/bin/env python3
"""
Daily Standup Bot Listener
Nhận data từ Telegram Web App và post vào topic Daily Meeting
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

def send_to_topic(report_data):
    """Gửi báo cáo vào topic Daily Meeting"""
    # Format message
    user = report_data.get('user', 'Unknown')
    date = report_data.get('date', datetime.now().strftime('%Y-%m-%d'))
    project = report_data.get('project', 'Unknown')
    yesterday = report_data.get('yesterday', '')
    today = report_data.get('today', '')
    ontrack = report_data.get('ontrack', 'unknown')
    blockers = report_data.get('blockers', 'Không có')
    
    # Status icon
    status_icon = "✅" if ontrack == "yes" else "⚠️"
    
    message = f"""📊 **Daily Standup Report**

👤 **Người báo cáo:** {user}
📅 **Ngày:** {date}
📁 **Dự án:** {project}

**1️⃣ Hôm trước làm gì?**
{yesterday}

**2️⃣ Hôm nay làm gì?**
{today}

**3️⃣ Tiến độ:** {status_icon} {"Đúng tiến độ" if ontrack == "yes" else "Chậm tiến độ"}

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
            print(f"✅ Sent report for {user} to topic")
            return True
        else:
            print(f"❌ Failed to send: {result}")
            return False
    except Exception as e:
        print(f"❌ Error sending to topic: {e}")
        return False

def process_web_app_data(update):
    """Xử lý web app data từ update"""
    try:
        message = update.get("message", {})
        web_app_data = message.get("web_app_data", {})
        
        if not web_app_data:
            return False
        
        data_str = web_app_data.get("data", "{}")
        report_data = json.loads(data_str)
        
        print(f"📝 Received report from: {report_data.get('user', 'Unknown')}")
        
        # Send to topic
        return send_to_topic(report_data)
        
    except Exception as e:
        print(f"Error processing web app data: {e}")
        return False

def main():
    """Main loop"""
    print("🤖 Daily Standup Bot Listener started")
    print(f"📍 Listening for reports to post to topic {THREAD_ID}")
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
                
                # Check for web_app_data
                if "message" in update and "web_app_data" in update["message"]:
                    process_web_app_data(update)
            
            # Small delay to avoid hammering API
            time.sleep(0.5)
            
        except KeyboardInterrupt:
            print("\n👋 Stopping listener...")
            break
        except Exception as e:
            print(f"Error in main loop: {e}")
            time.sleep(5)

if __name__ == "__main__":
    main()
