#!/usr/bin/env python3
"""
Gmail Auto-Unsubscribe Script
Tự động quét và unsubscribe khỏi newsletters/promotional emails
"""

import os
import re
import base64
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from bs4 import BeautifulSoup
import requests
from urllib.parse import urlparse, parse_qs
import time

# Gmail API scope
SCOPES = ['https://www.googleapis.com/auth/gmail.readonly', 
          'https://www.googleapis.com/auth/gmail.modify']

def get_gmail_service():
    """Xác thực và tạo Gmail service"""
    creds = None
    
    # Token được lưu sau lần đăng nhập đầu tiên
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)
    
    # Nếu không có credentials hợp lệ, đăng nhập
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                'credentials.json', SCOPES,
                redirect_uri='urn:ietf:wg:oauth:2.0:oob')
            
            auth_url, _ = flow.authorization_url(prompt='consent')
            
            print("\n" + "=" * 70)
            print("🔐 AUTHENTICATION REQUIRED")
            print("=" * 70)
            print("\n1. Mở link này trong browser:")
            print(f"\n   {auth_url}\n")
            print("2. Đăng nhập bằng Gmail của anh")
            print("3. Cho phép quyền truy cập")
            print("4. Copy authorization code và paste vào đây\n")
            
            code = input("📋 Nhập authorization code: ").strip()
            
            flow.fetch_token(code=code)
            creds = flow.credentials
        
        # Lưu credentials cho lần sau
        with open('token.json', 'w') as token:
            token.write(creds.to_json())
    
    return build('gmail', 'v1', credentials=creds)

def get_email_body(service, msg_id):
    """Lấy nội dung HTML của email"""
    try:
        message = service.users().messages().get(
            userId='me', id=msg_id, format='full').execute()
        
        payload = message.get('payload', {})
        parts = payload.get('parts', [])
        
        # Tìm phần HTML
        html_content = None
        if parts:
            for part in parts:
                if part.get('mimeType') == 'text/html':
                    html_content = part.get('body', {}).get('data')
                    break
                # Check nested parts
                if 'parts' in part:
                    for subpart in part['parts']:
                        if subpart.get('mimeType') == 'text/html':
                            html_content = subpart.get('body', {}).get('data')
                            break
        else:
            # Email đơn giản không có parts
            if payload.get('mimeType') == 'text/html':
                html_content = payload.get('body', {}).get('data')
        
        if html_content:
            # Decode base64
            html_decoded = base64.urlsafe_b64decode(html_content).decode('utf-8', errors='ignore')
            return html_decoded
        
    except Exception as e:
        print(f"  ⚠️  Lỗi khi lấy email body: {str(e)}")
    
    return None

def find_unsubscribe_link(html_content, headers):
    """Tìm link unsubscribe trong email"""
    if not html_content:
        return None
    
    # 1. Kiểm tra List-Unsubscribe header (chuẩn nhất)
    for header in headers:
        if header['name'].lower() == 'list-unsubscribe':
            value = header['value']
            # Extract URL từ header
            url_match = re.search(r'<(https?://[^>]+)>', value)
            if url_match:
                return url_match.group(1)
    
    # 2. Parse HTML và tìm link
    soup = BeautifulSoup(html_content, 'html.parser')
    
    # Tìm các link chứa "unsubscribe"
    unsubscribe_patterns = [
        r'unsubscribe',
        r'opt-out',
        r'optout',
        r'remove.*subscription',
        r'manage.*preferences'
    ]
    
    for link in soup.find_all('a', href=True):
        href = link['href']
        text = link.get_text().lower()
        
        for pattern in unsubscribe_patterns:
            if re.search(pattern, text, re.IGNORECASE) or re.search(pattern, href, re.IGNORECASE):
                return href
    
    return None

