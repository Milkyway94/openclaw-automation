#!/usr/bin/env python3
import requests
from requests.auth import HTTPBasicAuth
import urllib3
from datetime import datetime

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

JIRA_URL = "https://jira.apecgroup.net"
JIRA_USER = "apec"
JIRA_PASSWORD = "Itapec*#123"
PROJECT_KEY = "PMSXLIT"

def find_project_sprint():
    """Find sprint for project"""
    auth = HTTPBasicAuth(JIRA_USER, JIRA_PASSWORD)
    
    # Get all boards
    url = f"{JIRA_URL}/rest/agile/1.0/board"
    response = requests.get(url, auth=auth, timeout=10, verify=False)
    response.raise_for_status()
    boards = response.json().get("values", [])
    
    print(f"Searching for {PROJECT_KEY} board in {len(boards)} boards...")
    
    for board in boards:
        board_name = board.get("name", "").upper()
        
        # Check if board name contains project key
        if PROJECT_KEY.upper() in board_name or "XLITE" in board_name or "LOTUS" in board_name:
            board_id = board['id']
            print(f"\n✅ Found matching board: {board['name']} (ID: {board_id})")
            
            # Get sprints
            sprint_url = f"{JIRA_URL}/rest/agile/1.0/board/{board_id}/sprint"
            sprint_response = requests.get(sprint_url, auth=auth, timeout=10, verify=False)
            
            if sprint_response.status_code == 200:
                sprint_result = sprint_response.json()
                sprints = sprint_result.get("values", [])
                
                # Find active sprint
                active_sprints = [s for s in sprints if s.get("state") == "active"]
                
                if active_sprints:
                    for sprint in active_sprints:
                        print(f"\n  🎯 Active Sprint:")
                        print(f"    Name: {sprint.get('name')}")
                        print(f"    Start: {sprint.get('startDate', 'N/A')}")
                        print(f"    End: {sprint.get('endDate', 'N/A')}")
                        
                        # Calculate days left
                        end_date_str = sprint.get('endDate')
                        if end_date_str:
                            end_date = datetime.fromisoformat(end_date_str.replace("Z", "+00:00"))
                            days_left = (end_date - datetime.now(end_date.tzinfo)).days
                            print(f"    Days left: {days_left}")
                        
                        return sprint
                else:
                    print(f"  ⚠️ No active sprint found (total sprints: {len(sprints)})")
    
    print("\n❌ No matching board found")
    return None

if __name__ == "__main__":
    find_project_sprint()
