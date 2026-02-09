#!/usr/bin/env python3
import requests
from requests.auth import HTTPBasicAuth
import json
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

JIRA_URL = "https://jira.apecgroup.net"
JIRA_USER = "apec"
JIRA_PASSWORD = "Itapec*#123"
PROJECT_KEY = "PMSXLIT"
BOARD_ID = "85"  # From the board URL rapidView=85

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
        print(f"Error: {e}")
        if hasattr(e, 'response') and e.response:
            print(f"Response: {e.response.text}")
        return None

def test_board_info():
    """Get board info"""
    print(f"1. Getting board info for board {BOARD_ID}...")
    
    result = agile_request(f"board/{BOARD_ID}")
    if result:
        print(f"✅ Board found:")
        print(f"  Name: {result.get('name')}")
        print(f"  Type: {result.get('type')}")
        print(f"  ID: {result.get('id')}")
    else:
        print("❌ Could not get board info")
    print()

def test_active_sprints():
    """Get active sprints for board"""
    print(f"2. Getting active sprints for board {BOARD_ID}...")
    
    result = agile_request(f"board/{BOARD_ID}/sprint", {"state": "active"})
    if result:
        sprints = result.get("values", [])
        print(f"✅ Found {len(sprints)} active sprint(s)")
        
        for sprint in sprints:
            print(f"\nSprint: {sprint.get('name')}")
            print(f"  ID: {sprint.get('id')}")
            print(f"  State: {sprint.get('state')}")
            print(f"  Start: {sprint.get('startDate', 'N/A')}")
            print(f"  End: {sprint.get('endDate', 'N/A')}")
            print(f"  Goal: {sprint.get('goal', 'N/A')}")
            
            # Get issues in this sprint
            sprint_id = sprint.get('id')
            if sprint_id:
                print(f"\n  Getting issues for sprint {sprint_id}...")
                issues_result = agile_request(f"sprint/{sprint_id}/issue", {"maxResults": 5})
                if issues_result:
                    total = issues_result.get("total", 0)
                    issues = issues_result.get("issues", [])
                    print(f"  Total issues: {total}")
                    
                    if issues:
                        print(f"  Sample issues:")
                        for issue in issues[:3]:
                            key = issue.get("key")
                            summary = issue.get("fields", {}).get("summary", "")[:60]
                            status = issue.get("fields", {}).get("status", {}).get("name", "")
                            print(f"    [{key}] {summary} - {status}")
    else:
        print("❌ Could not get sprints")
    print()

def test_all_sprints():
    """Get all sprints (including closed)"""
    print(f"3. Getting all sprints for board {BOARD_ID}...")
    
    result = agile_request(f"board/{BOARD_ID}/sprint", {"maxResults": 10})
    if result:
        sprints = result.get("values", [])
        print(f"✅ Found {len(sprints)} sprint(s) total")
        
        for sprint in sprints:
            name = sprint.get('name')
            state = sprint.get('state')
            sprint_id = sprint.get('id')
            print(f"  - {name} ({state}) ID: {sprint_id}")
    else:
        print("❌ Could not get sprints")
    print()

if __name__ == "__main__":
    test_board_info()
    test_active_sprints()
    test_all_sprints()
