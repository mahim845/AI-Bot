# 🖤 BMT ULTIMATE AI

**BLACK MATRIX TRIBUNAL** — একটি প্রিমিয়াম Telegram Group Management + AI + Entertainment বট।

> Premium Black + Gold · বাংলা + English · 94টি কমান্ড · ১০টি খেলযোগ্য গেম · ওনার কন্ট্রোল প্যানেল

[![Python](https://img.shields.io/badge/python-3.10%2B-0EA5E9?style=flat-square&logo=python)](https://www.python.org/)
[![python-telegram-bot](https://img.shields.io/badge/python--telegram--bot-21.6-2AABEE?style=flat-square&logo=telegram)](https://python-telegram-bot.org/)
[![SQLite](https://img.shields.io/badge/sqlite-aiosqlite-003B57?style=flat-square&logo=sqlite)]
[![Render](https://img.shields.io/badge/deploy-Render-46E3A7?style=flat-square&logo=render)]

---

## 📑 সূচিপত্র (Table of Contents)

1. [ফিচার সমূহ](#-ফিচার-সমূহ-features)
2. [প্রজেক্ট স্ট্রাকচার](#-প্রজেক্ট-স্ট্রাকচার-project-structure)
3. [লোকাল সেটআপ (বাংলা গাইড)](#-লোকাল-সেটআপ-বাংলা-গাইড)
4. [Render ডিপ্লয়মেন্ট (বাংলা গাইড)](#-render-ডিপ্লয়মেন্ট-বাংলা-গাইড)
5. [এনভায়রনমেন্ট ভ্যারিয়েবল](#-এনভায়রনমেন্ট-ভ্যারিয়েবল-environment-variables)
6. [কমান্ড লিস্ট](#-কমান্ড-লিস্ট-command-list)
7. [ওনার কন্ট্রোল প্যানেল](#-ওনার-কন্ট্রোল-প্যানেল-owner-control-panel)
8. [গেমস গাইড](#-গেমস-গাইড-games-guide)
9. [ইকোনমি সিস্টেম](#-ইকোনমি-সিস্টেম-economy-system)
10. [AI ফিচারস](#-ai-ফিচারস-ai-features)
11. [ডাটাবেস স্কিমা](#-ডাটাবেস-স্কিমা-database-schema)
12. [টেস্টিং ও ভেরিফিকেশন](#-টেস্টিং-ও-ভেরিফিকেশন-testing--verification)
13. [সিকিউরিটি](#-সিকিউরিটি-security)
14. [সীমাবদ্ধতা (Limitations)](#-সীমাবদ্ধতা-limitations)

---

## ✨ ফিচার সমূহ (Features)

| ক্যাটাগরি | ফিচার |
|---|---|
| 🤖 **AI** | AI Chat (কনটেক্স্ট সহ), AI Text, AI Image Generation, Translate, Summarize, Code Assistant, Q&A, টাইপিং ইন্ডিকেটর, লং-রেসপন্স চাংকিং, টাইমআউট + এরর হ্যান্ডলিং |
| 👥 **গ্রুপ ম্যানেজমেন্ট** | Welcome/Goodbye, Custom Welcome Text, Rules, Notes, Anti-Link, Anti-Spam, Anti-Flood, Anti-Forward, Custom Word Filter, CAPTCHA, Slow Mode, Auto Delete, AFK, Admin List, Chat Info, Report, গ্রুপ অ্যাডমিন প্যানেল |
| 🛡️ **মডারেশন** | `/ban` `/unban` `/mute` `/unmute` `/kick` `/restrict` `/warn` `/warnings` `/resetwarn` `/purge` `/pin` `/unpin` `/promote` `/demote` `/id` `/info` — রিপ্লাই ও ইউজার ID দুইভাবেই কাজ করে, পারমিশন চেক, অ্যাডমিন/ওনার প্রোটেকশন, অ্যাকশন লগিং |
| 🎮 **গেমস** | Number Guess, Rock Paper Scissors, Dice, Quiz Challenge, Math Challenge, Word Scramble, Riddle, Coin Flip, Tic Tac Toe (vs Bot + vs Friend), Multiplayer Quiz — সবগুলোতেই XP/কয়েন রিওয়ার্ড, স্কোর ও লিডারবোর্ড |
| 💰 **ইকোনমি** | Wallet, Balance, Daily Bonus, Coin Transfer, XP/Level, Shop, Inventory, Leaderboard, Transaction History — সব ব্যালেন্স পরিবর্তন SQLite ট্রানজ্যাকশনে (ডুপ্লিকেট রিওয়ার্ড অসম্ভব) |
| 👑 **ওনার প্যানেল** | Dashboard, Total Users/Groups/Active Users, Broadcast, User Ban, Admin Management, Maintenance Mode, Bot Settings, Group Settings, DB Backup, Activity Logs, Error Logs, Restart Guide |
| 🌍 **ভাষা** | সম্পূর্ণ বাংলা + English UI, `/language` দিয়ে সুইচ, প্রতিটি মেসেজে ব্র্যান্ড কালার |

---

## 📁 প্রজেক্ট স্ট্রাকচার (Project Structure)

```
BMT_ULTIMATE_AI/
├── bot.py                  # এন্ট্রিপয়েন্ট, Application বিল্ড, error handler, graceful shutdown
├── config.py               # সব environment variable এখান থেকে পড়া হয় (কোনো secret hardcoded নেই)
├── requirements.txt
├── render.yaml             # Render Background Worker + Persistent Disk কনফিগ
├── .env.example
├── README.md
├── database/
│   ├── __init__.py
│   ├── init.py             # DB বুটস্ট্র্যাপ: কানেক্ট, স্কিমা, ডিফল্ট সেটিংস
│   ├── db.py               # Async SQLite কোর + economy/game/session হেল্পার
│   └── models.py           # সব CREATE TABLE + index ও PRAGMA
├── handlers/
│   ├── __init__.py         # register_all(app)
│   ├── start.py            # /start /help /language /ping /stats + মেনু রাউটার
│   ├── admin.py            # admin list, chat info, user info, report
│   ├── moderation.py       # সব মডারেশন কমান্ড
│   ├── group.py            # গ্রুপ সেটিংস, প্রোটেকশন, CAPTCHA, AFK, admin panel
│   ├── economy.py          # wallet, daily, transfer, shop, inventory, leaderboard
│   ├── games.py            # ১০টি গেম + গেম কলব্যাক রাউটার
│   ├── game_data.py        # বাংলা/ইংরেজি quiz, scramble, riddle কনটেন্ট
│   ├── ai.py               # AI chat/image/translate/summarize/code/ask
│   └── owner.py            # ওনার কন্ট্রোল প্যানেল
├── services/
│   ├── __init__.py         # AIServices (শেয়ার্ড httpx ক্লায়েন্ট)
│   ├── text_ai.py          # টেক্সট AI (POST → GET fallback, timeout, error mapping)
│   ├── image_ai.py         # ইমেজ AI (URL-encode + ডাউনলোড + bytes)
│   ├── backup.py           # VACUUM INTO ব্যাকআপ + ফাইল-কপি fallback + prune
│   └── economy.py          # শপ ক্যাটালগ, আইটেম ইফেক্ট, 2x বুস্ট রিওয়ার্ড
├── keyboards/
│   ├── menus.py            # Reply keyboard (main/tools/group)
│   └── inline.py           # সব inline keyboard (owner panel, গেম, শপ, AI)
├── utils/
│   ├── helpers.py          # guard(), safe_reply(), chunking, ফরম্যাটিং, লগিং
│   ├── permissions.py      # owner/admin চেক, বট রাইট চেক, target resolution
│   ├── language.py         # বাংলা + English স্ট্রিং টেবিল
│   └── state.py            # ইন-মেমরি flood/spam/CAPTCHA স্টেট
├── tools/
│   ├── verify.py           # স্ট্যাটিক ভেরিফিকেশন (সিনট্যাক্স, ইমপোর্ট, কমান্ড, বাটন, DB)
│   └── smoke_test.py       # রানটাইম স্মোক টেস্ট (মকড টেলিগ্রাম অবজেক্ট সহ)
└── data/                   # লোকাল DB ও ব্যাকআপ ফোল্ডার
```

---

## 🛠 লোকাল সেটআপ (বাংলা গাইড)

### ধাপ ১ — প্রি-রিকোয়ারমেন্ট

- **Python 3.10 বা তার বেশি** ইনস্টল করুন (`python3 --version` দিয়ে যাচাই করুন)
- একটি Telegram বট লাগবে — [BotFather](https://t.me/BotFather) থেকে টোকেন নিন

### ধাপ ২ — BotFather সেটআপ (বাংলা)

1. Telegram-এ [@BotFather](https://t.me/BotFather) ওপেন করুন
2. `/newbot` পাঠান → বটের নাম দিন (যেমন `BMT Ultimate AI`)
3. একটি username দিন (যেমন `bmt_ultimate_ai_bot`)
4. BotFather যে **token** দেবে সেটি কপি করে রাখুন — এটি কখনো git-এ commit করবেন না
5. `/setcommands` → কমান্ড লিস্ট পাঠাতে পারেন (না পাঠালেও বট চলবে)

### ধাপ ৩ — আপনার Telegram আইডি বের করা (OWNER_ID)

1. [@userinfobot](https://t.me/userinfobot) ওপেন করে `/start` পাঠান
2. যে আইডি দেখাবে (যেমন `123456789`) — সেটিই আপনার `OWNER_ID`

> ⚠️ `OWNER_ID` সেই আইডি যেটা শুধু **আপনি** জানেন। এটাই ওনার প্যানেলের চাবিকাঠি।

### ধাপ ৪ — কোড ডাউনলোড ও ডিপেন্ডেন্সি

```bash
cd BMT_ULTIMATE_AI
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### ধাপ ৫ — এনভায়রনমেন্ট সেটআপ

```bash
cp .env.example .env
```

`.env` ফাইলে এভাবে পূরণ করুন:

```env
BOT_TOKEN=123456789:AAExampleTokenFromBotFather
OWNER_ID=1234567890
DATABASE_PATH=data/bmt_ultimate.db
TEXT_AI_API=https://text.pollinations.ai/apni+ekta+honda
IMAGE_AI_API=https://image.pollinations.ai/prompt/
```

### ধাপ ৬ — বট চালু করুন

```bash
python bot.py
```

সফল হলে লগ দেখাবে:

```
2026-01-01 10:00:00 | INFO | bmt | Bot online as @bmt_ultimate_ai_bot (id=123456789)
2026-01-01 10:00:00 | INFO | bmt.db | Database ready at data/bmt_ultimate.db
```

### ধাপ ৭ — গ্রুপে যোগ করুন

1. বটকে আপনার গ্রুপে যোগ করুন
2. **অ্যাডমিন করুন** এবং এই অনুমতিগুলো দিন:
   - ✅ Delete messages
   - ✅ Ban users
   - ✅ Restrict members
   - ✅ Pin messages
   - ✅ Promote members
   - ✅ Change group info
   - ✅ Invite users
3. গ্রুপে `/adminpanel` লিখে সেটিংস খুলুন

### ধাপ ৮ — ভেরিফাই করুন (ঐচ্ছিক কিন্তু প্রস্তাবিত)

```bash
python tools/verify.py       # স্ট্যাটিক চেক: সিনট্যাক্স, ইমপোর্ট, কমান্ড, বাটন, ডাটাবেস
python tools/smoke_test.py   # রানটাইম চেক: প্রতিটি কমান্ড একবার চালিয়ে দেখা
```

---

## ☁️ Render ডিপ্লয়মেন্ট (বাংলা গাইড)

### ধাপ ১ — কোড GitHub-এ পাঠান

```bash
git init
git add .
git commit -m "BMT ULTIMATE AI — initial release"
git branch -M main
git remote add origin https://github.com/<your-user>/BMT_ULTIMATE_AI.git
git push -u origin main
```

> 🔒 `BOT_TOKEN` কখনো commit করবেন না। `.env` ফাইলটি `.gitignore`-এ আছে — খেয়াল করুন।

### ধাপ ২ — Render-এ Background Worker তৈরি করুন

1. [render.com](https://render.com) এ লগইন করুন → **New → Background Worker**
2. **Connect repository** → আপনার GitHub repo সিলেক্ট করুন
3. নিচের সেটিংস দিন:

| সেটিং | মান |
|---|---|
| Name | `bmt-ultimate-ai` |
| Region | `Singapore` (আপনার ইউজারের কাছাকাছি) |
| Branch | `main` |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `python bot.py` |
| Instance Type | `Starter` (ডিস্কের জন্য পেইড প্ল্যান লাগবে) |

> অথবা repository-এর `render.yaml` ফাইলটি থাকলে Render সেটি অটো-ডিটেক্ট করে "Apply" বাটন দেখাবে।

### ধাপ ৩ — Environment Variables সেট করুন

Render ড্যাশবোর্ডে **Environment** ট্যাবে গিয়ে যোগ করুন:

| Key | Value | নোট |
|---|---|---|
| `BOT_TOKEN` | *(আপনার টোকেন)* | **Secret** — sync: false |
| `OWNER_ID` | *(আপনার নিউমেরিক আইডি)* | **Secret** — sync: false |
| `DATABASE_PATH` | `/var/data/bmt_ultimate.db` | Persistent Disk-এর পাথ |
| `TEXT_AI_API` | `https://text.pollinations.ai/apni+ekta+honda` | |
| `IMAGE_AI_API` | `https://image.pollinations.ai/prompt/` | |
| `AI_MODEL` | `openai` | |
| `IMAGE_MODEL` | `flux` | |
| `ADMIN_IDS` | *(ঐচ্ছিক)* | অতিরিক্ত বট অ্যাডমিন, কমা দিয়ে |
| `LOG_LEVEL` | `INFO` | |
| `PYTHONUNBUFFERED` | `1` | লগ সাথে সাথে দেখতে |

### ধাপ ৪ — Persistent Disk যোগ করুন

**Disks** ট্যাবে → **Add Disk**:

- Name: `bmt-data`
- Mount Path: `/var/data`
- Size: `1 GB` (পেইড প্ল্যানে পাওয়া যায়)

এতে SQLite ফাইল `/var/data/bmt_ultimate.db`-এ সেভ হবে এবং রিস্টার্টেও ডেটা মুছে যাবে না।

> ⚠️ **Free প্ল্যানে Persistent Disk নেই** — সেখানে প্রতিটি রিস্টার্টে ডেটাবেস রিসেট হবে। ডেটা টিকাতে `Starter` (~$7/মাস) প্ল্যান লাগবে। চাইলে বিকল্প হিসেবে Railway/VPS-এ একই `render.yaml`-এর মতো চালাতে পারেন।

### ধাপ ৫ — Deploy ও যাচাই

1. **Create Worker** / **Apply** চাপুন
2. **Logs** ট্যাবে লগ দেখুন — `Bot online as @...` দেখলেই বট চালু
3. Telegram-এ `/start` লিখে টেস্ট করুন
4. `/owner` লিখে ওনার প্যানেল খুলুন

### ধাপ ৬ — আপডেট ডিপ্লয় করা

```bash
git add . && git commit -m "update" && git push
```

Render অটো-ডিপ্লয় করবে (না হলে ড্যাশবোর্ডে **Manual Deploy** চাপুন)।

---

## 🔐 এনভায়রনমেন্ট ভ্যারিয়েবল (Environment Variables)

| Variable | Required | Default | বিবরণ |
|---|:---:|---|---|
| `BOT_TOKEN` | ✅ | — | BotFather থেকে পাওয়া টোকেন |
| `OWNER_ID` | ✅ | — | ওনারের Telegram নিউমেরিক আইডি |
| `DATABASE_PATH` | ➖ | `data/bmt_ultimate.db` | SQLite ফাইলের পাথ |
| `TEXT_AI_API` | ➖ | `https://text.pollinations.ai/apni+ekta+honda` | টেক্সট AI এন্ডপয়েন্ট |
| `IMAGE_AI_API` | ➖ | `https://image.pollinations.ai/prompt/` | ইমেজ AI এন্ডপয়েন্ট |
| `AI_MODEL` | ➖ | `openai` | টেক্সট মডেল |
| `IMAGE_MODEL` | ➖ | `flux` | ইমেজ মডেল |
| `AI_TIMEOUT` | ➖ | `90` | AI রিকোয়েস্ট টাইমআউট (সেকেন্ড) |
| `AI_CONTEXT_MESSAGES` | ➖ | `8` | AI চ্যাটে কতটি মেসেজ মনে রাখবে |
| `REQUEST_TIMEOUT` | ➖ | `30` | HTTP টাইমআউট |
| `ADMIN_IDS` | ➖ | — | অতিরিক্ত বট অ্যাডমিন (কমা/সেমিকোলন দিয়ে) |
| `SUPPORT_USERNAME` | ➖ | — | সাপোর্ট হ্যান্ডেল |
| `PUBLIC_GROUP` | ➖ | — | পাবলিক গ্রুপ হ্যান্ডেল |
| `LOG_CHANNEL` | ➖ | — | লগ চ্যানেল |
| `LOG_LEVEL` | ➖ | `INFO` | লগ লেভেল |
| `MAINTENANCE_MODE` | ➖ | `false` | শুরুতেই মেইনটেন্যান্স মোড চালু |
| `DAILY_REWARD` | ➖ | `250` | ডেইলি বোনাস কয়েন |
| `DAILY_STREAK_BONUS` | ➖ | `50` | স্ট্রিক বোনাস |
| `MAX_BACKUPS` | ➖ | `5` | কতগুলো ব্যাকআপ রাখবে |
| `BACKUP_DIR` | ➖ | `data/backups` | ব্যাকআপ ফোল্ডার |
| `RATE_LIMIT_SECONDS` | ➖ | `0.6` | ব্রডকাস্টের মধ্যে বিরতি |
| `TRANSFER_FEE_PERCENT` | ➖ | `2` | কয়েন ট্রান্সফার ফি (%) |

> `TEXT_AI_API`-এর পাথে `/apni+ekta+honda` অংশটি একটি **নমুনা প্রম্পট** — বট রানটাইমে সেটির বদলে আপনার আসল প্রম্পট বসিয়ে URL-টি তৈরি করে। শুধু হোস্ট (`https://text.pollinations.ai`) ব্যবহার করা হয়।

---

## 📋 কমান্ড লিস্ট (Command List)

**৯৪টি কমান্ড** — সবগুলোই রেজিস্টার্ড ও কার্যকর।

### 🤖 AI

| কমান্ড | বিবরণ |
|---|---|
| `/ai <prompt>` | এক-শট AI টেক্সট জেনারেশন |
| `/chat` | কনটেক্স্ট সহ AI কথোপকথন চালু/বন্ধ (আবার লিখলে বন্ধ হবে) |
| `/clear` | AI কথোপকথনের কনটেক্স্ট মুছে ফেলা |
| `/imagine <prompt>` | AI দিয়ে ইমেজ জেনারেশন |
| `/translate <text> [bn\|en]` | অনুবাদ (লক্ষ্য ভাষা না দিলে আপনার ভাষা) |
| `/summarize <text>` | সারাংশ |
| `/code <task> [language]` | কোড অ্যাসিস্ট্যান্ট |
| `/ask <question>` | প্রশ্নের উত্তর |

### 🛡️ মডারেশন (রিপ্লাই অথবা ইউজার ID দিয়ে)

| কমান্ড | বিবরণ |
|---|---|
| `/ban` | ব্যান |
| `/unban` | আনব্যান |
| `/mute` | মিউট (ডিফল্ট ২৪ ঘণ্টা; `/mute 60` = ৬০ মিনিট) |
| `/unmute` | আনমিউট |
| `/kick` | গ্রুপ থেকে বের করে দেওয়া |
| `/restrict <minutes>` | রেস্ট্রিক্ট (পিন/ইনভাইট/ইনফো পরিবর্তন বন্ধ) |
| `/warn [reason]` | সতর্কতা (লিমিট হলে স্বয়ংক্রিয় মিউট) |
| `/warnings` | সতর্কতার তালিকা |
| `/resetwarn` | সতর্কতা রিসেট |
| `/purge [count]` | মেসেজ মুছে ফেলা (রিপ্লাই করলে ওই মেসেজ থেকে) |
| `/pin` | মেসেজ পিন (রিপ্লাই করে) |
| `/unpin` | আনপিন |
| `/promote` | অ্যাডমিন প্রমোট |
| `/demote` | ডিমোট |
| `/id` | ইউজার ও চ্যাট আইডি |
| `/info` | বিস্তারিত ইউজার তথ্য |

### 👥 গ্রুপ ম্যানেজমেন্ট

| কমান্ড | বিবরণ |
|---|---|
| `/adminpanel` | গ্রুপ অ্যাডমিন ইনলাইন প্যানেল |
| `/protection` | প্রোটেকশন স্ট্যাটাস দেখানো |
| `/setwelcome <text>` | কাস্টম ওয়েলকাম টেক্সট |
| `/setgoodbye <text>` | কাস্টম গুডবাই টেক্সট |
| `/rules` | গ্রুপের নিয়ম দেখানো |
| `/setrules <text>` | নিয়ম সেট |
| `/clearrules` | নিয়ম মুছে ফেলা |
| `/note <text>` | গ্রুপ নোট সেট |
| `/notes` | নোট দেখানো |
| `/clearnotes` | নোট মুছে ফেলা |
| `/antilink` | অ্যান্টি-লিংক টগল |
| `/antispam` | অ্যান্টি-স্প্যাম টগল |
| `/antiflood` | অ্যান্টি-ফ্লাড টগল |
| `/antiforward` | অ্যান্টি-ফরওয়ার্ড টগল |
| `/captcha` | CAPTCHA ভেরিফিকেশন টগল |
| `/wordfilter add\|del\|list [word]` | কাস্টম ওয়ার্ড ফিল্টার |
| `/slowmode <seconds>` | স্লো মোড সেট |
| `/autodelete <seconds>` | বটের মেসেজ অটো-ডিলিট |
| `/afk [reason]` | AFK সেট |
| `/unafk` | AFK মুছে ফেলা |
| `/adminlist` (বা `/admins`) | অ্যাডমিন তালিকা |
| `/chatinfo` (বা `/groupinfo`) | চ্যাট তথ্য |
| `/userinfo` | ইউজার তথ্য |
| `/report` | কোনো মেসেজে রিপ্লাই করে রিপোর্ট |

### 💰 ইকোনমি

| কমান্ড | বিবরণ |
|---|---|
| `/balance` (বা `/wallet`) | ওয়ালেট, XP, লেভেল ও প্রোগ্রেস বার |
| `/daily` | ডেইলি বোনাস (২৪ ঘণ্টায় একবার) |
| `/transfer <@user\|id> <amount>` | কয়েন ট্রান্সফার (২% ফি) |
| `/shop` | শপ |
| `/buy <item>` | আইটেম কেনা |
| `/inventory` | ইনভেন্টরি |
| `/leaderboard` (বা `/ranks`) | লিডারবোর্ড (কয়েন/XP/লেভেল) |
| `/transactions` | লেনদেনের ইতিহাস |
| `/profile` | আপনার প্রোফাইল ও স্ট্যাটস |

### 🎮 গেমস (সবগুলোতেই বাটন + XP + কয়েন + স্কোর)

| কমান্ড | বিবরণ |
|---|---|
| `/games` | গেম মেনু |
| `/guess` | নাম্বার গেস (Easy/Medium/Hard, রেঞ্জ নারো করে অনুমান) |
| `/rps` | রক পেপার সিসরস |
| `/dice` | ডাইস রোলার (১–৬টি ডাইস) |
| `/quiz` | কুইজ চ্যালেঞ্জ (বাংলা + English, "Next question" বাটন সহ) |
| `/math` | ম্যাথ চ্যালেঞ্জ (যোগ/বিয়োগ/গুণ) |
| `/scramble` | ওয়ার্ড স্ক্র্যাম্বল (হিন্ট বাটন সহ) |
| `/riddle` | ধাঁধা (হিন্ট বাটন সহ) |
| `/coin` | কয়েন ফ্লিপ |
| `/tictactoe` | টিক-ট্যাক-টো — **vs Bot** (মিনিম্যাক্স) অথবা **vs Friend** |
| `/multiquiz` | মাল্টিপ্লেয়ার কুইজ (Join → Start, ৫টি প্রশ্ন, সেরা জিতে) |
| `/gamelb <game>` | গেম-ভিত্তিক লিডারবোর্ড |

### 👑 ওনার (শুধু `OWNER_ID`)

| কমান্ড | বিবরণ |
|---|---|
| `/owner` | ইনলাইন কন্ট্রোল প্যানেল |
| `/broadcast` | সব ইউজারে ব্রডকাস্ট (কনফার্ম সহ) |
| `/banuser <id>` / `/unbanuser <id>` | ইউজার ব্যান/আনব্যান |
| `/addadmin <id>` / `/rmadmin <id>` | বট অ্যাডমিন যোগ/সরানো |
| `/maintenance on\|off` | মেইনটেন্যান্স মোড |
| `/dbbackup` | ডাটাবেস ব্যাকআপ তৈরি ও ফাইল পাঠানো |
| `/logs` / `/errors` | অ্যাক্টিভিটি ও এরর লগ |
| `/settings` | বট সেটিংস দেখা |
| `/setkey <key> <value>` | সেটিং বদলানো |
| `/restart` | রিস্টার্ট নির্দেশনা |

### ℹ️ সাধারণ

| কমান্ড | বিবরণ |
|---|---|
| `/start` | শুরু + মেনু |
| `/help` | সব কমান্ডের তালিকা |
| `/about` | বট সম্পর্কে |
| `/language` / `/setlang en\|bn` | ভাষা পরিবর্তন |
| `/ping` | লেটেন্সি ও DB রেসপন্স টাইম |
| `/stats` | পাবলিক স্ট্যাটস |
| `/cancel` | চলমান অ্যাকশন বাতিল |

---

## 👑 ওনার কন্ট্রোল প্যানেল (Owner Control Panel)

`/owner` লিখলে একটি প্রিমিয়াম ইনলাইন-কীবোর্ড প্যানেল খুলবে:

| বাটন | কাজ |
|---|---|
| 📊 **Dashboard** | মোট ইউজার, সক্রিয় ইউজার (২৪ ঘণ্টা), ব্যান, গ্রুপ, মোট কয়েন/XP, গেম রেকর্ড, ব্রডকাস্ট সংখ্যা |
| 👥 **Users** | সাম্প্রতিক ইউজার + এক ক্লিকে ব্যান |
| 📣 **Broadcast** | মেসেজ লিখে কনফার্ম → সব ইউজারে পাঠানো (ফলাফলসহ রিপোর্ট) |
| 👑 **Admins** | গ্লোবাল বট অ্যাডমিন লিস্ট, যোগ/সরানো |
| 🔧 **Maintenance** | মেইনটেন্যান্স মোড ON/OFF (ON থাকলে শুধু ওনার বট ব্যবহার করতে পারবেন) |
| ⚙️ **Settings** | সব সেটিংস ও ডেটাবেস পাথ |
| 👥 **Groups** | গ্রুপ তালিকা → গ্রুপ বন্ধ/চালু করা |
| 🚫 **Banned** | ব্যান করা ইউজারের তালিকা |
| 💾 **Backup** | ডাটাবেস ব্যাকআপ তৈরি + ফাইল আপলোড |
| 📜 **Logs** | সাম্প্রতিক অ্যাক্টিভিটি লগ |
| ❌ **Errors** | সাম্প্রতিক এরর লগ |
| ♻️ **Restart** | রিস্টার্ট নির্দেশনা |

> 🔒 **সুরক্ষা:** প্যানেলের প্রতিটি বাটন ও কমান্ড `OWNER_ID`-এর আইডি যাচাই করে। অন্য কেউ একটানা callback পাঠালেও কিছুই ঘটবে না।

---

## 🎮 গেমস গাইড (Games Guide)

- **Number Guess** — `/guess` → কঠিনতা বেছে নিন → বাটন দিয়ে রেঞ্জ সংকুচিত করুন → শেষে নাম্বার বাটনে চাপুন। প্রতিটি অনুমানে ১ স্পিন লাগে; স্পিন শেষ হলে খেলা যায় কিন্তু রিওয়ার্ড পাওয়া যায় না (নতুন স্পিন `/shop` থেকে কিনুন)।
- **Rock Paper Scissors** — `/rps` → ✊✋✌️ বাটন। জিতলে ৩০ কয়েন + ১৫ XP।
- **Dice** — `/dice` → ১–৬টি ডাইস ঘোরান।
- **Quiz Challenge** — `/quiz` → ৪টি অপশন, "🔁 Next question" বাটন। বাংলা + English প্রশ্ন।
- **Math Challenge** — `/math` → যোগ/বিয়োগ/গুণ, ৪টি অপশন।
- **Word Scramble** — `/scramble` → গুলিয়ে দেওয়া শব্দ, "💡 Hint" বাটন, উত্তর টাইপ করুন।
- **Riddle** — `/riddle` → ধাঁধা, "💡 Hint" বাটন, উত্তর টাইপ করুন।
- **Coin Flip** — `/coin` → "🪙 Flip" বাটন।
- **Tic Tac Toe** — `/tictactoe` → **vs Bot** (মিনিম্যাক্স অ্যালগরিদম, সত্যিই কঠিন) অথবা **vs Friend** (অন্য মেম্বার O হিসেবে যোগ দেয়)।
- **Multiplayer Quiz** — `/multiquiz` → সবাই "➕ Join" চাপে → "▶️ Start" → ৫টি প্রশ্ন, ১০ পয়েন্ট/সঠিক উত্তর, শেষে সেরা প্লেয়ার ঘোষিত ও পুরস্কার পায়।

সব গেমের স্কোর `game_scores` টেবিলে জমা হয় এবং `/gamelb <game>` দিয়ে দেখা যায়।

---

## 💰 ইকোনমি সিস্টেম (Economy System)

- **স্টার্ট কয়েন:** ১০০ (নতুন ইউজারকে)
- **XP ও লেভেল:** লেভেল ১ থেকে শুরু; পরের লেভেলের জন্য প্রয়োজন `100 + 50×(লেভেল-1)` XP
- **ডেইলি বোনাস:** ২৫০ কয়েন + ২৫ XP (২৪ ঘণ্টায় একবার; পরের দিনে স্ট্রিক বোনাস +৫০)
- **ট্রান্সফার:** ২% ফি, সর্বোচ্চ ১০০,০০০ কয়েন একবারে
- **শপ আইটেম:**

| আইটেম | দাম | ইফেক্ট |
|---|---:|---|
| VIP Badge (7 days) | ৫০০০ | প্রোফাইলে VIP ব্যাজ ৭ দিন |
| 2x Coin Boost (24h) | ৩০০০ | ২৪ ঘণ্টা সব কয়েন রিওয়ার্ড দ্বিগুণ |
| Extra Spins x5 | ১৫০০ | নাম্বার গেসে ৫টি অতিরিক্ত স্পিন |
| Elite Title | ২৫০০ | স্থায়ী "⭐ BMT Elite" টাইটেল |
| Ultimate Bundle | ৯০০০ | উপরের সব একসাথে |

> 🔐 **ব্যালেন্স নিরাপত্তা:** প্রতিটি কয়েন যোগ/খরচ/ট্রান্সফার `BEGIN IMMEDIATE` ট্রানজ্যাকশনের ভিতরে ঘটে, এবং ডেইলি বোনাস atomic `UPDATE ... WHERE daily_claimed_at <= datetime('now','-24 hours')` দিয়ে ক্লেইম হয় — তাই একই ইউজার দুইবার বোনাস পেতে পারে না।

---

## 🤖 AI ফিচারস (AI Features)

- **টেক্সট AI** — `TEXT_AI_API`-এর হোস্ট ব্যবহার করে প্রম্পট URL-encode করে **POST (JSON)** চেষ্টা করে; ব্যর্থ হলে **GET** (`/{prompt}`) ফলব্যাক করে। দুটোই টাইমআউট সহ।
- **ইমেজ AI** — প্রম্পট `urllib.parse.quote` দিয়ে নিরাপদে URL-encode হয় (`/prompt/{encoded}`), ইমেজ বাইটস ডাউনলোড করে `send_photo` দিয়ে পাঠানো হয়। কনটেন্ট-টাইপ ও সাইজ যাচাই করা হয়।
- **টাইপিং ইন্ডিকেটর** — AI চাইলে `send_chat_action("typing")` পাঠানো হয়।
- **লং রেসপন্স** — ৪০০০ অক্ষরের বেশি উত্তর প্যারাগ্রাফ বাউন্ডে ভাঙে।
- **কনটেক্সট** — AI চ্যাট মোডে শেষ `AI_CONTEXT_MESSAGES`টি মেসেজ মনে রাখে (SQLite `ai_context` টেবিলে)। `/clear` দিয়ে মুছে ফেলা যায়।
- **এরর হ্যান্ডলিং** — টাইমআউট, HTTP এরর, নেটওয়ার্ক এরর সব ধরা হয় এবং ইউজারকে পরিষ্কার মেসেজ দেখানো হয় (`/errors` দিয়ে ওনার লগ দেখতে পারেন)।
- 🔒 **কোনো API secret প্রয়োজন নেই এবং কোথাও প্রকাশ করা হয় না।**

---

## 🗄 ডাটাবেস স্কিমা (Database Schema)

SQLite + WAL মোড + foreign keys ON। প্রতিটি টেবিলে `IF NOT EXISTS`, তাই বুটের সময় স্কিমা নিরাপদে আপডেট হয়।

| টেবিল | কাজ |
|---|---|
| `users` | ইউজার প্রোফাইল, ভাষা, ব্যান, ওয়ার্নিং কাউন্টার, লাস্ট সিন |
| `groups` | গ্রুপ সেটিংস (welcome/goodbye/rules/notes + সব প্রোটেকশন টগল) |
| `admins` | গ্রুপ/গ্লোবাল অ্যাডমিন (chat_id=0 মানে গ্লোবাল বট অ্যাডমিন) |
| `warnings` | সতর্কতার ইতিহাস (active ফ্ল্যাগ সহ) |
| `filters` | কাস্টম ওয়ার্ড ফিল্টার |
| `economy` | কয়েন, XP, লেভেল, ডেইলি টাইমস্ট্যাম্প, VIP/বুস্ট, স্পিন, টাইটেল |
| `transactions` | প্রতিটি কয়েন লেনদেনের লগ (balance_after সহ) |
| `inventory` | কেনা আইটেম ও পরিমাণ |
| `game_scores` | গেম-ভিত্তিক জয়/পরাজয়/ড্র/XP/কয়েন |
| `game_sessions` | চলমান গেম স্টেট (JSON), স্ট্যাটাসসহ |
| `notes` | গ্রুপ নোট |
| `settings` | বট সেটিংস (key-value) |
| `logs` | অ্যাকশন ও এরর লগ |
| `broadcasts` | ব্রডকাস্ট ইতিহাস (মোট/সফল/ব্যর্থ) |
| `afk` | গ্রুপ পরিবর্তনী AFK অবস্থা |
| `ai_sessions` | AI চ্যাট সেশন (active/ended) |
| `ai_context` | AI কথোপকথনের মেসেজ ইতিহাস |

ইন্ডেক্স: `users(last_seen)`, `users(is_banned)`, `admins(user_id)`, `warnings(chat_id,user_id)`, `filters(chat_id)`, `transactions(user_id)`, `inventory(user_id)`, `game_scores(game)`, `game_sessions(user_id)`, `game_sessions(chat_id,game,status)`, `notes(chat_id)`, `logs(id)`, `logs(level,id)`, `ai_sessions(user_id)`, `ai_context(user_id,id)`.

---

## 🧪 টেস্টিং ও ভেরিফিকেশন (Testing & Verification)

### স্বয়ংক্রিয় চেক

```bash
python tools/verify.py       # 20টি স্ট্যাটিক চেক
python tools/smoke_test.py   # 140টি রানটাইম চেক
```

`verify.py` যা যাচাই করে:
1. ✅ সব `.py` ফাইল কম্পাইল হয়
2. ✅ সব ২৫টি মডিউল ইমপোর্ট হয়
3. ✅ হেল্প-মেনুতে থাকা ৬০টি কমান্ড + স্পেক-চাওয়া ৮৮টি কমান্ড রেজিস্টার্ড
4. ✅ সব ৮টি কলব্যাক রাউটার রেজিস্টার্ড
5. ✅ ১৪৬টি ইনলাইন বাটনের **প্রতিটিই** একটি আসল হ্যান্ডলারে পৌঁছায় (কোনো ডেড বাটন নেই)
6. ✅ ডাটাবেস ইনিট, ডেইলি একবারই ক্লেইম হয়, ট্রান্সফার অ্যাটমিক, ইনভেন্টরি/স্কোর/লগ কাজ করে

`smoke_test.py` মকড টেলিগ্রাম অবজেক্ট দিয়ে প্রতিটি কমান্ড ও কলব্যাক একবার করে চালায় (নেটওয়ার্ক ছাড়া) — মাল্টিপ্লেয়ার কুইজ, CAPTCHA, প্রোটেকশন ও ব্রডকাস্টসহ ১৪০টি চেক। এটি স্বয়ংক্রিয়ভাবে খুঁজে দেয় কোনো মেসেজে অনুশ্নবদ্ধ `{placeholder}` বাকি আছে কি না।

### ম্যানুয়াল চেকলিস্ট

**বেসিক**
- [ ] `/start` → মেনু ও ইনলাইন বাটন আসে
- [ ] `/language` → বাংলা/English বাটন → ভাষা বদলায়, পরের মেসেজ বাংলায় আসে
- [ ] `/help` → সব কমান্ডের তালিকা
- [ ] `/ping` → লেটেন্সি ও DB টাইম
- [ ] `/cancel` → চলমান AI ইনপুট বাতিল

**গ্রুপ**
- [ ] বট অ্যাডমিন করার পরে `/adminpanel` খোলে
- [ ] Anti-Link চালু করে লিংক পাঠালে মেসেজ ডিলিট হয় ও অ্যাডমিনকে নোটিফাই হয়
- [ ] Anti-Flood চালু করে দ্রুত মেসেজ পাঠালে মিউট হয়
- [ ] Anti-Forward চালু করে ফরওয়ার্ড করলে মেসেজ ডিলিট হয়
- [ ] `/wordfilter add spam` → "spam" লেখা মেসেজ ডিলিট হয়
- [ ] `/captcha` চালু → নতুন মেম্বারকে ক্যাপচা আসে, ভুল ৩ বারে মিউট
- [ ] `/setwelcome Hi {name}` → নতুন মেম্বারকে ওয়েলকাম
- [ ] `/slowmode 30` → ৩০ সেকেন্ড স্লো মোড
- [ ] `/autodelete 30` → বটের মেসেজ ৩০ সেকেন্ডে ডিলিট
- [ ] `/afk` → পরের মেসেজে AFK নোটিফাই

**মডারেশন**
- [ ] `/ban` (রিপ্লাই) → ব্যান, `/unban` → আনব্যান
- [ ] `/mute 60` → ৬০ মিনিট মিউট
- [ ] `/warn spam` → সতর্কতা, ৩টিতে স্বয়ংক্রিয় মিউট
- [ ] `/purge` (রিপ্লাই) → মেসেজ ডিলিট
- [ ] `/pin` (রিপ্লাই) → পিন
- [ ] অ্যাডমিনকে `/ban` করার চেষ্টা → "শুধু Owner" মেসেজ
- [ ] নন-অ্যাডমিন `/ban` → "Only group admins" মেসেজ

**গেমস**
- [ ] `/guess` → রেঞ্জ বাটন → সঠিক নাম্বারে জয় + কয়েন/XP
- [ ] `/rps` → বাটন → ফলাফল ও রিওয়ার্ড
- [ ] `/dice` → ডাইস ঘোরে
- [ ] `/quiz` → অপশন → সঠিক/ভুল ফিডব্যাক
- [ ] `/scramble` → উত্তর টাইপ → সঠিক/ভুল ফিডব্যাক
- [ ] `/tictactoe` → vs Bot → খেলা শেষ হয়
- [ ] `/multiquiz` → ২ জন Join → Start → ৫ প্রশ্ন → ফলাফল ও ঘোষণা

**ইকোনমি**
- [ ] `/daily` → কয়েন যোগ; সাথে সাথে আবার `/daily` → "আবার আসুন" মেসেজ
- [ ] `/transfer @user 100` → ট্রান্সফার ও রিসিপিয়েন্টকে নোটিফাই
- [ ] `/shop` → `/buy vip` → কয়েন কমে, ইনভেন্টরিতে আইটেম
- [ ] `/leaderboard` → কয়েন/XP/লেভেল ট্যাব বদলায়
- [ ] `/transactions` → লেনদেনের তালিকা

**ওনার প্যানেল**
- [ ] `/owner` → ড্যাশবোর্ডে সঠিক সংখ্যা
- [ ] `/broadcast` → টেক্সট → কনফার্ম → "সম্পন্ন" রিপোর্ট
- [ ] `/dbbackup` → ব্যাকআপ ফাইল আসে
- [ ] `/maintenance on` → অন্য ইউজারের কমান্ড কাজ করে না, `/maintenance off` → আবার চালু
- [ ] অন্য কেউ `/owner` লিখলে → "Owner only" মেসেজ

**AI**
- [ ] `/ai hello` → উত্তর আসে
- [ ] `/chat` → পরের মেসেজের উত্তর আগেরটার সাথে সম্পর্কিত হয়
- [ ] `/imagine a cat` → ছবি আসে
- [ ] `/translate বাংলা লেখা` → ইংরেজি অনুবাদ
- [ ] `/summarize ...` → সারাংশ
- [ ] `/code ...` → কোড ব্লক
- [ ] API বন্ধ থাকলে → পরিষ্কার এরর মেসেজ (ক্র্যাশ না করে)

---

## 🔐 সিকিউরিটি (Security)

- 🔒 টোকেন **শুধুমাত্র** environment variable থেকে আসে — কোডে কোথাও hardcoded নেই
- 🔒 ওনার কমান্ড ও কলব্যাকে `OWNER_ID` যাচাই বাধ্যতামূলক
- 🔒 অ্যাডমিন ও ওনারকে মডারেট করা ব্লক (owner/admin protection)
- 🔒 বটের প্রয়োজনীয় Telegram permission না থাকলে স্পষ্ট এরর মেসেজ
- 🔒 সব SQL parameterized — string interpolation নেই
- 🔒 সব user input যাচাই করা (সংখ্যা, দৈর্ঘ্য, callback payload)
- 🔒 নেটওয়ার্ক কল সবই async + timeout সহ — ইভেন্ট লুপ ব্লক হয় না
- 🔒 ব্রডকাস্ট শুধু ওনার করতে পারেন, ফলাফল রিপোর্ট হয়
- 🔒 প্রাইভেট তথ্য (টোকেন, ইমেইল ইত্যাদি) লগ বা মেসেজে প্রকাশ করা হয় না
- 🔒 রিপোর্টে শুধু প্রাসঙ্গিক তথ্য (আইডি, নাম, মেসেজ) পাঠানো হয়

---

## ⚠️ সীমাবদ্ধতা (Limitations)

সৎভাবে জানিয়ে রাখা হচ্ছে:

1. **Anti-Forward** — ফরওয়ার্ড মেসেজ শনাক্ত করা Telegram অ্যাপের ফরওয়ার্ড মেটাডেটার উপর নির্ভর করে। কিছু পুরোনো/সীমিত বট API ভার্সনে ফরওয়ার্ড ফ্ল্যাগ না থাকলে এই ফিচার কাজ নাও করতে পারে।
2. **Telegram API সীমা** — বট প্রতি সেকেন্ডে সীমিত মেসেজ পাঠাতে পারে। ব্রডকাস্টে `RetryAfter` মেনে বিরতি দেওয়া হয়, তাই অনেক ইউজার থাকলে কিছুক্ষণ সময় লাগবে (সর্বোচ্চ ৫০০০ জন একবারে)।
3. **Purge সীমা** — Telegram একবারে সীমিত সংখ্যক মেসেজ ডিলিট করতে দেয়; বট সর্বোচ্চ ২০০টি মেসেজ ডিলিট করার চেষ্টা করে, বাকিগুলো Telegram-এর নিয়মে বাদ পড়তে পারে।
4. **Slow Mode** — `python-telegram-bot` 21.6-এ `setChatSlowMode` মেথড নেই, তাই কোডটি raw Bot API (`setChatSlowMode`) ব্যবহার করে; নতুন PTB ভার্সনে থাকা নেটিভ মেথডকেও ব্যবহার করে।
5. **AI প্রোভাইডার** — টেক্সট/ইমেজ AI ফ্রি পাবলিক এন্ডপয়েন্টের উপর নির্ভরশীল; প্রোভাইডার ডাউন বা রেট লিমিট থাকলে বট স্পষ্ট এরর মেসেজ দেখায়। কোনো API key প্রয়োজন নেই।
6. **ক্যাপচা** — নতুন মেম্বার ভেরিফাই না করা পর্যন্ত তার মেসেজ ডিলিট হয়। ভেরিফাই করার আগে সে টাইপ করলেও উত্তর ব্যাখ্যা করা হয় (ভুল হলে অ্যাটেম্পট গণনা হয়)।
7. **Tic Tac Toe "vs Friend"** — দুইজনই গ্রুপের সদস্য হতে হবে; O-প্লেয়ার প্রথমবার চাপলেই নির্ধারিত হয়।
8. **Multiplayer Quiz** — এক প্রশ্নের সময় শুধু একজন উত্তর দিতে পারে (প্রথম ক্লিকেই লক হয়ে যায়)।

---

## 📄 লাইসেন্স

MIT License — নিজের উদ্দেশ্যে ব্যবহার, পরিবর্তন ও রিডিস্ট্রিবিউট করা যাবে।

---

<div align="center">

**🖤 BMT ULTIMATE AI**
*BLACK MATRIX TRIBUNAL*

Made with Python · python-telegram-bot · SQLite

</div>
