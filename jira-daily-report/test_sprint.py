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
        print(f"Error: {e}")
        return None

def test_project_issues():
    """Test if we can get project issues"""
    print(f"1. Testing project issues for {PROJECT_KEY}...")
    
    params = {
        "jql": f'project = {PROJECT_KEY}',
        "maxResults": 5,
        "fields": "summary,status"
    }
    
    result = jira_request("search", params)
    if result:
        total = result.get("total", 0)
        print(f"✅ Found {total} total issues in project {PROJECT_KEY}")
        
        issues = result.get("issues", [])
        if issues:
            print("\nSample issues:")
            for issue in issues[:3]:
                key = issue.get("key")
                summary = issue.get("fields", {}).get("summary", "")[:60]
                status = issue.get("fields", {}).get("status", {}).get("name", "")
                print(f"  [{key}] {summary} - {status}")
    else:
        print(f"❌ No issues found or error occurred")
    print()

def test_sprint_query():
    """Test sprint query"""
    print(f"2. Testing sprint query...")
    
    params = {
        "jql": f'project = {PROJECT_KEY} AND sprint in openSprints()',
        "maxResults": 5,
        "fields": "summary,customfield_10020,customfield_10010,customfield_10001"
    }
    
    result = jira_request("search", params)
    if result:
        total = result.get("total", 0)
        print(f"✅ Found {total} issues in open sprints")
        
        issues = result.get("issues", [])
        if issues:
            print("\nSample issues with sprint data:")
            for issue in issues[:2]:
                key = issue.get("key")
                summary = issue.get("fields", {}).get("summary", "")[:60]
                print(f"\n[{key}] {summary}")
                
                fields = issue.get("fields", {})
                print("Sprint-related custom fields:")
                for field_name in ["customfield_10020", "customfield_10010", "customfield_10001"]:
                    value = fields.get(field_name)
                    if value:
                        print(f"  {field_name}: {value}")
        else:
            print("⚠️ No issues in open sprints, trying to find any sprint...")
            
            # Try to find issues with any sprint
            params2 = {
                "jql": f'project = {PROJECT_KEY} AND sprint is not EMPTY',
                "maxResults": 5,
                "fields": "summary,customfield_10020,customfield_10010,customfield_10001"
            }
            
            result2 = jira_request("search", params2)
            if result2:
                total2 = result2.get("total", 0)
                print(f"\n✅ Found {total2} issues with sprint data (any sprint)")
                
                issues2 = result2.get("issues", [])
                if issues2:
                    print("\nSample issues:")
                    for issue in issues2[:2]:
                        key = issue.get("key")
                        summary = issue.get("fields", {}).get("summary", "")[:60]
                        print(f"\n[{key}] {summary}")
                        
                        fields = issue.get("fields", {})
                        print("Sprint-related custom fields:")
                        for field_name in ["customfield_10020", "customfield_10010", "customfield_10001"]:
                            value = fields.get(field_name)
                            if value:
                                print(f"  {field_name}: {json.dumps(value, indent=2)[:200]}")
    else:
        print("❌ Error querying sprints")
    print()

def test_board_sprints():
    """Try to get sprints from board API"""
    print("3. Testing board API...")
    
    # Try to get boards for the project
    result = jira_request("board")
    if result:
        boards = result.get("values", [])
        print(f"Found {len(boards)} boards")
        
        for board in boards:
            board_id = board.get("id")
            board_name = board.get("name")
            board_type = board.get("type")
            print(f"\nBoard: {board_name} (ID: {board_id}, Type: {board_type})")
            
            # Try to get sprints for this board
            sprint_result = jira_request(f"board/{board_id}/sprint")
            if sprint_result:
                sprints = sprint_result.get("values", [])
                print(f"  Sprints: {len(sprints)}")
                
                for sprint in sprints[:3]:
                    sprint_id = sprint.get("id")
                    sprint_name = sprint.get("name")
                    sprint_state = sprint.get("state")
                    print(f"    - {sprint_name} ({sprint_state}) ID: {sprint_id}")
    print()

if __name__ == "__main__":
    test_project_issues()
    test_sprint_query()
    test_board_sprints()
