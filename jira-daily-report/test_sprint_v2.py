#!/usr/bin/env python3
import requests
from requests.auth import HTTPBasicAuth
import json
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

JIRA_URL = "https://jira.apecgroup.net"
JIRA_USER = "apec"
JIRA_PASSWORD = "Itapec*#123"

def test_boards():
    """Get boards"""
    auth = HTTPBasicAuth(JIRA_USER, JIRA_PASSWORD)
    url = f"{JIRA_URL}/rest/agile/1.0/board"
    
    try:
        response = requests.get(url, auth=auth, timeout=10, verify=False)
        response.raise_for_status()
        result = response.json()
        
        boards = result.get("values", [])
        print(f"Found {len(boards)} boards:")
        for board in boards[:10]:
            print(f"  - Board {board['id']}: {board['name']} ({board.get('type', 'unknown')})")
        
        # Try to get sprints from first board
        if boards:
            board_id = boards[0]['id']
            print(f"\nGetting sprints from board {board_id}...")
            
            sprint_url = f"{JIRA_URL}/rest/agile/1.0/board/{board_id}/sprint"
            params = {"state": "active"}
            
            sprint_response = requests.get(sprint_url, auth=auth, params=params, timeout=10, verify=False)
            sprint_response.raise_for_status()
            sprint_result = sprint_response.json()
            
            sprints = sprint_result.get("values", [])
            print(f"Found {len(sprints)} active sprints:")
            for sprint in sprints:
                print(f"\n  Sprint ID: {sprint.get('id')}")
                print(f"  Name: {sprint.get('name')}")
                print(f"  State: {sprint.get('state')}")
                print(f"  Start: {sprint.get('startDate', 'N/A')}")
                print(f"  End: {sprint.get('endDate', 'N/A')}")
                
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_boards()
