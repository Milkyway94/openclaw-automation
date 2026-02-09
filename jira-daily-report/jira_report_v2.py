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

def get_sprint_info(project_key):
    """Get current active sprint information"""
    # Query issues in active sprint
    jql = f'project = {project_key} AND sprint in openSprints()'
    issues = get_issues_by_jql(jql, max_results=1, fields="summary,customfield_10020")
    
    if not issues:
        return None
    
    # Extract sprint from customfield (usually customfield_10020 for sprints)
    # This might vary based on Jira configuration
    sprint_field = issues[0].get("fields", {}).get("customfield_10020")
    
    if sprint_field and len(sprint_field) > 0:
        sprint = sprint_field[0] if isinstance(sprint_field, list) else sprint_field
        
        # Sprint info might be in different formats
        # Try to parse sprint name and dates if available
        if isinstance(sprint, dict):
            sprint_name = sprint.get("name", "Current Sprint")
            start_date = sprint.get("startDate")
            end_date = sprint.get("endDate")
            
            sprint_info = {"name": sprint_name}
            
            if end_date:
                end_dt = datetime.strptime(end_date.split("T")[0], "%Y-%m-%d")
                days_left = (end_dt - datetime.now()).days
                sprint_info["end_date"] = end_dt.strftime("%d/%m/%Y")
                sprint_info["days_left"] = days_left
            
            if start_date:
                start_dt = datetime.strptime(start_date.split("T")[0], "%Y-%m-%d")
                sprint_info["start_date"] = start_dt.strftime("%d/%m/%Y")
            
            return sprint_info
        elif isinstance(sprint, str):
            # Sprint might be a string, try to extract name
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

