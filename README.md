# GroupGuard Telegram Bot

A Telegram group manager bot built with **Python**, **aiogram 3**, **MongoDB Atlas**, and deployable on **Render free web service**.

It supports group moderation, warns, bans, mutes, timed actions, purge, locks, rules, reports, welcome messages, captcha, saved notes, premium plans with Telegram Stars, and MongoDB-based persistence.

---

## Features

### Free features

- Add bot to groups and manage via private chat
- Admin-only moderation commands
- Warn system with auto-action
- Ban, timed ban, mute, timed mute, kick
- Unban and unmute
- Delete messages and purge ranges
- Group rules
- Welcome messages
- Button captcha for new members
- Auto-clean join/leave service messages
- Message locks:
  - links
  - URLs
  - forwards
  - stickers
  - GIFs
  - media
  - mentions
  - inline bot messages
  - polls
  - games
  - contacts
  - locations
- Basic anti-flood
- Saved notes with `#note` triggers
- Report system that PMs group admins
- MongoDB storage
- Render webhook deployment
- Health check endpoint

### Premium features included in MVP

- Telegram Stars invoice flow
- Pro monthly plan
- Pro yearly plan
- Premium activation after payment
- Premium expiry job
- Payment logging to owner log channel

### Coming later

- Pro Pack multi-group assignment
- Filters
- Blocklist actions
- Federations
- Scheduled messages
- Advanced analytics
- Image/math captcha
- Telegram Mini App dashboard

---

## Tech stack

- Python 3.11
- aiogram 3
- aiohttp
- MongoDB Atlas
- Motor async MongoDB driver
- APScheduler
- Render Web Service

---

## Project structure

.
├── app
│   ├── init.py
│   ├── bot.py
│   ├── config.py
│   ├── limits.py
│   ├── main.py
│   ├── db
│   │   ├── init.py
│   │   ├── client.py
│   │   └── repos
│   │       ├── init.py
│   │       ├── groups.py
│   │       ├── notes.py
│   │       ├── payments.py
│   │       ├── users.py
│   │       └── warns.py
│   ├── handlers
│   │   ├── init.py
│   │   ├── group.py
│   │   ├── payments.py
│   │   └── pm.py
│   ├── keyboards
│   │   ├── init.py
│   │   └── common.py
│   ├── middlewares
│   │   ├── init.py
│   │   ├── auth.py
│   │   ├── db.py
│   │   └── throttle.py
│   ├── services
│   │   ├── init.py
│   │   ├── billing.py
│   │   ├── captcha.py
│   │   ├── moderation.py
│   │   └── scheduler.py
│   └── texts
│       ├── init.py
│       └── en.py
├── .env.example
├── .gitignore
├── README.md
├── render.yaml
└── requirements.txt

---

## Bot commands

### Private chat commands

/start - Main menu
/help - Command list
/premium - Upgrade a group
/mygroups - Groups you manage

### Group commands

/settings - Open settings in private chat
/rules - Show group rules
/report - Report a replied message to admins

/warn - Warn a user
/dwarn - Delete replied message and warn the user
/rmwarn - Remove latest warning
/resetwarns - Reset all warnings
/warns - Show warnings

/ban - Ban a user
/tban 2h reason - Temporarily ban a user
/unban - Unban a user

/mute - Mute a user
/tmute 30m reason - Temporarily mute a user
/unmute - Unmute a user

/kick - Kick a user
/del - Delete replied message
/purge - Delete messages from replied message to current command

/lock links - Lock a content type
/unlock links - Unlock a content type
/locks - Show active locks

/setrules Your rules here - Set group rules

/setwelcome Welcome {mention} to {chatname}! - Set welcome message

/save name content - Save a note
/save name - Save replied message as a note
#name - Trigger a note
/clear name - Delete a note
/notes - List notes

---

## Lock types

links
forward
sticker
gif
media
url
mention
bot
inline
poll
game
contact
location

Example:

/lock links
/unlock links
/locks

---

## Welcome placeholders

You can use these inside `/setwelcome`:

{first}
{last}
{mention}
{username}
{chatname}

Example:

/setwelcome Welcome {mention} to {chatname}! Read /rules before posting.

---

## Setup guide

## 1. Create a Telegram bot

1. Open Telegram.
2. Search for `@BotFather`.
3. Send:

/newbot

4. Choose a bot name.
5. Choose a username ending in `bot`.
6. Copy the bot token.

Example token format:

1234567890:ABCDEF_your_bot_token

Do not share this token publicly.

---

## 2. Set BotFather commands

In `@BotFather`, send:

/mybots

Select your bot, then go to:

Edit Bot > Edit Commands

Use this command list:

