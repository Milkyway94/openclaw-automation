#!/bin/bash
cd /home/quyeths/.openclaw/workspace/jira-daily-report
./venv/bin/python jira_report_v2.py >> /tmp/jira-report.log 2>&1
