#!/usr/bin/env python3
import requests
from requests.auth import HTTPBasicAuth
import urllib3

# Disable SSL warnings for self-signed certificates
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

JIRA_URL = "https://jira.apecgroup.net"
JIRA_USER = "apec"
JIRA_PASSWORD = "Itapec*#123"

def test_connection():
    """Test Jira connection"""
    print(f"Testing connection to {JIRA_URL}...")
    
    # Test basic auth
    url = f"{JIRA_URL}/rest/api/2/myself"
    auth = HTTPBasicAuth(JIRA_USER, JIRA_PASSWORD)
    
    try:
        response = requests.get(url, auth=auth, timeout=10, verify=False)
        response.raise_for_status()
        user = response.json()
        print(f"✅ Connection successful!")
        print(f"Logged in as: {user.get('displayName')} ({user.get('emailAddress')})")
        return True
    except requests.exceptions.RequestException as e:
        print(f"❌ Connection failed: {e}")
        return False

def test_query():
    """Test JQL query"""
    print("\nTesting JQL query...")
    
    url = f"{JIRA_URL}/rest/api/2/search"
    auth = HTTPBasicAuth(JIRA_USER, JIRA_PASSWORD)
    params = {
        "jql": "status = 'In Progress'",
        "maxResults": 5,
        "fields": "summary,status,assignee"
    }
    
    try:
        response = requests.get(url, auth=auth, params=params, timeout=10, verify=False)
        response.raise_for_status()
        result = response.json()
        total = result.get("total", 0)
        issues = result.get("issues", [])
        
        print(f"✅ Query successful!")
        print(f"Found {total} 'In Progress' issues")
        
        if issues:
            print("\nSample issues:")
            for issue in issues[:3]:
                key = issue.get("key")
                summary = issue.get("fields", {}).get("summary")
                print(f"  - [{key}] {summary}")
        
        return True
    except requests.exceptions.RequestException as e:
        print(f"❌ Query failed: {e}")
        return False

if __name__ == "__main__":
    if test_connection():
        test_query()
