# SyncPilot - AI Project Manager Agent

Meeting → AI Drafts → PM Approval → Jira Sync

SyncPilot is an AI-powered Project Manager that converts meeting discussions into structured Minutes, Action Items, Risks, and Decisions, and syncs only PM-approved tasks to Jira.

## Problem
After meetings, no one writes Minutes. Tasks are forgotten. No one creates Jira tickets on time. Projects get delayed.

## Solution
SyncPilot uses Google Gemini AI to read meeting transcripts and auto-generate drafts. A Project Manager (PM) reviews and approves them. Only approved tasks go to Jira. This is called Human-in-the-Loop.

## Features
- AI Minutes Generation using Gemini AI
- Action Items with Owner & Due Date
- Risks / Issues & Scope Changes & Decisions
- PM Approval Required - Nothing goes to Jira without approval
- Live Jira Sync via Jira API
- Live GitHub Activity via GitHub API
- Banking Domain Sample Meetings

## Tech Stack
- Frontend: Streamlit (Python)
- AI: Google Gemini AI
- Project Management: Jira API (Atlassian)
- Code Hosting: GitHub API
- Language: Python

## How It Works
1. Select Meeting Source - Sample Meeting 1 / 2 or GitHub Repo
2. Click Generate - Gemini AI creates Minutes, Action Items, Risks, Decisions
3. PM Review - PM can Edit Minutes and Approve Action Items
4. Jira Sync - Approved tasks create tickets in SCRUM Project (e.g. SCRUM-5)
5. Live View - See Live Jira Issues and GitHub Activity

## Demo Flow
- Meeting 1: Razorpay webhook fix, Payment module retest
- Meeting 2: Refund webhook fail, 5 transactions reconciliation mismatch, Daily sync at 11 AM

## Project Structure
- app.py - Main Streamlit App
- .env - API Keys (Jira Token, Gemini Key) - Do NOT upload this file

## Setup
pip install -r requirements.txt
streamlit run app.py

## Future Scope
- WhatsApp Meeting Summary
- Auto Due Date Reminder
- Slack Integration

## Developed By
Pradeepa