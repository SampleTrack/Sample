GroupGuard Telegram Bot

A Telegram group manager bot built with Python, aiogram 3, MongoDB Atlas, and deployable on Render free web service.

It supports group moderation, warns, bans, mutes, timed actions, purge, locks, rules, reports, welcome messages, captcha, saved notes, premium plans with Telegram Stars, and MongoDB-based persistence.

Features

Free features

• Add bot to groups and manage via private chat
• Admin-only moderation commands
• Warn system with auto-action
• Ban, timed ban, mute, timed mute, kick
• Unban and unmute
• Delete messages and purge ranges
• Group rules
• Welcome messages
• Button captcha for new members
• Auto-clean join/leave service messages
• Message locks:
  • links
  • URLs
  • forwards
  • stickers
  • GIFs
  • media
  • mentions
  • inline bot messages
  • polls
  • games
  • contacts
  • locations
• Basic anti-flood
• Saved notes with #note triggers
• Report system that PMs group admins
• MongoDB storage
• Render webhook deployment
• Health check endpoint

Premium features included in MVP

• Telegram Stars invoice flow
• Pro monthly plan
• Pro yearly plan
• Premium activation after payment
• Premium expiry job
• Payment logging to owner log channel

Coming later

• Pro Pack multi-group assignment
• Filters
• Blocklist actions
• Federations
• Scheduled messages
• Advanced analytics
• Image/math captcha
• Telegram Mini App dashboard

Tech stack

• Python 3.11
• aiogram 3
• aiohttp
• MongoDB Atlas
• Motor async MongoDB driver
• APScheduler
• Render Web Service

Project structure

.
├── app
│   ├── __init__.py
│   ├── bot.py
│   ├── config.py
│   ├── limits.py
│   ├── main.py
│   ├── db
│   │   ├── __init__.py
│   │   ├── client.py
│   │   └── repos
│   │       ├── __init__.py
│   │       ├── groups.py
│   │       ├── notes.py
│   │       ├── payments.py
│   │       ├── users.py
│   │       └── warns.py
│   ├── handlers
│   │   ├── __init__.py
│   │   ├── group.py
│   │   ├── payments.py
│   │   └── pm.py
│   ├── keyboards
│   │   ├── __init__.py
│   │   └── common.py
│   ├── middlewares
│   │   ├── __init__.py
│   │   ├── auth.py
│   │   ├── db.py
│   │   └── throttle.py
│   ├── services
│   │   ├── __init__.py
│   │   ├── billing.py
│   │   ├── captcha.py
│   │   ├── moderation.py
│   │   └── scheduler.py
│   └── texts
│       ├── __init__.py
│       └── en.py
├── .env.example
├── .gitignore
├── README.md
├── render.yaml
└── requirements.txt