start - Main menu
help - Command list
premium - Upgrade a group
mygroups - Groups you manage
settings - Open group settings
rules - Show group rules
report - Report a message
warn - Warn a user
dwarn - Delete and warn
rmwarn - Remove latest warning
resetwarns - Reset warnings
warns - Show warnings
ban - Ban a user
tban - Temporarily ban a user
unban - Unban a user
mute - Mute a user
tmute - Temporarily mute a user
unmute - Unmute a user
kick - Kick a user
del - Delete a message
purge - Delete message range
lock - Lock a content type
unlock - Unlock a content type
locks - Show active locks
setrules - Set group rules
setwelcome - Set welcome message
save - Save a note
clear - Delete a note
notes - List notes

---

## 3. Create MongoDB Atlas database

1. Go to MongoDB Atlas.
2. Create a free M0 cluster.
3. Create a database user.
4. Allow network access.

For Render free tier, use this IP allowlist because Render free services do not have a fixed outbound IP:

0.0.0.0/0

Use a strong database password.

Example MongoDB URI:

mongodb+srv://USERNAME:PASSWORD@cluster0.xxxxx.mongodb.net/groupguard?retryWrites=true&w=majority

Do not commit your real URI to GitHub.

---

## 4. Local setup

Clone the repository:

git clone https://github.com/SampleTrack/Sample.git
cd Sample

Create a virtual environment:

python -m venv .venv

Activate it.

Windows PowerShell:

.venv\Scripts\Activate.ps1

Windows CMD:

.venv\Scripts\activate.bat

Linux/macOS:

source .venv/bin/activate

Install dependencies:

pip install -r requirements.txt

Create your local `.env` file:

cp .env.example .env

Edit `.env`:

BOT_TOKEN=your_bot_token_from_botfather
OWNER_ID=your_telegram_user_id
MONGO_URI=your_mongodb_atlas_uri
WEBHOOK_SECRET=your_random_secret_string
PUBLIC_URL=https://your-render-app.onrender.com
LOG_CHANNEL=-1001234567890
SUPPORT_CHAT=https://t.me/YourSupportGroup

---

## 5. Get your Telegram user ID

Open Telegram and search for:

@userinfobot

Start it and copy your numeric ID.

Put it in `.env`:

OWNER_ID=123456789

---

## 6. Create a log channel

1. Create a private Telegram channel.
2. Add your bot as an admin.
3. Send any message in the channel.
4. Get the channel ID using a bot such as `@RawDataBot`.

The channel ID usually looks like this:

-1001234567890

Put it in `.env`:

LOG_CHANNEL=-1001234567890

If you do not want payment logs, leave it empty:

LOG_CHANNEL=

---

## 7. Test code locally

Run compile check:

python -m compileall app

If there are no syntax errors, it is ready for deployment.

This bot is designed for webhook mode, so local running is mainly for import and syntax testing unless you use a public tunnel such as ngrok.

---

## 8. Deploy on Render free tier

1. Push this repo to GitHub.
2. Go to Render.
3. Click `New`.
4. Select `Web Service`.
5. Connect your GitHub repo.
6. Select branch:

main

7. Use these settings:

Runtime: Python
Build Command: pip install -r requirements.txt
Start Command: python -m app.main
Instance Type: Free
Health Check Path: /health

8. Add environment variables in Render:

BOT_TOKEN=your_bot_token
OWNER_ID=your_telegram_user_id
MONGO_URI=your_mongodb_uri
WEBHOOK_SECRET=random_32_character_secret
LOG_CHANNEL=-1001234567890
SUPPORT_CHAT=https://t.me/YourSupportGroup
PYTHON_VERSION=3.11.9

9. Add your Render public URL:

PUBLIC_URL=https://your-service-name.onrender.com

Render may also provide `RENDER_EXTERNAL_URL`, but setting `PUBLIC_URL` manually is safer.

10. Deploy.

After deploy, visit:

https://your-service-name.onrender.com/health

Expected response:

{"ok": true}

---

## 9. Keep Render free service awake

Render free web services can sleep after inactivity.

Use a free uptime monitor such as UptimeRobot or cron-job.org.

Ping this URL every 10 minutes:

https://your-service-name.onrender.com/health

This reduces Telegram webhook cold starts.

---

## 10. Add bot to a group

1. Open your bot in Telegram.
2. Tap `Add to Group`.
3. Select your group.
4. Promote the bot to admin.
5. Give these permissions:

Delete messages
Ban users
Invite users via link
Pin messages
Manage chat

Minimum required:

Delete messages
Ban users

6. In the group, send:

/settings

The bot will send a private settings button.

---

## 11. Premium payments with Telegram Stars

This bot uses Telegram Stars.

Current MVP plans:

Pro: 250 Stars / month
Pro Yearly: 2400 Stars one-time
Pro Pack: Coming soon

Users can open:

/premium

Then select a group and pay inside Telegram.

After successful payment:

- Payment is recorded in MongoDB.
- Group plan becomes `pro`.
- `premium_until` is stored.
- Buyer receives a success message.
- Owner log channel receives a payment log if `LOG_CHANNEL` is configured.

