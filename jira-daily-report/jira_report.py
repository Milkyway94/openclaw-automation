#!/usr/bin/env python3
import requests
from requests.auth import HTTPBasicAuth
import json
from datetime import datetime, timedelta
import os

# Jira configuration
JIRA_URL = "https://jira.apecgroup.net"
JIRA_USER = "apec"
JIRA_PASSWORD = "Itapec*#123"

# Telegram configuration
TELEGRAM_BOT_TOKEN = "8305092853:AAFJEMce0TPjU2NTFcmLqbnlGJaXC-ZeU1Q"
TELEGRAM_CHAT_ID = "-1003773551774"
TELEGRAM_TOPIC_ID = os.environ.get("TELEGRAM_TOPIC_ID", "")  # Will be set after creating topic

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

def get_issues_by_jql(jql):
    """Query issues using JQL"""
    params = {
        "jql": jql,
        "maxResults": 100,
        "fields": "summary,status,assignee,priority,duedate,updated,resolutiondate,customfield_10016"  # customfield_10016 is Story Points
    }
    
    result = jira_request("search", params)
    return result.get("issues", []) if result else []

def format_issue(issue):
    """Format single issue for display"""
    key = issue.get("key", "???")
    fields = issue.get("fields", {})
    summary = fields.get("summary", "No summary")
    assignee = fields.get("assignee")
    assignee_name = assignee.get("displayName", "Unassigned") if assignee else "Unassigned"
    
    return f"[{key}] {summary} - {assignee_name}"

def get_sprint_info(project_key):
    """Get current sprint information"""
    # Try to get active sprint
    # Note: This might need adjustment based on your Jira setup
    jql = f'project = {project_key} AND sprint in openSprints()'
    issues = get_issues_by_jql(jql)
    
    if not issues:
        return None
    
    # Try to extract sprint info from first issue
    # This is a simplified version - might need customization
    return {
        "name": "Current Sprint",
        "total_issues": len(issues)
    }

def generate_daily_report(project_key="PMSXLIT"):
    """Generate daily Jira report focused on yesterday's work and sprint stats"""
    today = datetime.now().strftime("%d/%m/%Y")
    yesterday_str = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
    
    # Build JQL queries
    project_filter = f"project = {project_key} AND " if project_key else ""
    
    # 1. In Progress issues
    in_progress_jql = f'{project_filter}status = "In Progress" ORDER BY priority DESC'
    in_progress = get_issues_by_jql(in_progress_jql)
    
    # 2. Overdue issues
    overdue_jql = f'{project_filter}duedate < now() AND status != Done AND status != Closed ORDER BY duedate ASC'
    overdue = get_issues_by_jql(overdue_jql)
    
    # 3. Blocked issues (assuming you have a "Blocked" status or flag)
    blocked_jql = f'{project_filter}status = Blocked ORDER BY priority DESC'
    blocked = get_issues_by_jql(blocked_jql)
    
    # 4. Completed yesterday
    completed_jql = f'{project_filter}status changed to (Done, Resolved, Closed) DURING ({yesterday}, now()) ORDER BY updated DESC'
    completed = get_issues_by_jql(completed_jql)
    
    # 5. Unassigned To Do
    unassigned_jql = f'{project_filter}status = "To Do" AND assignee is EMPTY ORDER BY priority DESC'
    unassigned = get_issues_by_jql(unassigned_jql)
    
    # 6. Sprint overview (all open issues)
    open_jql = f'{project_filter}status not in (Done, Closed, Resolved) ORDER BY priority DESC'
    all_open = get_issues_by_jql(open_jql)
    
    done_jql = f'{project_filter}status in (Done, Closed, Resolved) AND resolved >= -30d'
    all_done = get_issues_by_jql(done_jql)
    
    # Build report
    report = f"📊 <b>JIRA DAILY REPORT - {today}</b>\n\n"
    
    # Sprint Overview
    total_issues = len(all_open) + len(all_done)
    done_count = len(all_done)
    progress_pct = int((done_count / total_issues * 100)) if total_issues > 0 else 0
    
    report += f"🎯 <b>Overview</b>\n"
    report += f"Total: {total_issues} issues | Done: {done_count} ({progress_pct}%)\n"
    report += f"Open: {len(all_open)} issues\n\n"
    
    # In Progress
    report += f"🏃 <b>IN PROGRESS ({len(in_progress)})</b>\n"
    if in_progress:
        for issue in in_progress[:10]:  # Show max 10
            report += f"{format_issue(issue)}\n"
        if len(in_progress) > 10:
            report += f"<i>...and {len(in_progress) - 10} more</i>\n"
    else:
        report += "<i>No issues in progress</i>\n"
    report += "\n"
    
    # Risks & Blockers
    risk_count = len(overdue) + len(blocked)
    report += f"⚠️ <b>RISKS & BLOCKERS ({risk_count})</b>\n"
    if overdue:
        report += f"<b>Overdue ({len(overdue)}):</b>\n"
        for issue in overdue[:5]:
            fields = issue.get("fields", {})
            due = fields.get("duedate", "")
            if due:
                due_date = datetime.strptime(due, "%Y-%m-%d")
                days_overdue = (datetime.now() - due_date).days
                report += f"{format_issue(issue)} - <b>{days_overdue}d overdue</b>\n"
    if blocked:
        report += f"<b>Blocked ({len(blocked)}):</b>\n"
        for issue in blocked[:5]:
            report += f"{format_issue(issue)}\n"
    if not overdue and not blocked:
        report += "<i>No risks or blockers</i>\n"
    report += "\n"
    
    # Completed Yesterday
    report += f"✅ <b>COMPLETED YESTERDAY ({len(completed)})</b>\n"
    if completed:
        for issue in completed[:10]:
            report += f"{format_issue(issue)}\n"
        if len(completed) > 10:
            report += f"<i>...and {len(completed) - 10} more</i>\n"
    else:
        report += "<i>No issues completed</i>\n"
    report += "\n"
    
    # Unassigned
    report += f"📝 <b>UNASSIGNED ({len(unassigned)})</b>\n"
    if unassigned:
        for issue in unassigned[:10]:
            report += f"{format_issue(issue)}\n"
        if len(unassigned) > 10:
            report += f"<i>...and {len(unassigned) - 10} more</i>\n"
    else:
        report += "<i>All issues assigned</i>\n"
    
    return report

def send_telegram_message(text):
    """Send message to Telegram"""
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    data = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True
    }
    
    if TELEGRAM_TOPIC_ID:
        data["message_thread_id"] = TELEGRAM_TOPIC_ID
    
    try:
        response = requests.post(url, json=data, timeout=10)
        response.raise_for_status()
        print("Report sent successfully!")
        return True
    except Exception as e:
        print(f"Error sending to Telegram: {e}")
        return False

def main():
    """Main function"""
    print("Generating Jira Daily Report...")
    
    # You can specify project key here or leave empty for all projects
    project_key = os.environ.get("JIRA_PROJECT_KEY", "")
    
    report = generate_daily_report(project_key)
    print(report)
    
    print("\nSending to Telegram...")
    send_telegram_message(report)

if __name__ == "__main__":
    main()
