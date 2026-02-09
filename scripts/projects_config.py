#!/usr/bin/env python3
"""
Multi-Project Configuration Reader
Reads projects.yaml and provides project configs
"""
import yaml
from pathlib import Path
from typing import Dict, Optional, Any

class ProjectConfig:
    """Single project configuration"""
    
    def __init__(self, project_id: str, config: dict, bot_config: dict):
        self.id = project_id
        self.enabled = config.get('enabled', True)
        self.name = config.get('name', project_id)
        
        # Telegram config
        self.telegram_chat_id = config['telegram']['chat_id']
        self.telegram_topics = config['telegram']['topics']
        self.bot_token = bot_config['token']
        
        # Jira config
        jira = config.get('jira', {})
        self.jira_enabled = jira.get('enabled', False)
        self.jira_url = jira.get('url', '')
        self.jira_username = jira.get('username', '')
        self.jira_password = jira.get('password', '')
        self.jira_board_id = jira.get('board_id', '')
        self.jira_project_key = jira.get('project_key', '')
        
        # GitHub config
        github = config.get('github', {})
        self.github_enabled = github.get('enabled', False)
        self.github_repo = github.get('repo', '')
        self.github_webhook_secret = github.get('webhook_secret', '')
        
        # Schedule config
        schedule = config.get('schedule', {})
        self.daily_standup_config = schedule.get('daily_standup', {})
        self.jira_report_config = schedule.get('jira_report', {})
        
        # Team
        self.team = config.get('team', [])
    
    def get_topic_id(self, topic_name: str) -> Optional[str]:
        """Get Telegram topic ID by name"""
        return self.telegram_topics.get(topic_name)
    
    def get_team_member(self, username: str) -> Optional[Dict[str, Any]]:
        """Get team member by username"""
        for member in self.team:
            if member.get('username') == username:
                return member
        return None


class ProjectsConfig:
    """Multi-project configuration manager"""
    
    def __init__(self, config_path: str = None):
        if config_path is None:
            # Default to workspace/projects.yaml
            workspace = Path.home() / '.openclaw' / 'workspace'
            config_path = workspace / 'projects.yaml'
        
        self.config_path = Path(config_path)
        self._load()
    
    def _load(self):
        """Load configuration from YAML"""
        if not self.config_path.exists():
            raise FileNotFoundError(f"Config file not found: {self.config_path}")
        
        with open(self.config_path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)
        
        self.bot_config = data.get('bot', {})
        self.projects_data = data.get('projects', {})
        
        # Build project configs
        self.projects = {}
        for project_id, project_data in self.projects_data.items():
            if project_data.get('enabled', True):
                self.projects[project_id] = ProjectConfig(
                    project_id, project_data, self.bot_config
                )
    
    def get_project(self, project_id: str) -> Optional[ProjectConfig]:
        """Get project by ID"""
        return self.projects.get(project_id)
    
    def get_project_by_chat_id(self, chat_id: str) -> Optional[ProjectConfig]:
        """Get project by Telegram chat ID"""
        for project in self.projects.values():
            if project.telegram_chat_id == chat_id:
                return project
        return None
    
    def get_project_by_repo(self, repo: str) -> Optional[ProjectConfig]:
        """Get project by GitHub repo (format: ORG/REPO)"""
        for project in self.projects.values():
            if project.github_enabled and project.github_repo == repo:
                return project
        return None
    
    def get_enabled_projects(self) -> list:
        """Get all enabled projects"""
        return list(self.projects.values())
    
    def list_projects(self) -> list:
        """List all project IDs"""
        return list(self.projects.keys())


# Global instance (singleton)
_config = None

def get_config(reload: bool = False) -> ProjectsConfig:
    """Get global config instance"""
    global _config
    if _config is None or reload:
        _config = ProjectsConfig()
    return _config


if __name__ == '__main__':
    # Test
    config = get_config()
    print(f"Loaded {len(config.projects)} projects:")
    for project_id, project in config.projects.items():
        print(f"  - {project_id}: {project.name}")
        print(f"    Chat ID: {project.telegram_chat_id}")
        print(f"    Jira: {project.jira_enabled}")
        print(f"    GitHub: {project.github_enabled}")