def generate_daily_report():
    """Generate daily Jira report - focus on yesterday's work"""
    today = datetime.now().strftime("%d/%m/%Y")
    yesterday_date = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
    
    report = f"📊 <b>JIRA DAILY REPORT - {today}</b>\n"
    report += f"<b>Project: {PROJECT_KEY}</b>\n\n"
    
    # ============================================
    # SECTION 1: YESTERDAY'S WORK
    # ============================================
    report += "📅 <b>YESTERDAY'S WORK ({yesterday})</b>\n\n".replace("{yesterday}", yesterday_date)
    
    # 1.1 Issues Created Yesterday
    today_str = datetime.now().strftime("%Y-%m-%d")
    created_jql = f'project = {PROJECT_KEY} AND created >= "{yesterday_date}" AND created < "{today_str}"'
    created = get_issues_by_jql(created_jql)
    report += f"🆕 <b>Created: {len(created)}</b>\n"
    if created:
        by_assignee = group_by_assignee(created)
        for assignee, issues in sorted(by_assignee.items()):
            report += f"  • {assignee}: {len(issues)}\n"
    else:
        report += "  <i>None</i>\n"
    report += "\n"
    
    # 1.2 Issues Resolved Yesterday
    resolved_jql = f'project = {PROJECT_KEY} AND resolved >= "{yesterday_date}" AND resolved < "{today_str}"'
    resolved = get_issues_by_jql(resolved_jql)
    report += f"✅ <b>Resolved: {len(resolved)}</b>\n"
    if resolved:
        by_assignee = group_by_assignee(resolved)
        for assignee, issues in sorted(by_assignee.items()):
            report += f"  • {assignee}: {len(issues)}\n"
            # Show first 3 issues
            for issue in issues[:3]:
                key = issue.get("key")
                summary = issue.get("fields", {}).get("summary", "")[:60]
                report += f"    - [{key}] {summary}\n"
            if len(issues) > 3:
                report += f"    <i>...and {len(issues) - 3} more</i>\n"
    else:
        report += "  <i>None</i>\n"
    report += "\n"
    
    # 1.3 Bugs Test Pass Yesterday (status changed to "Done" or "Closed")
    # Use resolved date instead of status changed
    test_pass_jql = f'project = {PROJECT_KEY} AND type = Bug AND resolved >= "{yesterday_date}" AND resolved < "{today_str}"'
    test_pass = get_issues_by_jql(test_pass_jql)
    report += f"🧪 <b>Bugs Test Pass: {len(test_pass)}</b>\n"
    if test_pass:
        for issue in test_pass[:5]:
            key = issue.get("key")
            summary = issue.get("fields", {}).get("summary", "")[:60]
            assignee = issue.get("fields", {}).get("assignee")
            assignee_name = assignee.get("displayName", "Unassigned") if assignee else "Unassigned"
            report += f"  • [{key}] {summary} - {assignee_name}\n"
        if len(test_pass) > 5:
            report += f"  <i>...and {len(test_pass) - 5} more</i>\n"
    else:
        report += "  <i>None</i>\n"
    report += "\n"
    
    # 1.4 Bugs Reopened Yesterday
    reopened_jql = f'project = {PROJECT_KEY} AND type = Bug AND status = Reopened AND updated >= "{yesterday_date}" AND updated < "{today_str}"'
    reopened = get_issues_by_jql(reopened_jql)
    report += f"🔄 <b>Bugs Reopened: {len(reopened)}</b>\n"
    if reopened:
        for issue in reopened[:5]:
            key = issue.get("key")
            summary = issue.get("fields", {}).get("summary", "")[:60]
            assignee = issue.get("fields", {}).get("assignee")
            assignee_name = assignee.get("displayName", "Unassigned") if assignee else "Unassigned"
            report += f"  • [{key}] {summary} - {assignee_name}\n"
        if len(reopened) > 5:
            report += f"  <i>...and {len(reopened) - 5} more</i>\n"
    else:
        report += "  <i>None</i>\n"
    report += "\n"
    
    # ============================================
    # SECTION 2: SPRINT OVERVIEW
    # ============================================
    report += "🎯 <b>SPRINT OVERVIEW</b>\n\n"
    
    # 2.0 Sprint Info
    sprint_info = get_sprint_info(PROJECT_KEY)
    if sprint_info:
        sprint_name = sprint_info.get("name", "Current Sprint")
        report += f"📌 <b>Sprint:</b> {sprint_name}\n"
        
        if "start_date" in sprint_info:
            report += f"  • Start: {sprint_info['start_date']}\n"
        if "end_date" in sprint_info:
            report += f"  • End: {sprint_info['end_date']}\n"
        if "days_left" in sprint_info:
            days_left = sprint_info["days_left"]
            if days_left > 0:
                report += f"  • Time left: <b>{days_left} days</b>\n"
            elif days_left == 0:
                report += f"  • Time left: <b>Last day!</b>\n"
            else:
                report += f"  • Status: <b>Overdue by {abs(days_left)} days</b>\n"
        report += "\n"
    
    # 2.1 Total Project Stats
    all_open_jql = f'project = {PROJECT_KEY} AND status not in (Done, Closed, Resolved)'
    all_open = get_issues_by_jql(all_open_jql)
    
    all_done_jql = f'project = {PROJECT_KEY} AND status in (Done, Closed, Resolved) AND resolved >= -30d'
    all_done = get_issues_by_jql(all_done_jql)
    
    total = len(all_open) + len(all_done)
    done_count = len(all_done)
    progress_pct = int((done_count / total * 100)) if total > 0 else 0
    
    report += f"📈 <b>Total: {total} issues</b>\n"
    report += f"  • Done (30d): {done_count} ({progress_pct}%)\n"
    report += f"  • Open: {len(all_open)}\n\n"
    
    # 2.2 By Assignee (Active issues)
    report += "👥 <b>By Assignee (Open Issues):</b>\n"
    by_assignee = group_by_assignee(all_open)
    # Sort by number of issues desc
    sorted_assignees = sorted(by_assignee.items(), key=lambda x: len(x[1]), reverse=True)
    for assignee, issues in sorted_assignees[:10]:
        in_progress = len([i for i in issues if i.get("fields", {}).get("status", {}).get("name") == "In Progress"])
        todo = len([i for i in issues if i.get("fields", {}).get("status", {}).get("name") == "To Do"])
        report += f"  • <b>{assignee}</b>: {len(issues)} ({in_progress} doing, {todo} todo)\n"
    if len(sorted_assignees) > 10:
        report += f"  <i>...and {len(sorted_assignees) - 10} more</i>\n"
    report += "\n"
    
    # 2.3 Bug Stats (exclude Cancelled)
    all_bugs_jql = f'project = {PROJECT_KEY} AND type = Bug AND status not in (Done, Closed, Resolved, Canceled, Cancelled)'
    all_bugs = get_issues_by_jql(all_bugs_jql)
    
    report += f"🐛 <b>Active Bugs: {len(all_bugs)}</b>\n"
    if all_bugs:
        by_status = defaultdict(int)
        for bug in all_bugs:
            status = bug.get("fields", {}).get("status", {}).get("name", "Unknown")
            by_status[status] += 1
        for status, count in sorted(by_status.items(), key=lambda x: x[1], reverse=True):
            report += f"  • {status}: {count}\n"
    report += "\n"
    
    # 2.4 Top Priorities
    high_priority_jql = f'project = {PROJECT_KEY} AND priority in (Highest, High) AND status not in (Done, Closed, Resolved) ORDER BY priority DESC'
    high_priority = get_issues_by_jql(high_priority_jql, max_results=10)
    report += f"⚠️ <b>High Priority Issues: {len(high_priority)}</b>\n"
    if high_priority:
        for issue in high_priority[:5]:
            key = issue.get("key")
            summary = issue.get("fields", {}).get("summary", "")[:50]
            priority = issue.get("fields", {}).get("priority", {}).get("name", "?")
            assignee = issue.get("fields", {}).get("assignee")
            assignee_name = assignee.get("displayName", "Unassigned") if assignee else "Unassigned"
            report += f"  • [{key}] {summary} - {assignee_name}\n"
        if len(high_priority) > 5:
            report += f"  <i>...and {len(high_priority) - 5} more</i>\n"
    else:
        report += "  <i>None</i>\n"
    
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
    print(f"Generating Jira Daily Report for project {PROJECT_KEY}...")
    
    report = generate_daily_report()
    print("\n" + "="*50)
    print(report)
    print("="*50 + "\n")
    
    print("Sending to Telegram...")
    send_telegram_message(report)

if __name__ == "__main__":
    main()
