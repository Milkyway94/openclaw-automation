# 🚀 Multi-Project Automation Setup

Hệ thống automation cho nhiều projects với config tập trung.

## 📁 File Structure

```
workspace/
├── projects.yaml                        # Master config (TẤT CẢ projects)
├── scripts/
│   ├── projects_config.py               # Config reader library
│   ├── setup_project.py                 # Interactive setup cho project mới
│   ├── multi_project_jira_report.py     # Jira reports cho all projects
│   └── (các scripts khác...)
└── MULTI_PROJECT_SETUP.md              # Tài liệu này
```

## 🎯 Cách Thêm Project Mới

### Option 1: Interactive CLI (Khuyến nghị)

```bash
cd ~/.openclaw/workspace
python3 scripts/setup_project.py
```

Script sẽ hỏi từng bước:
- Project ID & Name
- Telegram chat ID & topics
- Jira configuration
- GitHub repository
- Schedule settings

Sau khi hoàn thành → project được thêm vào `projects.yaml`

### Option 2: Thủ công (Edit YAML)

1. Mở file config:
```bash
vim ~/.openclaw/workspace/projects.yaml
```

2. Copy template project và sửa thông tin:
```yaml
projects:
  my_new_project:
    enabled: true
    name: "My New Project"
    telegram:
      chat_id: "-100xxxxxxxxx"
      topics:
        daily_meeting: 10
        pull_request: 20
        jira_report: 30
    jira:
      enabled: true
      url: "https://jira.apecgroup.net"
      username: "apec"
      password: "xxx"
      board_id: "xx"
      project_key: "MYPROJECT"
    # ... (xem template trong projects.yaml)
```

3. Save và test:
```bash
python3 scripts/multi_project_jira_report.py
```

## 🔧 Setup Automation

### 1. Update Cron Jobs

Sau khi add project mới, cần update cron jobs:

```bash
# Option A: Update existing cron job để dùng multi-project script
openclaw cron update <job-id> --payload "..."

# Option B: Tạo cron job mới cho project
openclaw cron add ...
```

**Ví dụ: Jira Report**

Thay vì chạy script cho 1 project:
```bash
python3 jira-daily-report/jira_sprint_report.py
```

Dùng multi-project script:
```bash
python3 scripts/multi_project_jira_report.py
```

→ Script tự động chạy cho TẤT CẢ enabled projects!

### 2. GitHub Webhook (Coming soon)

Khi có project mới với GitHub integration, webhook sẽ tự động route theo repo.

## 📊 Test & Verify

### Test Jira Report

```bash
python3 scripts/multi_project_jira_report.py
```

Output sẽ hiện:
```
Loaded X projects
==================================================
Processing: Project Name
==================================================
...
✅ Report sent for Project Name
```

### Test Config Reader

```bash
python3 scripts/projects_config.py
```

Sẽ list tất cả projects và thông tin:
```
Loaded X projects:
  - xlite: FS.XLite.Develop
    Chat ID: -1003773551774
    Jira: True
    GitHub: True
```

## 🔄 Workflow

### Khi add project mới:

1. **Run setup script**
   ```bash
   python3 scripts/setup_project.py
   ```

2. **Verify config**
   ```bash
   cat projects.yaml
   ```

3. **Test scripts**
   ```bash
   python3 scripts/multi_project_jira_report.py
   ```

4. **Update cron jobs** (nếu cần)

5. **Done!** Automation sẽ tự động chạy cho project mới

### Khi disable project:

1. Edit `projects.yaml`:
   ```yaml
   my_project:
     enabled: false  # ← Set false
   ```

2. Scripts sẽ tự động skip project này

## 📝 Current Projects

- **xlite**: FS.XLite.Develop
  - Jira: PMSXLIT (Board 85)
  - GitHub: APECGROUP/Fourier.LOTUS.PMS.XLITE.BACKEND
  - Schedule: Daily standup 8:40 AM, Jira report 8:50 AM

## 🛠️ Troubleshooting

### "Config file not found"
```bash
# Check config location
ls ~/.openclaw/workspace/projects.yaml

# Or specify custom path
python3 scripts/multi_project_jira_report.py --config /path/to/projects.yaml
```

### "Project not loaded"
- Check `enabled: true` in projects.yaml
- Verify YAML syntax (indentation!)

### "Report not sent"
- Check Telegram chat_id
- Verify topic_id exists
- Test bot token

## 📚 Next Steps

- [ ] Multi-project Daily Standup script
- [ ] Multi-project GitHub webhook router
- [ ] Auto-generate cron jobs from config
- [ ] Web UI for project management

---

**Questions?** Ask @quyeths
