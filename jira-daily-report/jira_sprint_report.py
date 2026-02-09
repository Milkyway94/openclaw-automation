#!/usr/bin/env python3
"""
Jira Sprint Report - Focus on Active Sprint Only
Uses Agile API for accurate sprint data
"""
import requests
from requests.auth import HTTPBasicAuth
import json
from datetime import datetime, timedelta
from collections import defaultdict
import urllib3

# Disable SSL warnings
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Jira configuration
JIRA_URL = "https://jira.apecgroup.net"
JIRA_USER = "apec"
JIRA_PASSWORD = "Itapec*#123"
PROJECT_KEY = "PMSXLIT"
BOARD_ID = "85"  # From board URL rapidView=85

# Telegram configuration
TELEGRAM_BOT_TOKEN = "8305092853:AAFJEMce0TPjU2NTFcmLqbnlGJaXC-ZeU1Q"
TELEGRAM_CHAT_ID = "-1003773551774"
TELEGRAM_TOPIC_ID = "77"  # Jira Report topic

def agile_request(endpoint, params=None):
    """Make authenticated request to Jira Agile API"""
    url = f"{JIRA_URL}/rest/agile/1.0/{endpoint}"
    auth = HTTPBasicAuth(JIRA_USER, JIRA_PASSWORD)
    headers = {"Content-Type": "application/json"}
    
    try:
        response = requests.get(url, auth=auth, headers=headers, params=params, timeout=30, verify=False)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        print(f"Error calling Jira Agile API: {e}")
        return None

def get_active_sprint():
    """Get active sprint information"""
    result = agile_request(f"board/{BOARD_ID}/sprint", {"state": "active"})
    
    if not result:
        return None
    
    sprints = result.get("values", [])
    if not sprints:
        return None
    
    # Return first active sprint
    sprint = sprints[0]
    
    sprint_info = {
        "id": sprint.get("id"),
        "name": sprint.get("name"),
        "state": sprint.get("state"),
        "goal": sprint.get("goal", "")
    }
    
    # Parse dates
    start_date = sprint.get("startDate")
    end_date = sprint.get("endDate")
    
    if start_date:
        start_dt = datetime.fromisoformat(start_date.replace('+07:00', ''))
        sprint_info["start_date"] = start_dt.strftime("%d/%m/%Y")
    
    if end_date:
        end_dt = datetime.fromisoformat(end_date.replace('+07:00', ''))
        days_left = (end_dt.date() - datetime.now().date()).days
        sprint_info["end_date"] = end_dt.strftime("%d/%m/%Y")
        sprint_info["days_left"] = days_left
    
    return sprint_info

def get_sprint_issues(sprint_id, max_results=1000):
    """Get all issues in sprint"""
    result = agile_request(f"sprint/{sprint_id}/issue", {"maxResults": max_results})
    
    if not result:
        return []
    
    return result.get("issues", [])

def group_by_assignee(issues):
    """Group issues by assignee"""
    grouped = defaultdict(list)
    for issue in issues:
        assignee = issue.get("fields", {}).get("assignee")
        assignee_name = assignee.get("displayName", "Unassigned") if assignee else "Unassigned"
        grouped[assignee_name].append(issue)
    return grouped

