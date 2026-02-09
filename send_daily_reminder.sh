#!/bin/bash

# Daily Standup Reminder Script
# Gửi reminder vào Telegram group FS.XLite.Develop (General chat)

BOT_TOKEN="8305092853:AAFJEMce0TPjU2NTFcmLqbnlGJaXC-ZeU1Q"
CHAT_ID="-1003773551774"

MESSAGE='Các bạn ơi! Anh Mạnh cần các bạn gửi báo cáo trước khi vào meeting nha 😊

📋 Nội dung cần gửi:
1️⃣ Hôm trước bạn làm gì?
2️⃣ Hôm nay bạn làm gì?
3️⃣ Bạn có đúng tiến độ không?
4️⃣ Có vướng mắc gì không?

👇 Click để điền form!'

BUTTON='{"inline_keyboard":[[{"text":"📝 Điền báo cáo","url":"https://milkyway94.github.io/DailyStandupBot/"}]]}'

curl -X POST "https://api.telegram.org/bot${BOT_TOKEN}/sendMessage" \
  -H "Content-Type: application/json" \
  -d "{
    \"chat_id\": \"${CHAT_ID}\",
    \"text\": \"${MESSAGE}\",
    \"reply_markup\": ${BUTTON}
  }"
