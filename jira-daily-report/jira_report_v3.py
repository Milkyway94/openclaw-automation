#!/usr/bin/env python3
import requests
from requests.auth import HTTPBasicAuth
import json
from datetime import datetime, timedelta
from collections import defaultdict
import os
import urllib3

# Disable SSL warnings
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Jira configuration
JIRA_URL = "https://jira.apecgroup.net"
JIRA_USER = "apec"
JIRA_PASSWORD = "Itapec*#123"
PROJECT_KEY = "PMSXLIT"

# Telegram configuration
TELEGRAM_BOT_TOKEN = "8305092853:AAFJEMce0TPjU2NTFcmLqbnlGJaXC-ZeU1Q"
TELEGRAM_CHAT_ID = "-1003773551774"
TELEGRAM_TOPIC_ID = "77"  # Jira Report topic

def jira_request(endpoint, params=None):
    """Make authenticated request to Jira API"""
    url = f"{JIRA_URL}/rest/api/2/{endpoint}"
    auth = HTTPBasicAuth(JIRA_USER, JIRA_PASSWORD)
    headers = {"Content-Type": "application/json"}
    
    try:
        response = requests.get(url, auth=auth, headers=headers, params=params, timeout=30, verify=False)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        print(f"Error calling Jira API: {e}")
        return None

def get_issues_by_jql(jql, max_results=1000, fields=None):
    """Query issues using JQL"""
    if fields is None:
        fields = "summary,status,assignee,priority,issuetype,created,updated,resolutiondate"
    
    params = {
        "jql": jql,
        "maxResults": max_results,
        "fields": fields
    }
    
    result = jira_request("search", params)
    return result.get("issues", []) if result else []