---

## Environment variables

| Variable | Required | Description |
|---|---:|---|
| `BOT_TOKEN` | Yes | Telegram bot token from BotFather |
| `OWNER_ID` | Yes | Your Telegram user ID |
| `MONGO_URI` | Yes | MongoDB Atlas connection URI |
| `WEBHOOK_SECRET` | Yes | Secret string used in webhook URL/header |
| `PUBLIC_URL` | Yes on Render | Public Render URL |
| `RENDER_EXTERNAL_URL` | Optional | Render-provided public URL |
| `LOG_CHANNEL` | Optional | Telegram channel ID for payment logs |
| `SUPPORT_CHAT` | Optional | Support group/channel link |
| `PORT` | No | Render sets this automatically |
| `DB_NAME` | No | Defaults to `groupguard` |
| `SUDO_IDS` | Optional | Comma-separated support/admin user IDs |

Example:

BOT_TOKEN=1234567890:ABCDEF
OWNER_ID=123456789
MONGO_URI=mongodb+srv://user:pass@cluster.mongodb.net/groupguard
WEBHOOK_SECRET=my-random-secret-123456789
PUBLIC_URL=https://groupguard.onrender.com
LOG_CHANNEL=-1001234567890
SUPPORT_CHAT=https://t.me/YourSupportGroup
SUDO_IDS=111111111,222222222

---

## MongoDB collections

The bot creates and uses these collections:

groups
users
warns
notes
filters
blocklist
timed_actions
payments
logs
captcha

Indexes are created automatically on startup.

---

## Deployment checklist

Before deploying:

- [ ] Bot created in BotFather
- [ ] Bot token copied
- [ ] MongoDB Atlas M0 cluster created
- [ ] Database user created
- [ ] Atlas network access allows Render
- [ ] `.env` not committed
- [ ] Render environment variables added
- [ ] `PUBLIC_URL` matches Render URL
- [ ] Bot added to test group
- [ ] Bot promoted as admin
- [ ] `/health` returns `{"ok": true}`
- [ ] `/settings` works in group
- [ ] `/start` works in private chat

---

## Common errors

### 1. Bot does not respond

Check Render logs.

Most common causes:

BOT_TOKEN is wrong
PUBLIC_URL is missing
WEBHOOK_SECRET is missing
MongoDB connection failed

Visit:

https://your-service-name.onrender.com/health

If it returns `503`, MongoDB is not connected.

---

### 2. MongoDB connection failed

Check:

- Username/password
- Atlas IP access list
- Correct URI
- Database user permissions

For Render free, Atlas network access should include:

0.0.0.0/0

---

### 3. Bot cannot delete or mute users

The bot must be group admin with:

Delete messages
Ban users

Also, Telegram does not allow bots to moderate group owners or admins.

---

### 4. `/settings` does nothing

Only group admins can use `/settings`.

Also make sure the bot can read messages in groups. In BotFather, you may need to disable privacy mode:

/mybots > Your Bot > Bot Settings > Group Privacy > Turn off

For command-only bots, privacy mode can stay on, but for locks, anti-flood, notes, and moderation watch features, privacy mode should be off.

---

### 5. Telegram Stars invoice not working

Check:

- You are using `currency="XTR"`
- `provider_token` is empty
- Bot supports Stars payments
- Plan payload is valid
- Telegram app is updated

---

### 6. Render app sleeps

This is normal on Render free tier.

Use an uptime monitor to hit:

/health

every 10 minutes.

---

## Development notes

### Run compile check

python -m compileall app

### Install/update dependencies

pip install -r requirements.txt

### Start app locally

python -m app.main

For real Telegram webhook testing, local machine needs a public HTTPS URL. Use Render for easiest testing.

---

## Security notes

Never commit these files or values:

.env
BOT_TOKEN
MONGO_URI
WEBHOOK_SECRET
Telegram payment charge IDs
GitHub tokens
SSH private keys

`.gitignore` already excludes `.env`.

If your bot token leaks:

1. Open BotFather.
2. Use `/revoke`.
3. Generate a new token.
4. Update Render environment variable.
5. Redeploy.

---

## Git commands

After copying all files:

git add .
git commit -m "Add Telegram group manager bot"
git push origin main

If this is your first push:

git branch -M main
git push -u origin main

---

## License

MIT License.

You can use, modify, and deploy this bot for your own Telegram groups or public service.

---

## Status

MVP ready.

Implemented:

- Webhook app
- MongoDB connection
- Render deployment config
- Private menu
- Group settings menu
- Core moderation
- Warn system
- Captcha
- Welcome
- Rules
- Locks
- Notes
- Reports
- Telegram Stars payments
- Premium activation
- Premium expiry scheduler

Next recommended phase:

1. Add filters and blocklist handlers.
2. Add owner console.
3. Add cancellation/refund commands.
4. Add federations.
5. Add analytics.