def generate_sprint_report():
    """Generate Jira report focused on ACTIVE SPRINT only"""
    today = datetime.now().strftime("%d/%m/%Y %H:%M")
    
    # ============================================
    # Get Active Sprint Info
    # ============================================
    sprint_info = get_active_sprint()
    
    if not sprint_info:
        return "⚠️ <b>No active sprint found</b>"
    
    sprint_name = sprint_info.get("name", "Unknown Sprint")
    sprint_id = sprint_info.get("id")
    
    # Report Header with Project + Active Sprint
    report = f"📊 <b>JIRA SPRINT REPORT</b>\n"
    report += f"<i>Generated: {today}</i>\n\n"
    
    report += f"📁 <b>Project:</b> {PROJECT_KEY}\n"
    report += f"🎯 <b>Active Sprint:</b> {sprint_name}\n"
    
    if "start_date" in sprint_info:
        report += f"  • Started: {sprint_info['start_date']}\n"
    if "end_date" in sprint_info:
        report += f"  • Ends: {sprint_info['end_date']}\n"
    if "days_left" in sprint_info:
        days_left = sprint_info["days_left"]
        if days_left > 0:
            report += f"  • Time left: <b>{days_left} days</b>\n"
        elif days_left == 0:
            report += f"  • <b>⚠️ Last day!</b>\n"
        else:
            report += f"  • <b>⚠️ Overdue by {abs(days_left)} days</b>\n"
    
    if sprint_info.get("goal"):
        report += f"  • Goal: {sprint_info['goal']}\n"
    
    report += "\n" + "─" * 40 + "\n\n"
    
    # ============================================
    # Get Sprint Issues
    # ============================================
    print(f"Fetching issues for sprint {sprint_id}...")
    all_sprint_issues = get_sprint_issues(sprint_id)
    print(f"Got {len(all_sprint_issues)} issues")
    
    if not all_sprint_issues:
        return report + "<i>No issues in this sprint</i>"
    
    # ============================================
    # SPRINT STATISTICS
    # ============================================
    
    # Count by status
    status_counts = defaultdict(int)
    done_count = 0
    in_progress_count = 0
    todo_count = 0
    canceled_count = 0
    
    for issue in all_sprint_issues:
        status_name = issue.get("fields", {}).get("status", {}).get("name", "Unknown")
        status_counts[status_name] += 1
        
        # Categorize
        status_lower = status_name.lower()
        if status_lower in ["done", "closed", "resolved"]:
            done_count += 1
        elif status_lower in ["canceled", "cancelled"]:
            canceled_count += 1
        elif status_lower in ["in progress", "in review", "testing", "test ready"]:
            in_progress_count += 1
        elif status_lower in ["to do", "open", "backlog", "new"]:
            todo_count += 1
    
    total_issues = len(all_sprint_issues)
    active_issues = total_issues - canceled_count
    progress_pct = int((done_count / active_issues * 100)) if active_issues > 0 else 0
    
    # Progress bar
    progress_bar = ""
    if active_issues > 0:
        filled = int(progress_pct / 10)
        empty = 10 - filled
        progress_bar = "▓" * filled + "░" * empty
    
    report += f"📊 <b>SPRINT PROGRESS</b>\n\n"
    report += f"<b>Total Issues: {total_issues}</b>"
    if canceled_count > 0:
        report += f" ({active_issues} active, {canceled_count} canceled)"
    report += f"\n{progress_bar} {progress_pct}%\n\n"
    
    report += f"✅ Done: <b>{done_count}</b> ({int(done_count/active_issues*100) if active_issues > 0 else 0}%)\n"
    report += f"🔄 In Progress: <b>{in_progress_count}</b> ({int(in_progress_count/active_issues*100) if active_issues > 0 else 0}%)\n"
    report += f"📋 To Do: <b>{todo_count}</b> ({int(todo_count/active_issues*100) if active_issues > 0 else 0}%)\n"
    
    # Show other statuses if any
    other_statuses = {k: v for k, v in status_counts.items() 
                     if k.lower() not in ["done", "closed", "resolved", "canceled", "cancelled",
                                         "in progress", "in review", "testing", "test ready",
                                         "to do", "open", "backlog", "new"]}
    if other_statuses:
        report += f"\n<b>Other Status:</b>\n"
        for status, count in sorted(other_statuses.items(), key=lambda x: x[1], reverse=True):
            report += f"  • {status}: {count}\n"
    
    report += "\n" + "─" * 40 + "\n\n"
    
    # ============================================
    # BY ASSIGNEE (Sprint Only)
    # ============================================
    report += f"👥 <b>BY ASSIGNEE</b>\n\n"
    
    # Filter out canceled issues for assignee stats
    active_sprint_issues = [i for i in all_sprint_issues if i.get("fields", {}).get("status", {}).get("name", "").lower() not in ["canceled", "cancelled"]]
    
    by_assignee = group_by_assignee(active_sprint_issues)
    sorted_assignees = sorted(by_assignee.items(), key=lambda x: len(x[1]), reverse=True)
    
    for assignee, issues in sorted_assignees:
        total = len(issues)
        done = len([i for i in issues if i.get("fields", {}).get("status", {}).get("name", "").lower() in ["done", "closed", "resolved"]])
        doing = len([i for i in issues if i.get("fields", {}).get("status", {}).get("name", "").lower() in ["in progress", "in review", "testing", "test ready"]])
        todo = len([i for i in issues if i.get("fields", {}).get("status", {}).get("name", "").lower() in ["to do", "open", "backlog", "new"]])
        
        pct = int((done / total * 100)) if total > 0 else 0
        
        # Show mini progress bar for each assignee
        mini_bar_filled = int(pct / 20)
        mini_bar = "▓" * mini_bar_filled + "░" * (5 - mini_bar_filled)
        
        report += f"<b>{assignee}</b>: {total} issues\n"
        report += f"{mini_bar} {pct}%  |  ✅ {done}  🔄 {doing}  📋 {todo}\n\n"
    
    report += "─" * 40 + "\n\n"
    
    # ============================================
    # BUG STATS (Sprint Only)
    # ============================================
    all_bugs = [b for b in all_sprint_issues if b.get("fields", {}).get("issuetype", {}).get("name", "").lower() == "bug"]
    
    open_bugs = [b for b in all_bugs if b.get("fields", {}).get("status", {}).get("name", "").lower() not in ["done", "closed", "resolved", "canceled", "cancelled"]]
    done_bugs = [b for b in all_bugs if b.get("fields", {}).get("status", {}).get("name", "").lower() in ["done", "closed", "resolved"]]
    
    report += f"🐛 <b>BUGS IN SPRINT</b>\n\n"
    report += f"Total: {len(all_bugs)} bugs\n"
    report += f"  ✅ Fixed: {len(done_bugs)}\n"
    report += f"  ⚠️ Open: {len(open_bugs)}\n"
    
    if open_bugs:
        report += f"\n<b>Open Bugs by Status:</b>\n"
        bug_status = defaultdict(int)
        for bug in open_bugs:
            status = bug.get("fields", {}).get("status", {}).get("name", "Unknown")
            bug_status[status] += 1
        for status, count in sorted(bug_status.items(), key=lambda x: x[1], reverse=True):
            report += f"  • {status}: {count}\n"
    
    report += "\n" + "─" * 40 + "\n\n"
    
    # ============================================
    # HIGH PRIORITY (Sprint Only)
    # ============================================
    high_priority = [i for i in all_sprint_issues 
                    if i.get("fields", {}).get("priority", {}).get("name", "").lower() in ["highest", "high"]
                    and i.get("fields", {}).get("status", {}).get("name", "").lower() not in ["done", "closed", "resolved", "canceled", "cancelled"]]
    
    # Sort by priority
    priority_order = {"Highest": 0, "High": 1}
    high_priority.sort(key=lambda x: priority_order.get(x.get("fields", {}).get("priority", {}).get("name", ""), 99))
    
    report += f"⚠️ <b>HIGH PRIORITY ISSUES</b>\n\n"
    
    if high_priority:
        report += f"Total: {len(high_priority)} high priority issues\n\n"
        for issue in high_priority[:5]:
            key = issue.get("key")
            summary = issue.get("fields", {}).get("summary", "")[:60]
            priority = issue.get("fields", {}).get("priority", {}).get("name", "?")
            status = issue.get("fields", {}).get("status", {}).get("name", "Unknown")
            assignee = issue.get("fields", {}).get("assignee")
            assignee_name = assignee.get("displayName", "Unassigned") if assignee else "Unassigned"
            
            priority_icon = "🔴" if priority == "Highest" else "🟠"
            
            report += f"{priority_icon} <b>[{key}]</b> {summary}\n"
            report += f"   {status} • {assignee_name}\n\n"
        
        if len(high_priority) > 5:
            report += f"<i>...and {len(high_priority) - 5} more</i>\n"
    else:
        report += "<i>✅ No high priority issues</i>\n"
    
    return report

def send_telegram_message(text):
    """Send message to Telegram"""
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    data = {
        "chat_id": TELEGRAM_CHAT_ID,
        "message_thread_id": TELEGRAM_TOPIC_ID,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True
    }
    
    try:
        response = requests.post(url, json=data, timeout=10)
        response.raise_for_status()
        print("✅ Report sent successfully to Telegram!")
        return True
    except Exception as e:
        print(f"❌ Error sending to Telegram: {e}")
        return False

def main():
    """Main function"""
    print(f"Generating Jira Sprint Report for {PROJECT_KEY}...")
    
    report = generate_sprint_report()
    print("\n" + "="*50)
    print(report)
    print("="*50 + "\n")
    
    print("Sending to Telegram...")
    send_telegram_message(report)

if __name__ == "__main__":
    main()
