#!/usr/bin/env python3
"""
Multi-Project Jira Sprint Report
Generates sprint reports for all enabled projects
"""
import sys
from pathlib import Path

# Add scripts dir to path
sys.path.insert(0, str(Path(__file__).parent))

from projects_config import get_config
import requests
from requests.auth import HTTPBasicAuth
from datetime import datetime
from collections import defaultdict
import urllib3

# Disable SSL warnings
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


def agile_request(url, username, password, endpoint, params=None):
    """Make authenticated request to Jira Agile API"""
    full_url = f"{url}/rest/agile/1.0/{endpoint}"
    auth = HTTPBasicAuth(username, password)
    headers = {"Content-Type": "application/json"}
    
    try:
        response = requests.get(full_url, auth=auth, headers=headers, params=params, timeout=30, verify=False)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        print(f"Error calling Jira Agile API: {e}")
        return None


def generate_sprint_report(project):
    """Generate Jira sprint report for a project"""
    print(f"Generating report for {project.name}...")
    
    if not project.jira_enabled:
        print(f"  Jira disabled for {project.id}")
        return None
    
    # Get active sprint
    result = agile_request(
        project.jira_url,
        project.jira_username,
        project.jira_password,
        f"board/{project.jira_board_id}/sprint",
        {"state": "active"}
    )
    
    if not result or not result.get("values"):
        return f"⚠️ <b>No active sprint found for {project.name}</b>"
    
    sprint = result["values"][0]
    sprint_name = sprint.get("name", "Unknown Sprint")
    sprint_id = sprint.get("id")
    
    # Build report header
    today = datetime.now().strftime("%d/%m/%Y %H:%M")
    report = f"📊 <b>JIRA SPRINT REPORT</b>\n"
    report += f"<i>Generated: {today}</i>\n\n"
    report += f"📁 <b>Project:</b> {project.jira_project_key}\n"
    report += f"🎯 <b>Active Sprint:</b> {sprint_name}\n"
    
    # Sprint dates
    start_date = sprint.get("startDate")
    end_date = sprint.get("endDate")
    
    if start_date:
        start_dt = datetime.fromisoformat(start_date.replace('+07:00', ''))
        report += f"  • Started: {start_dt.strftime('%d/%m/%Y')}\n"
    
    if end_date:
        end_dt = datetime.fromisoformat(end_date.replace('+07:00', ''))
        days_left = (end_dt.date() - datetime.now().date()).days
        report += f"  • Ends: {end_dt.strftime('%d/%m/%Y')}\n"
        
        if days_left > 0:
            report += f"  • Time left: <b>{days_left} days</b>\n"
        elif days_left == 0:
            report += f"  • <b>⚠️ Last day!</b>\n"
        else:
            report += f"  • <b>⚠️ Overdue by {abs(days_left)} days</b>\n"
    
    report += "\n" + "─" * 40 + "\n\n"
    
    # Get sprint issues (simplified for multi-project)
    issues_result = agile_request(
        project.jira_url,
        project.jira_username,
        project.jira_password,
        f"sprint/{sprint_id}/issue",
        {"maxResults": 1000}
    )
    
    if not issues_result:
        return report + "<i>Unable to fetch sprint issues</i>"
    
    issues = issues_result.get("issues", [])
    
    # Calculate stats
    status_counts = defaultdict(int)
    done_count = 0
    in_progress_count = 0
    todo_count = 0
    canceled_count = 0
    
    for issue in issues:
        status_name = issue.get("fields", {}).get("status", {}).get("name", "Unknown")
        status_counts[status_name] += 1
        
        status_lower = status_name.lower()
        if status_lower in ["done", "closed", "resolved"]:
            done_count += 1
        elif status_lower in ["canceled", "cancelled"]:
            canceled_count += 1
        elif status_lower in ["in progress", "in review", "testing", "test ready"]:
            in_progress_count += 1
        elif status_lower in ["to do", "open", "backlog", "new"]:
            todo_count += 1
    
    total_issues = len(issues)
    active_issues = total_issues - canceled_count
    progress_pct = int((done_count / active_issues * 100)) if active_issues > 0 else 0
    
    # Progress bar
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
    
    return report


def send_telegram_message(bot_token, chat_id, topic_id, text):
    """Send message to Telegram"""
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    data = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True
    }
    
    if topic_id:
        data["message_thread_id"] = topic_id
    
    try:
        response = requests.post(url, json=data, timeout=10)
        response.raise_for_status()
        return True
    except Exception as e:
        print(f"Error sending to Telegram: {e}")
        return False


def main():
    """Main function - generate reports for all projects"""
    config = get_config()
    
    print(f"Loaded {len(config.projects)} projects")
    
    for project_id, project in config.projects.items():
        if not project.enabled:
            print(f"Skipping disabled project: {project_id}")
            continue
        
        if not project.jira_report_config.get('enabled', False):
            print(f"Jira report disabled for: {project_id}")
            continue
        
        print(f"\n{'='*50}")
        print(f"Processing: {project.name}")
        print(f"{'='*50}")
        
        report = generate_sprint_report(project)
        
        if report:
            print(report)
            print("\nSending to Telegram...")
            
            topic_id = project.get_topic_id('jira_report')
            success = send_telegram_message(
                project.bot_token,
                project.telegram_chat_id,
                topic_id,
                report
            )
            
            if success:
                print(f"✅ Report sent for {project.name}")
            else:
                print(f"❌ Failed to send report for {project.name}")
        else:
            print(f"❌ Failed to generate report for {project.name}")


if __name__ == "__main__":
    main()
