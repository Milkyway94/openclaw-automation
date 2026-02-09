# 🤖 Telegram Bot Automation System

Multi-project Telegram bot automation with Jira integration, GitHub webhooks, and daily standup reminders.

## 🌟 Features

- **🔧 Multi-Project Support**: One bot manages multiple projects via config
- **📊 Jira Integration**: Automatic sprint reports with progress tracking
- **🐙 GitHub Webhooks**: PR notifications, reviews, and CI/CD status
- **📅 Daily Standup**: Automated reminders and report collection
- **⚙️ Easy Setup**: Interactive CLI to add new projects
- **🔒 Secure**: Credentials stored locally (not in git)

## 🚀 Quick Start

### 1. Clone Repository

```bash
git clone https://github.com/Milkyway94/telegram-bot-automation.git
cd telegram-bot-automation
```

### 2. Install Dependencies

```bash
pip install -r jira-daily-report/requirements.txt
```

### 3. Configure Projects

```bash
# Copy example config
cp projects.yaml.example projects.yaml

# Edit with your credentials
vim projects.yaml
```

### 4. Add New Project

```bash
python3 scripts/setup_project.py
```

Follow the interactive prompts to configure:
- Project name and ID
- Telegram chat ID and topics
- Jira board and credentials
- GitHub repository
- Schedule settings

### 5. Test

```bash
# Test Jira report
python3 scripts/multi_project_jira_report.py

# Test config reader
python3 scripts/projects_config.py
```

## 📁 Project Structure

```
.
├── projects.yaml              # Your config (gitignored)
├── projects.yaml.example      # Template
├── scripts/
│   ├── projects_config.py     # Config reader
│   ├── setup_project.py       # Interactive setup
│   └── multi_project_jira_report.py
├── jira-daily-report/         # Jira integration
├── github-pr-webhook/         # GitHub webhooks
├── send_daily_reminder.sh     # Daily standup
└── MULTI_PROJECT_SETUP.md     # Full documentation
```

## 🔐 Security

**⚠️ IMPORTANT**: Never commit `projects.yaml` (contains credentials)

The file is already in `.gitignore`. Use `projects.yaml.example` as template.

### Credentials Needed

- **Telegram Bot Token**: Get from [@BotFather](https://t.me/BotFather)
- **Jira Credentials**: Username and password
- **GitHub Token**: For webhook signatures (optional)

## 📊 Jira Reports

Automated sprint reports include:
- Sprint progress (% done, in progress, to do)
- Team member breakdown
- Bug statistics
- High priority issues
- Visual progress bars

**Schedule**: Runs daily at 8:50 AM (configurable per project)

## 🐙 GitHub Integration

- PR opened/closed/merged notifications
- Review status (approved, changes requested)
- CI/CD workflow results
- Inline buttons for quick actions

## 📅 Daily Standup

- Automated reminders (Mon-Fri 8:40 AM)
- Web form for easy submission
- Auto-posts to Telegram topic
- Google Sheets backup

## 🛠️ Configuration

Edit `projects.yaml`:

```yaml
projects:
  my_project:
    enabled: true
    name: "Project Name"
    telegram:
      chat_id: "-100XXXXXXXXXXX"
      topics:
        daily_meeting: 7
        jira_report: 77
    jira:
      url: "https://jira.company.com"
      board_id: "85"
      project_key: "PROJECT"
    schedule:
      jira_report:
        cron: "50 8 * * *"
```

## 📖 Documentation

- [MULTI_PROJECT_SETUP.md](MULTI_PROJECT_SETUP.md) - Detailed setup guide
- [AGENTS.md](AGENTS.md) - Bot behavior and guidelines
- [SOUL.md](SOUL.md) - Bot personality configuration

## 🤝 Contributing

This is a private automation system. For issues or questions, contact the maintainer.

## 📝 License

Private - All rights reserved

## 👤 Author

**Quyết** (@quyeths)
- Solution Architect
- Telegram Bot Automation Specialist

---

**Made with ❤️ for team productivity**
