#!/usr/bin/env python3
"""
Setup New Project - Interactive CLI
Adds a new project to projects.yaml and sets up automation
"""
import yaml
from pathlib import Path
import sys


def prompt(question, default=None, required=True):
    """Prompt user for input"""
    if default:
        question = f"{question} [{default}]"
    question += ": "
    
    while True:
        answer = input(question).strip()
        if answer:
            return answer
        elif default:
            return default
        elif not required:
            return None
        else:
            print("  ⚠️  This field is required!")


def prompt_yes_no(question, default=True):
    """Prompt yes/no question"""
    default_str = "Y/n" if default else "y/N"
    answer = input(f"{question} [{default_str}]: ").strip().lower()
    
    if not answer:
        return default
    return answer in ['y', 'yes']


def main():
    """Main setup flow"""
    print("="*50)
    print("🚀 Multi-Project Setup - Add New Project")
    print("="*50)
    print()
    
    # Load existing config
    workspace = Path.home() / '.openclaw' / 'workspace'
    config_path = workspace / 'projects.yaml'
    
    if not config_path.exists():
        print(f"❌ Config file not found: {config_path}")
        sys.exit(1)
    
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    
    print(f"📋 Current projects: {', '.join(config['projects'].keys())}")
    print()
    
    # Gather project info
    print("📝 Project Information:")
    print()
    
    project_id = prompt("Project ID (lowercase, no spaces, e.g. 'ravi')")
    
    if project_id in config['projects']:
        print(f"❌ Project '{project_id}' already exists!")
        sys.exit(1)
    
    project_name = prompt("Project Name (e.g. 'Ravi Development')")
    
    # Telegram config
    print()
    print("💬 Telegram Configuration:")
    chat_id = prompt("Telegram Chat ID (e.g. '-1003773551774')")
    
    topics = {}
    if prompt_yes_no("Configure topic IDs?", True):
        topics['general'] = None
        topics['daily_meeting'] = prompt("Daily Meeting topic ID", required=False)
        topics['pull_request'] = prompt("Pull Request topic ID", required=False)
        topics['jira_report'] = prompt("Jira Report topic ID", required=False)
    
    # Jira config
    print()
    jira_enabled = prompt_yes_no("Enable Jira integration?", True)
    jira_config = {'enabled': jira_enabled}
    
    if jira_enabled:
        print("  📊 Jira Configuration:")
        jira_config['url'] = prompt("  Jira URL", "https://jira.apecgroup.net")
        jira_config['username'] = prompt("  Jira username", "apec")
        jira_config['password'] = prompt("  Jira password")
        jira_config['board_id'] = prompt("  Board ID")
        jira_config['project_key'] = prompt("  Project Key (e.g. 'PROJECTKEY')")
    
    # GitHub config
    print()
    github_enabled = prompt_yes_no("Enable GitHub integration?", True)
    github_config = {'enabled': github_enabled}
    
    if github_enabled:
        print("  🐙 GitHub Configuration:")
        github_config['repo'] = prompt("  Repository (ORG/REPO)")
        github_config['webhook_secret'] = prompt("  Webhook secret", required=False) or ""
    
    # Schedule config
    print()
    schedule_config = {}
    
    if prompt_yes_no("Enable Daily Standup?", True):
        print("  📅 Daily Standup Schedule:")
        cron = prompt("  Cron expression", "40 8 * * 1-5")
        webform_url = prompt("  Web form URL", required=False)
        
        schedule_config['daily_standup'] = {
            'enabled': True,
            'cron': cron,
            'timezone': 'Asia/Bangkok',
            'webform_url': webform_url or ''
        }
    
    if jira_enabled and prompt_yes_no("Enable Jira Sprint Report?", True):
        print("  📊 Jira Report Schedule:")
        cron = prompt("  Cron expression", "50 8 * * *")
        
        schedule_config['jira_report'] = {
            'enabled': True,
            'cron': cron,
            'timezone': 'Asia/Bangkok'
        }
    
    # Build project config
    new_project = {
        'enabled': True,
        'name': project_name,
        'telegram': {
            'chat_id': chat_id,
            'topics': topics
        },
        'jira': jira_config,
        'github': github_config,
        'schedule': schedule_config,
        'team': []
    }
    
    # Show summary
    print()
    print("="*50)
    print("📋 Project Configuration Summary:")
    print("="*50)
    print(yaml.dump({project_id: new_project}, default_flow_style=False))
    print()
    
    if not prompt_yes_no("Add this project to config?", True):
        print("❌ Cancelled")
        sys.exit(0)
    
    # Add to config
    config['projects'][project_id] = new_project
    
    # Save config
    with open(config_path, 'w', encoding='utf-8') as f:
        yaml.dump(config, f, default_flow_style=False, allow_unicode=True, sort_keys=False)
    
    print()
    print("✅ Project added successfully!")
    print()
    print("📌 Next steps:")
    print(f"  1. Review config: vim {config_path}")
    print(f"  2. Setup cron jobs for '{project_id}'")
    print(f"  3. Test: python3 scripts/multi_project_jira_report.py")
    print()


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n❌ Cancelled by user")
        sys.exit(1)