def unsubscribe_via_link(url):
    """Truy cập link unsubscribe"""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        response = requests.get(url, headers=headers, timeout=10, allow_redirects=True)
        
        if response.status_code == 200:
            return True
        else:
            return False
            
    except Exception as e:
        print(f"    ❌ Lỗi khi unsubscribe: {str(e)}")
        return False

def process_promotional_emails(max_emails=None, delete_after=False):
    """Xử lý emails trong tab Quảng cáo"""
    print("🚀 Bắt đầu quét Gmail...")
    print("=" * 60)
    
    service = get_gmail_service()
    
    # Query emails trong category Promotions
    query = 'category:promotions'
    
    try:
        # Lấy tất cả emails (pagination)
        messages = []
        page_token = None
        
        while True:
            if max_emails and len(messages) >= max_emails:
                break
                
            results = service.users().messages().list(
                userId='me', 
                q=query,
                maxResults=500,  # Max per request
                pageToken=page_token
            ).execute()
            
            batch = results.get('messages', [])
            messages.extend(batch)
            
            page_token = results.get('nextPageToken')
            if not page_token:
                break
        
        # Limit nếu có max_emails
        if max_emails:
            messages = messages[:max_emails]
        
        if not messages:
            print("❌ Không tìm thấy email nào trong tab Quảng cáo!")
            return
        
        print(f"📧 Tìm thấy {len(messages)} emails. Bắt đầu xử lý...\n")
        
        unsubscribed_count = 0
        failed_count = 0
        deleted_count = 0
        
        for idx, msg in enumerate(messages, 1):
            msg_id = msg['id']
            
            # Lấy thông tin email
            message = service.users().messages().get(
                userId='me', id=msg_id, format='metadata',
                metadataHeaders=['From', 'Subject', 'List-Unsubscribe']
            ).execute()
            
            headers = message.get('payload', {}).get('headers', [])
            
            # Lấy From và Subject
            sender = next((h['value'] for h in headers if h['name'] == 'From'), 'Unknown')
            subject = next((h['value'] for h in headers if h['name'] == 'Subject'), 'No Subject')
            
            print(f"[{idx}/{len(messages)}] 📬 {sender[:50]}")
            print(f"      📄 {subject[:60]}")
            
            # Lấy nội dung email
            html_content = get_email_body(service, msg_id)
            
            # Tìm link unsubscribe
            unsub_link = find_unsubscribe_link(html_content, headers)
            
            if unsub_link:
                print(f"      🔗 Tìm thấy link: {unsub_link[:70]}...")
                
                # Thử unsubscribe
                if unsubscribe_via_link(unsub_link):
                    print(f"      ✅ Unsubscribe thành công!")
                    unsubscribed_count += 1
                else:
                    print(f"      ⚠️  Không thể unsubscribe tự động")
                    failed_count += 1
            else:
                print(f"      ⚠️  Không tìm thấy link unsubscribe")
                failed_count += 1
            
            # Xóa email nếu được yêu cầu
            if delete_after:
                try:
                    service.users().messages().trash(userId='me', id=msg_id).execute()
                    print(f"      🗑️  Đã xóa email")
                    deleted_count += 1
                except Exception as e:
                    print(f"      ⚠️  Không thể xóa: {str(e)}")
            
            print()
            
            # Delay để tránh spam
            time.sleep(1)
        
        print("=" * 60)
        print(f"🎉 HOÀN THÀNH!")
        print(f"✅ Unsubscribed: {unsubscribed_count}")
        print(f"⚠️  Failed: {failed_count}")
        if delete_after:
            print(f"🗑️  Deleted: {deleted_count}")
        print(f"📊 Tổng cộng: {len(messages)} emails đã xử lý")
        
    except Exception as e:
        print(f"❌ Lỗi: {str(e)}")

if __name__ == '__main__':
    print("\n🌌 Gmail Auto-Unsubscribe & Delete by Milkyway\n")
    
    # Xử lý TẤT CẢ emails và xóa luôn
    process_promotional_emails(max_emails=None, delete_after=True)