def get_active_sprint_info(project_key):
    """Get current active sprint information"""
    # Query issues in active sprint
    jql = f'project = {project_key} AND sprint in openSprints()'
    issues = get_issues_by_jql(jql, max_results=1, fields="summary,customfield_10020")
    
    if not issues:
        return None
    
    # Extract sprint from customfield (usually customfield_10020 for sprints)
    sprint_field = issues[0].get("fields", {}).get("customfield_10020")
    
    if sprint_field and len(sprint_field) > 0:
        sprint = sprint_field[0] if isinstance(sprint_field, list) else sprint_field
        
        if isinstance(sprint, dict):
            sprint_name = sprint.get("name", "Current Sprint")
            sprint_id = sprint.get("id")
            start_date = sprint.get("startDate")
            end_date = sprint.get("endDate")
            
            sprint_info = {
                "name": sprint_name,
                "id": sprint_id
            }
            
            if start_date:
                start_dt = datetime.strptime(start_date.split("T")[0], "%Y-%m-%d")
                sprint_info["start_date"] = start_dt.strftime("%d/%m/%Y")
            
            if end_date:
                end_dt = datetime.strptime(end_date.split("T")[0], "%Y-%m-%d")
                days_left = (end_dt - datetime.now()).days
                sprint_info["end_date"] = end_dt.strftime("%d/%m/%Y")
                sprint_info["days_left"] = days_left
            
            return sprint_info
        elif isinstance(sprint, str):
            return {"name": sprint}
    
    return None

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
    today = datetime.now().strftime("%d/%m/%Y")
    
    # ============================================
    # Get Active Sprint Info First
    # ============================================
    sprint_info = get_active_sprint_info(PROJECT_KEY)
    
    if not sprint_info:
        return "⚠️ <b>No active sprint found</b>"
    
    sprint_name = sprint_info.get("name", "Unknown Sprint")
    
    # Report Header with Project + Active Sprint
    report = f"📊 <b>JIRA SPRINT REPORT - {today}</b>\n\n"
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
    
    report += "\n" + "─" * 40 + "\n\n"
    
    # ============================================
    # SPRINT STATISTICS (Active Sprint Only)
    # ============================================
    
    # Base JQL for active sprint
    sprint_jql = f'project = {PROJECT_KEY} AND sprint in openSprints()'
    
    # All issues in sprint
    all_sprint_issues = get_issues_by_jql(sprint_jql)
    
    # Count by status
    status_counts = defaultdict(int)
    done_count = 0
    in_progress_count = 0
    todo_count = 0
    
    for issue in all_sprint_issues:
        status_name = issue.get("fields", {}).get("status", {}).get("name", "Unknown")
        status_counts[status_name] += 1
        
        # Categorize
        if status_name.lower() in ["done", "closed", "resolved"]:
            done_count += 1
        elif status_name.lower() in ["in progress", "in review", "testing"]:
            in_progress_count += 1
        elif status_name.lower() in ["to do", "open", "backlog"]:
            todo_count += 1
    
    total_issues = len(all_sprint_issues)
    progress_pct = int((done_count / total_issues * 100)) if total_issues > 0 else 0
    
    # Progress bar
    progress_bar = ""
    if total_issues > 0:
        filled = int(progress_pct / 10)
        empty = 10 - filled
        progress_bar = "▓" * filled + "░" * empty
    
    report += f"📊 <b>SPRINT PROGRESS</b>\n\n"
    report += f"<b>Total Issues: {total_issues}</b>\n"
    report += f"{progress_bar} {progress_pct}%\n\n"
    report += f"✅ Done: <b>{done_count}</b> ({int(done_count/total_issues*100) if total_issues > 0 else 0}%)\n"
    report += f"🔄 In Progress: <b>{in_progress_count}</b> ({int(in_progress_count/total_issues*100) if total_issues > 0 else 0}%)\n"
    report += f"📋 To Do: <b>{todo_count}</b> ({int(todo_count/total_issues*100) if total_issues > 0 else 0}%)\n"
    
    # Show other statuses if any
    other_statuses = {k: v for k, v in status_counts.items() 
                     if k.lower() not in ["done", "closed", "resolved", "in progress", "in review", "testing", "to do", "open", "backlog"]}
    if other_statuses:
        report += "\n<b>Other Status:</b>\n"
        for status, count in sorted(other_statuses.items(), key=lambda x: x[1], reverse=True):
            report += f"  • {status}: {count}\n"
    
    report += "\n" + "─" * 40 + "\n\n"
    
    # ============================================
    # BY ASSIGNEE (Sprint Only)
    # ============================================
    report += f"👥 <b>BY ASSIGNEE (This Sprint)</b>\n\n"
    
    by_assignee = group_by_assignee(all_sprint_issues)
    sorted_assignees = sorted(by_assignee.items(), key=lambda x: len(x[1]), reverse=True)
    
    for assignee, issues in sorted_assignees:
        total = len(issues)
        done = len([i for i in issues if i.get("fields", {}).get("status", {}).get("name", "").lower() in ["done", "closed", "resolved"]])
        doing = len([i for i in issues if i.get("fields", {}).get("status", {}).get("name", "").lower() in ["in progress", "in review", "testing"]])
        todo = len([i for i in issues if i.get("fields", {}).get("status", {}).get("name", "").lower() in ["to do", "open", "backlog"]])
        
        pct = int((done / total * 100)) if total > 0 else 0
        report += f"<b>{assignee}</b>: {total} issues ({pct}% done)\n"
        report += f"  ✅ {done}  |  🔄 {doing}  |  📋 {todo}\n\n"
    
    report += "─" * 40 + "\n\n"
    
    # ============================================
    # BUG STATS (Sprint Only)
    # ============================================
    bug_jql = f'{sprint_jql} AND type = Bug'
    all_bugs = get_issues_by_jql(bug_jql)
    
    open_bugs = [b for b in all_bugs if b.get("fields", {}).get("status", {}).get("name", "").lower() not in ["done", "closed", "resolved"]]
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
    high_priority_jql = f'{sprint_jql} AND priority in (Highest, High) AND status not in (Done, Closed, Resolved) ORDER BY priority DESC'
    high_priority = get_issues_by_jql(high_priority_jql, max_results=10)
    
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
            
            report += f"🔴 <b>[{key}]</b> {summary}\n"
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
    print(f"Generating Jira Sprint Report for project {PROJECT_KEY}...")
    
    report = generate_sprint_report()
    print("\n" + "="*50)
    print(report)
    print("="*50 + "\n")
    
    print("Sending to Telegram...")
    send_telegram_message(report)

if __name__ == "__main__":
    main()
