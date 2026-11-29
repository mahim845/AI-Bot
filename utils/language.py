"""
Bilingual (Bangla / English) string table for BMT ULTIMATE AI.

``t(key, lang, **kwargs)`` resolves a key for the requested language and falls
back to English when a translation is missing.
"""

from __future__ import annotations

import string
from typing import Any

LANG_NAMES: dict[str, str] = {"en": "English", "bn": "বাংলা"}
DEFAULT_LANG = "en"

STRINGS: dict[str, dict[str, str]] = {
    # ------------------------------------------------------------- general
    "start_private": {
        "en": (
            "👋 <b>Welcome to BMT ULTIMATE AI</b>\n"
            "Brand: <b>BLACK MATRIX TRIBUNAL</b>\n\n"
            "I am a premium group management, AI and entertainment bot.\n"
            "Use the menu below or type <code>/help</code> to see every command."
        ),
        "bn": (
            "👋 <b>BMT ULTIMATE AI</b>-এ স্বাগতম\n"
            "ব্র্যান্ড: <b>BLACK MATRIX TRIBUNAL</b>\n\n"
            "আমি একটি প্রিমিয়াম গ্রুপ ম্যানেজমেন্ট, AI ও এন্টারটেইনমেন্ট বট।\n"
            "নিচের মেনু ব্যবহার করুন অথবা <code>/help</code> লিখে সব কমান্ড দেখুন।"
        ),
    },
    "start_group": {
        "en": "🖤 <b>BMT ULTIMATE AI</b> is active in this group.\nAdd me as admin with <code>Delete</code>, <code>Ban</code> and <code>Restrict</code> rights.",
        "bn": "🖤 এই গ্রুপে <b>BMT ULTIMATE AI</b> সক্রিয় আছে।\nআমাকে <code>Delete</code>, <code>Ban</code> ও <code>Restrict</code> অধিকার সহ অ্যাডমিন করুন।",
    },
    "language_prompt": {
        "en": "🌐 <b>Select your language</b>",
        "bn": "🌐 <b>আপনার ভাষা নির্বাচন করুন</b>",
    },
    "language_set": {
        "en": "✅ Language changed to <b>English</b>.",
        "bn": "✅ ভাষা পরিবর্তন করে <b>বাংলা</b> করা হয়েছে।",
    },
    "language_button": {
        "en": "🌐 Language / ভাষা",
        "bn": "🌐 Language / ভাষা",
    },
    "unknown_command": {
        "en": "❌ Unknown command. Try <code>/help</code>.",
        "bn": "❌ অজানা কমান্ড। <code>/help</code> চেষ্টা করুন।",
    },
    "cancelled": {
        "en": "🚫 Cancelled.",
        "bn": "🚫 বাতিল করা হয়েছে।",
    },
    "err_generic": {
        "en": "❌ Something went wrong. Please try again.",
        "bn": "❌ একটি সমস্যা হয়েছে। আবার চেষ্টা করুন।",
    },
    "err_group_only": {
        "en": "⚠️ This command only works inside a group.",
        "bn": "⚠️ এই কমান্ডটি শুধু গ্রুপে কাজ করে।",
    },
    "err_private_only": {
        "en": "⚠️ This command only works in private chat with me.",
        "bn": "⚠️ এই কমান্ডটি শুধু আমার সাথে প্রাইভেট চ্যাটে কাজ করে।",
    },
    "err_owner_only": {
        "en": "🔒 Owner only command.",
        "bn": "🔒 শুধু Owner ব্যবহার করতে পারবেন।",
    },
    "err_admin_only": {
        "en": "⚠️ Only group admins can use this command.",
        "bn": "⚠️ শুধু গ্রুপের অ্যাডমিনরা এই কমান্ডটি ব্যবহার করতে পারবেন।",
    },
    "err_bot_rights": {
        "en": "⚠️ I need <b>{right}</b> permission in this group to do that.",
        "bn": "⚠️ এই কাজটি করতে আমার <b>{right}</b> অধিকার দরকার।",
    },
    "err_user_not_found": {
        "en": "❌ Could not find that user. Reply to a message or pass a numeric user id.",
        "bn": "❌ ব্যবহারকারী পাওয়া যায়নি। কোনো মেসেজে রিপ্লাই করুন অথবা সংখ্যায় ID দিন।",
    },
    "err_no_reply": {
        "en": "❌ Reply to the user's message with this command.",
        "bn": "❌ কমান্ডটি দিয়ে ব্যবহারকারীর মেসেজে রিপ্লাই করুন।",
    },
    "err_no_target": {
        "en": "❌ Target user not found in this chat.",
        "bn": "❌ এই চ্যাটে ব্যবহারকারী পাওয়া যায়নি।",
    },
    "ping_text": {
        "en": "🏓 <b>Pong!</b>\n⏱ Response: <code>{ms} ms</code>\n🗄 DB: <code>{dbms} ms</code>",
        "bn": "🏓 <b>Pong!</b>\n⏱ প্রতিক্রিয়া: <code>{ms} ms</code>\n🗄 DB: <code>{dbms} ms</code>",
    },
    # ------------------------------------------------------------- economy
    "balance_text": {
        "en": "💰 <b>Wallet</b>\n🪙 Coins: <b>{coins}</b>\n⭐ XP: <b>{xp}</b>\n🏅 Level: <b>{level}</b>\n{bar}\n🕒 Next level in <b>{need} XP</b>",
        "bn": "💰 <b>ওয়ালেট</b>\n🪙 কয়েন: <b>{coins}</b>\n⭐ XP: <b>{xp}</b>\n🏅 লেভেল: <b>{level}</b>\n{bar}\n🕒 পরের লেভেলের জন্য আরও <b>{need} XP</b> দরকার",
    },
    "daily_claimed": {
        "en": "⏳ You already claimed your daily bonus. Come back in <b>{left}</b>.",
        "bn": "⏳ আপনি আজকের ডেইলি বোনাসটি ইতিমধ্যে নিয়ে ফেলেছেন। <b>{left}</b> পরে আবার আসুন।",
    },
    "daily_success": {
        "en": "🎁 <b>Daily Bonus Claimed!</b>\n🪙 +{reward} coins (+{bonus} streak bonus)\n⭐ +25 XP\n💰 Balance: <b>{coins}</b>",
        "bn": "🎁 <b>ডেইলি বোনাস পাওয়া হয়েছে!</b>\n🪙 +{reward} কয়েন (+{bonus} স্ট্রিক বোনাস)\n⭐ +25 XP\n💰 ব্যালেন্স: <b>{coins}</b>",
    },
    "transfer_usage": {
        "en": "⚠️ Usage: <code>/transfer @username 100</code>",
        "bn": "⚠️ ব্যবহার: <code>/transfer @username 100</code>",
    },
    "transfer_success": {
        "en": "✅ Sent <b>{sent}</b> coins to {name}.\n💸 Fee: {fee} | 💰 Received: {received}\n💼 Your balance: <b>{balance}</b>",
        "bn": "✅ {name}-কে <b>{sent}</b> কয়েন পাঠানো হয়েছে।\n💸 ফি: {fee} | 💰 পেয়েছেন: {received}\n💼 আপনার ব্যালেন্স: <b>{balance}</b>",
    },
    "transfer_fail": {
        "en": "❌ Transfer failed: {reason}",
        "bn": "❌ ট্রান্সফার ব্যর্থ: {reason}",
    },
    "shop_header": {
        "en": "🛒 <b>BMT Shop</b>\nPick an item to buy with coins.",
        "bn": "🛒 <b>BMT শপ</b>\nকয়েন দিয়ে কেনার জন্য একটি আইটেম বেছে নিন।",
    },
    "buy_success": {
        "en": "✅ Purchased <b>{item}</b> for {price} coins.\n💰 Balance: <b>{coins}</b>",
        "bn": "✅ <b>{item}</b> কেনা হয়েছে {price} কয়েনে।\n💰 ব্যালেন্স: <b>{coins}</b>",
    },
    "buy_fail": {
        "en": "❌ Purchase failed: {reason}",
        "bn": "❌ কেনাকাটা ব্যর্থ: {reason}",
    },
    "inventory_header": {
        "en": "🎒 <b>Your Inventory</b>",
        "bn": "🎒 <b>আপনার ইনভেন্টরি</b>",
    },
    "inventory_empty": {
        "en": "🎒 Your inventory is empty. Visit the <code>/shop</code>.",
        "bn": "🎒 আপনার ইনভেন্টরি খালি। <code>/shop</code> দেখুন।",
    },
    "leaderboard_header": {
        "en": "🏆 <b>Leaderboard</b> — Top {metric}",
        "bn": "🏆 <b>লিডারবোর্ড</b> — টপ {metric}",
    },
    "leaderboard_empty": {
        "en": "🏆 No entries yet. Play a game to appear here!",
        "bn": "🏆 এখনো কোনো এন্ট্রি নেই। একটি গেম খেলুন!",
    },
    "transactions_header": {
        "en": "🧾 <b>Transaction History</b>",
        "bn": "🧾 <b>লেনদেনের ইতিহাস</b>",
    },
    "transactions_empty": {
        "en": "🧾 No transactions yet.",
        "bn": "🧾 এখনো কোনো লেনদেন নেই।",
    },
    "profile_text": {
        "en": "🖤 <b>{name}</b>\n🆔 ID: <code>{uid}</code>\n🏅 Level: <b>{level}</b>\n⭐ XP: <b>{xp}</b>\n🪙 Coins: <b>{coins}</b>\n🎮 Games played: <b>{games}</b>\n🏆 Wins: <b>{wins}</b> | Losses: <b>{losses}</b>\n⚠️ Warnings: <b>{warnings}</b>\n📅 Joined: <b>{joined}</b>",
        "bn": "🖤 <b>{name}</b>\n🆔 আইডি: <code>{uid}</code>\n🏅 লেভেল: <b>{level}</b>\n⭐ XP: <b>{xp}</b>\n🪙 কয়েন: <b>{coins}</b>\n🎮 খেলা হয়েছে: <b>{games}</b>\n🏆 জয়: <b>{wins}</b> | পরাজয়: <b>{losses}</b>\n⚠️ সতর্কতা: <b>{warnings}</b>\n📅 যোগদান: <b>{joined}</b>",
    },
    # ---------------------------------------------------------- moderation
    "mod_ban_done": {
        "en": "🚫 <b>{name}</b> has been banned from this group.",
        "bn": "🚫 <b>{name}</b> এই গ্রুপ থেকে ব্যান করা হয়েছে।",
    },
    "mod_unban_done": {
        "en": "✅ <b>{name}</b> has been unbanned.",
        "bn": "✅ <b>{name}</b>-কে আনব্যান করা হয়েছে।",
    },
    "mod_mute_done": {
        "en": "🔇 <b>{name}</b> has been muted{muted_for}.",
        "bn": "🔇 <b>{name}</b>-কে মিউট করা হয়েছে{muted_for}।",
    },
    "mod_unmute_done": {
        "en": "🔊 <b>{name}</b> has been unmuted.",
        "bn": "🔊 <b>{name}</b>-কে আনমিউট করা হয়েছে।",
    },
    "mod_kick_done": {
        "en": "👢 <b>{name}</b> has been kicked from the group.",
        "bn": "👢 <b>{name</b> গ্রুপ থেকে বের করে দেওয়া হয়েছে।",
    },
    "mod_warn_done": {
        "en": "⚠️ <b>{name}</b> warned ({count}/{threshold}).\n📌 Reason: {reason}",
        "bn": "⚠️ <b>{name}</b>-কে সতর্কতা দেওয়া হয়েছে ({count}/{threshold})।\n📌 কারণ: {reason}",
    },
    "mod_warn_threshold": {
        "en": "🚨 Warning limit reached. <b>{name}</b> has been muted for {duration}.",
        "bn": "🚨 সতর্কতার সীমা পূর্ণ। <b>{name}</b>-কে {duration} মিউট করা হয়েছে।",
    },
    "mod_warnings_text": {
        "en": "⚠️ <b>Warnings for {name}</b> ({count})\n{list}",
        "bn": "⚠️ <b>{name}-এর সতর্কতা</b> ({count})\n{list}",
    },
    "mod_no_warnings": {
        "en": "✅ <b>{name}</b> has no active warnings.",
        "bn": "✅ <b>{name}</b>-এর কোনো সক্রিয় সতর্কতা নেই।",
    },
    "mod_reset_warn": {
        "en": "♻️ Warnings reset for <b>{name}</b>. Active warnings now: {count}",
        "bn": "♻️ <b>{name}</b>-এর সতর্কতা রিসেট হয়েছে। সক্রিয় সতর্কতা: {count}",
    },
    "mod_purge_done": {
        "en": "🧹 Deleted <b>{count}</b> messages.",
        "bn": "🧹 <b>{count}</b>টি মেসেজ মুছে ফেলা হয়েছে।",
    },
    "mod_pin_done": {
        "en": "📌 Message pinned.",
        "bn": "📌 মেসেজ পিন করা হয়েছে।",
    },
    "mod_unpin_done": {
        "en": "📌 Message unpinned.",
        "bn": "📌 মেসেজ আনপিন করা হয়েছে।",
    },
    "mod_promote_done": {
        "en": "👑 <b>{name}</b> has been promoted.",
        "bn": "👑 <b>{name}</b>-কে প্রমোট করা হয়েছে।",
    },
    "mod_demote_done": {
        "en": "⬇️ <b>{name}</b> has been demoted.",
        "bn": "⬇️ <b>{name}</b>-কে ডিমোট করা হয়েছে।",
    },
    "mod_restrict_done": {
        "en": "🚫 <b>{name}</b> is now restricted{muted_for}.",
        "bn": "🚫 <b>{name}</b>-কে রেস্ট্রিক্ট করা হয়েছে{muted_for}।",
    },
    "mod_protected": {
        "en": "🛡️ You cannot moderate <b>{name}</b> — owner/admin protection is active.",
        "bn": "🛡️ <b>{name}</b>-কে মডারেট করা যাবে না — Owner/Admin প্রোটেকশন চালু।",
    },
    "mod_target_admin": {
        "en": "🛡️ <b>{name}</b> is an admin — only the owner can moderate admins.",
        "bn": "🛡️ <b>{name}</b> একজন অ্যাডমিন — শুধু Owner-ই অ্যাডমিনকে মডারেট করতে পারেন।",
    },
    "mod_self": {
        "en": "⚠️ You cannot use that command on yourself.",
        "bn": "⚠️ আপনি নিজের উপর এই কমান্ডটি ব্যবহার করতে পারবেন না।",
    },
    "mod_bot": {
        "en": "⚠️ I cannot moderate myself or the bot owner.",
        "bn": "⚠️ আমি নিজেকে বা বট Owner-কে মডারেট করতে পারি না।",
    },
    # --------------------------------------------------------------- group
    "welcome_text": {
        "en": "👋 Welcome <b>{name}</b> to <b>{title}</b>!\n📜 Please read the rules with <code>/rules</code>.",
        "bn": "👋 <b>{name}</b>, <b>{title}</b>-এ স্বাগতম!\n📜 <code>/rules</code> দিয়ে নিয়ম দেখুন।",
    },
    "goodbye_text": {
        "en": "👋 <b>{name}</b> has left <b>{title}</b>.",
        "bn": "👋 <b>{name}</b> <b>{title}</b> ছেড়ে গেছেন।",
    },
    "rules_text": {
        "en": "📜 <b>Group Rules</b>\n{rules}",
        "bn": "📜 <b>গ্রুপের নিয়ম</b>\n{rules}",
    },
    "no_rules": {
        "en": "📜 No rules have been set for this group yet.",
        "bn": "📜 এই গ্রুপের জন্য এখনো কোনো নিয়ম সেট করা হয়নি।",
    },
    "notes_text": {
        "en": "🗒 <b>Group Notes</b>\n{notes}",
        "bn": "🗒 <b>গ্রুপ নোট</b>\n{notes}",
    },
    "no_notes": {
        "en": "🗒 No notes have been set for this group yet.",
        "bn": "🗒 এই গ্রুপের জন্য এখনো কোনো নোট সেট করা হয়নি।",
    },
    "setting_updated": {
        "en": "✅ <b>{name}</b> is now <b>{state}</b>.",
        "bn": "✅ <b>{name}</b> এখন <b>{state}</b>।",
    },
    "slowmode_set": {
        "en": "🐢 Slow mode set to <b>{seconds}s</b>.",
        "bn": "🐢 স্লো মোড <b>{seconds} সেকেন্ড</b> করা হয়েছে।",
    },
    "autodelete_set": {
        "en": "🗑 Auto-delete set to <b>{seconds}s</b> (0 = disabled).",
        "bn": "🗑 অটো-ডিলিট <b>{seconds} সেকেন্ড</b> করা হয়েছে (0 = বন্ধ)।",
    },
    "filter_added": {
        "en": "✅ Filter <b>{word}</b> added.",
        "bn": "✅ ফিল্টার <b>{word}</b> যোগ করা হয়েছে।",
    },
    "filter_removed": {
        "en": "🗑 Filter <b>{word}</b> removed.",
        "bn": "🗑 ফিল্টার <b>{word}</b> মুছে ফেলা হয়েছে।",
    },
    "filter_list": {
        "en": "🧹 <b>Word filters</b>\n{list}",
        "bn": "🧹 <b>ওয়ার্ড ফিল্টার</b>\n{list}",
    },
    "filter_none": {
        "en": "🧹 No word filters configured.",
        "bn": "🧹 কোনো ওয়ার্ড ফিল্টার সেট করা নেই।",
    },
    "captcha_verify": {
        "en": "🔐 <b>{name}</b>, please solve the captcha to continue: <code>{question} = ?</code>\n⏱ You have {seconds} seconds.",
        "bn": "🔐 <b>{name}</b>, চালিয়ে যেতে ক্যাপচা সমাধান করুন: <code>{question} = ?</code>\n⏱ আপনার সময় {seconds} সেকেন্ড।",
    },
    "captcha_success": {
        "en": "✅ Captcha solved. Welcome, <b>{name}</b>!",
        "bn": "✅ ক্যাপচা সমাধান হয়েছে। স্বাগতম, <b>{name}</b>!",
    },
    "captcha_failed": {
        "en": "❌ Wrong answer. {left} attempts left.",
        "bn": "❌ ভুল উত্তর। আরও {left} বার চেষ্টা করা যাবে।",
    },
    "captcha_muted": {
        "en": "🔇 Too many failed attempts. <b>{name}</b> has been muted for 1 hour.",
        "bn": "🔇 অনেকবার ভুল উত্তর। <b>{name}</b>-কে ১ ঘণ্টা মিউট করা হয়েছে।",
    },
    "afk_set": {
        "en": "💤 <b>{name}</b> is now AFK — {reason}",
        "bn": "💤 <b>{name}</b> এখন AFK — {reason}",
    },
    "afk_notice": {
        "en": "💤 <b>{name}</b> is AFK since {since} — {reason}",
        "bn": "💤 <b>{name}</b> {since} থেকে AFK — {reason}",
    },
    "afk_cleared": {
        "en": "✅ You are no longer AFK.",
        "bn": "✅ আপনি আর AFK নন।",
    },
    "adminlist_text": {
        "en": "👑 <b>Admins in {title}</b>\n{list}",
        "bn": "👑 <b>{title}-এর অ্যাডমিন</b>\n{list}",
    },
    "no_admins": {
        "en": "👑 No admins found for this chat.",
        "bn": "👑 এই চ্যাটে কোনো অ্যাডমিন পাওয়া যায়নি।",
    },
    "report_sent": {
        "en": "📨 Report sent to the admins. Thank you!",
        "bn": "📨 অ্যাডমিনদের কাছে রিপোর্ট পাঠানো হয়েছে। ধন্যবাদ!",
    },
    "report_none": {
        "en": "⚠️ Reply to a message to report it.",
        "bn": "⚠️ রিপোর্ট করতে কোনো মেসেজে রিপ্লাই করুন।",
    },
    "chatinfo_text": {
        "en": "💬 <b>{title}</b>\n🆔 Chat ID: <code>{chat_id}</code>\n👥 Members: <b>{members}</b>\n🛡 Protected: <b>{protected}</b>\n🔗 Linked: <code>@{username}</code>",
        "bn": "💬 <b>{title}</b>\n🆔 Chat ID: <code>{chat_id}</code>\n👥 সদস্য: <b>{members}</b>\n🛡 সুরক্ষিত: <b>{protected}</b>\n🔗 লিংক: <code>@{username}</code>",
    },
    # ------------------------------------------------------------------ ai
    "ai_error": {
        "en": "⚠️ AI request failed: {reason}",
        "bn": "⚠️ AI অনুরোধ ব্যর্থ: {reason}",
    },
    "ai_typing": {
        "en": "🧠 BMT AI is thinking...",
        "bn": "🧠 BMT AI ভাবছে...",
    },
    "ai_chat_started": {
        "en": "🧠 <b>AI Chat mode ON.</b>\nSend me anything and I will keep the conversation context.\nUse /chat to stop or /clear to reset the context.",
        "bn": "🧠 <b>AI চ্যাট মোড চালু।</b>\nযা খুশি লিখুন, আমি কনটেক্সট ধরে রাখব।\nবন্ধ করতে /chat অথবা কনটেক্সট রিসেট করতে /clear লিখুন।",
    },
    "ai_chat_stopped": {
        "en": "🧠 AI chat mode OFF.",
        "bn": "🧠 AI চ্যাট মোড বন্ধ।",
    },
    "ai_chat_cleared": {
        "en": "🧹 Conversation context cleared.",
        "bn": "🧹 কথোপকথনের কনটেক্সট মুছে ফেলা হয়েছে।",
    },
    "ai_image_caption": {
        "en": "🖼 <b>Prompt:</b> {prompt}\n🧠 Model: {model}",
        "bn": "🖼 <b>প্রম্পট:</b> {prompt}\n🧠 মডেল: {model}",
    },
    "ai_image_failed": {
        "en": "⚠️ Image generation failed: {reason}",
        "bn": "⚠️ ইমেজ জেনারেশন ব্যর্থ: {reason}",
    },
    "ai_usage": {
        "en": "⚠️ Usage: <code>{usage}</code>",
        "bn": "⚠️ ব্যবহার: <code>{usage}</code>",
    },
    # --------------------------------------------------------------- games
    "game_choose_range": {
        "en": "🎯 <b>Number Guess</b>\nChoose a difficulty:",
        "bn": "🎯 <b>নাম্বার গেস</b>\nকঠিনতা বেছে নিন:",
    },
    "game_guess_prompt": {
        "en": "🔢 I picked a number between <b>{lo}</b> and <b>{hi}</b>.\nPick a range or a number:",
        "bn": "🔢 আমি <b>{lo}</b> থেকে <b>{hi}</b>-এর মধ্যে একটি নাম্বার রেখেছি।\nএকটি রেঞ্জ বা নাম্বার বেছে নিন:",
    },
    "game_guess_win": {
        "en": "🎉 Correct! The number was <b>{number}</b>.\n🪙 +{coins} coins | ⭐ +{xp} XP",
        "bn": "🎉 সঠিক! নাম্বার ছিল <b>{number}</b>।\n🪙 +{coins} কয়েন | ⭐ +{xp} XP",
    },
    "game_guess_loss": {
        "en": "💥 Wrong! The number was <b>{number}</b>.\n🪙 +{coins} coins | ⭐ +{xp} XP",
        "bn": "💥 ভুল! নাম্বার ছিল <b>{number}</b>।\n🪙 +{coins} কয়েন | ⭐ +{xp} XP",
    },
    "game_rps_choose": {
        "en": "✊ <b>Rock Paper Scissors</b>\nChoose your move:",
        "bn": "✊ <b>Rock Paper Scissors</b>\nআপনার চয়েস বেছে নিন:",
    },
    "game_dice_choose": {
        "en": "🎲 <b>Dice Roller</b>\nChoose the dice:",
        "bn": "🎲 <b>ডাইস রোলার</b>\nডাইস বেছে নিন:",
    },
    "game_dice_result": {
        "en": "🎲 Roll: <b>{rolls}</b>\n➕ Total: <b>{total}</b>\n🪙 +{coins} coins | ⭐ +{xp} XP",
        "bn": "🎲 রোল: <b>{rolls}</b>\n➕ মোট: <b>{total}</b>\n🪙 +{coins} কয়েন | ⭐ +{xp} XP",
    },
    "game_quiz_choose": {
        "en": "🧠 <b>Quiz Challenge</b>\nPick the correct answer:",
        "bn": "🧠 <b>কুইজ চ্যালেঞ্জ</b>\nসঠিক উত্তর বেছে নিন:",
    },
    "game_quiz_correct": {
        "en": "✅ Correct! <b>+{coins} coins</b> | <b>+{xp} XP</b>",
        "bn": "✅ সঠিক! <b>+{coins} কয়েন</b> | <b>+{xp} XP</b>",
    },
    "game_quiz_wrong": {
        "en": "❌ Wrong! The answer was <b>{answer}</b>.\n🪙 +{coins} coins | ⭐ +{xp} XP",
        "bn": "❌ ভুল! উত্তর ছিল <b>{answer}</b>।\n🪙 +{coins} কয়েন | ⭐ +{xp} XP",
    },
    "game_math_choose": {
        "en": "🧮 <b>Math Challenge</b>\nSolve it: <code>{question}</code>\nPick an answer:",
        "bn": "🧮 <b>ম্যাথ চ্যালেঞ্জ</b>\nহিসাব করুন: <code>{question}</code>\nউত্তর বেছে নিন:",
    },
    "game_scramble": {
        "en": "🔤 <b>Word Scramble</b>\nScrambled: <code>{scrambled}</code>\nType the original word (or use the hint button).",
        "bn": "🔤 <b>শব্দ অ্যানাগ্রাম</b>\nগুলিয়ে দেওয়া: <code>{scrambled}</code>\nআসল শব্দটি লিখুন (অথবা হিন্ট বাটন ব্যবহার করুন)।",
    },
    "game_scramble_hint": {
        "en": "💡 Hint: it starts with <b>{letter}</b> and has <b>{length}</b> letters.",
        "bn": "💡 হিন্ট: <b>{letter}</b> দিয়ে শুরু এবং <b>{length}</b> অক্ষরের শব্দ।",
    },
    "game_riddle": {
        "en": "🧩 <b>Riddle</b>\n{question}\nType your answer (or use the hint button).",
        "bn": "🧩 <b>ধাঁধা</b>\n{question}\nউত্তর লিখুন (অথবা হিন্ট বাটন ব্যবহার করুন)।",
    },
    "game_riddle_hint": {
        "en": "💡 Hint: {hint}",
        "bn": "💡 হিন্ট: {hint}",
    },
    "game_coin_flip": {
        "en": "🪙 <b>Coin Flip</b>\nFlip the coin!",
        "bn": "🪙 <b>কয়েন ফ্লিপ</b>\nকয়েন ফ্লিপ করুন!",
    },
    "game_coin_result": {
        "en": "🪙 Result: <b>{result}</b>\n🪙 +{coins} coins | ⭐ +{xp} XP",
        "bn": "🪙 ফলাফল: <b>{result}</b>\n🪙 +{coins} কয়েন | ⭐ +{xp} XP",
    },
    "game_ttt_choose": {
        "en": "❎ <b>Tic Tac Toe</b>\nChoose a mode:",
        "bn": "❎ <b>Tic Tac Toe</b>\nমোড বেছে নিন:",
    },
    "game_ttt_board": {
        "en": "❎ <b>Tic Tac Toe</b>\nYou are <b>{mark}</b>.\n{board}\n{status}",
        "bn": "❎ <b>Tic Tac Toe</b>\nআপনি <b>{mark}</b>।\n{board}\n{status}",
    },
    "game_mq_start": {
        "en": "🏆 <b>Multiplayer Quiz</b>\nPlayers: <b>{players}</b>\nPress Join to enter, then Start when ready.",
        "bn": "🏆 <b>মাল্টিপ্লেয়ার কুইজ</b>\nখেলোয়াড়: <b>{players}</b>\nঢুকতে Join চাপুন, তারপর Start।",
    },
    "game_mq_question": {
        "en": "🏆 <b>Question {index}/{total}</b>",
        "bn": "🏆 <b>প্রশ্ন {index}/{total}</b>",
    },
    "game_mq_results": {
        "en": "🏆 <b>Quiz Results</b>\n{list}",
        "bn": "🏆 <b>কুইজ ফলাফল</b>\n{list}",
    },
    "game_winner": {
        "en": "🏆 <b>{name}</b> wins with <b>{score}</b> points! 🪙 +{coins} coins | ⭐ +{xp} XP",
        "bn": "🏆 <b>{name}</b> <b>{score}</b> পয়েন্ট নিয়ে জিতেছেন! 🪙 +{coins} কয়েন | ⭐ +{xp} XP",
    },
    "game_draw": {
        "en": "🤝 It's a draw! 🪙 +{coins} coins | ⭐ +{xp} XP",
        "bn": "🤝 ড্র! 🪙 +{coins} কয়েন | ⭐ +{xp} XP",
    },
    "game_no_session": {
        "en": "⚠️ No active game session. Start one with the game command.",
        "bn": "⚠️ কোনো সক্রিয় গেম সেশন নেই। গেম কমান্ড দিয়ে শুরু করুন।",
    },
    "game_leaderboard": {
        "en": "🏆 <b>{game}</b> leaderboard:\n{list}",
        "bn": "🏆 <b>{game}</b> লিডারবোর্ড:\n{list}",
    },
    # --------------------------------------------------------------- owner
    "owner_panel": {
        "en": "🖤 <b>BMT Owner Control Panel</b>\nWelcome, {name}. Choose a section:",
        "bn": "🖤 <b>BMT Owner কন্ট্রোল প্যানেল</b>\nস্বাগতম, {name}। একটি সেকশন বেছে নিন:",
    },
    "owner_dashboard": {
        "en": "📊 <b>Dashboard</b>\n👥 Total users: <b>{total_users}</b>\n🟢 Active (24h): <b>{active_users}</b>\n🚫 Banned: <b>{banned_users}</b>\n👥 Groups: <b>{total_groups}</b>\n🪙 Total coins: <b>{total_coins}</b>\n⭐ Total XP: <b>{total_xp}</b>\n🎮 Game records: <b>{game_records}</b>\n📣 Broadcasts: <b>{broadcasts}</b>",
        "bn": "📊 <b>ড্যাশবোর্ড</b>\n👥 মোট ইউজার: <b>{total_users}</b>\n🟢 সক্রিয় (২৪ ঘণ্টা): <b>{active_users}</b>\n🚫 ব্যান: <b>{banned_users}</b>\n👥 গ্রুপ: <b>{total_groups}</b>\n🪙 মোট কয়েন: <b>{total_coins}</b>\n⭐ মোট XP: <b>{total_xp}</b>\n🎮 গেম রেকর্ড: <b>{game_records}</b>\n📣 ব্রডকাস্ট: <b>{broadcasts}</b>",
    },
    "owner_broadcast_prompt": {
        "en": "📣 Send the broadcast message as a normal text message.\n\n🛑 Cancel with <code>/cancel</code>.",
        "bn": "📣 ব্রডকাস্ট মেসেজটি সাধারণ টেক্সট মেসেজ হিসেবে পাঠান।\n\n🛑 বাতিল করতে <code>/cancel</code>।",
    },
    "owner_broadcast_confirm": {
        "en": "📣 <b>Broadcast preview</b>\n{preview}\n\nUsers: <b>{count}</b>\nConfirm to send to everyone?",
        "bn": "📣 <b>ব্রডকাস্ট প্রিভিউ</b>\n{preview}\n\nইউজার: <b>{count}</b>\nসবাইকে পাঠাবেন?",
    },
    "owner_broadcast_done": {
        "en": "📣 Broadcast finished.\n✅ Sent: <b>{success}</b>\n❌ Failed: <b>{failed}</b>\n👥 Total: <b>{total}</b>",
        "bn": "📣 ব্রডকাস্ট সম্পন্ন।\n✅ পাঠানো: <b>{success}</b>\n❌ ব্যর্থ: <b>{failed}</b>\n👥 মোট: <b>{total}</b>",
    },
    "owner_ban_done": {
        "en": "🚫 User <code>{uid}</code> banned.",
        "bn": "🚫 ইউজার <code>{uid}</code> ব্যান করা হয়েছে।",
    },
    "owner_unban_done": {
        "en": "✅ User <code>{uid}</code> unbanned.",
        "bn": "✅ ইউজার <code>{uid}</code> আনব্যান করা হয়েছে।",
    },
    "owner_admin_added": {
        "en": "👑 Admin <code>{uid}</code> added.",
        "bn": "👑 অ্যাডমিন <code>{uid}</code> যোগ করা হয়েছে।",
    },
    "owner_admin_removed": {
        "en": "🗑 Admin <code>{uid}</code> removed.",
        "bn": "🗑 অ্যাডমিন <code>{uid}</code> মুছে ফেলা হয়েছে।",
    },
    "owner_maintenance_on": {
        "en": "🔧 Maintenance mode <b>ON</b>. Only the owner can use the bot now.",
        "bn": "🔧 মেইনটেন্যান্স মোড <b>ON</b>। এখন শুধু Owner বট ব্যবহার করতে পারবেন।",
    },
    "owner_maintenance_off": {
        "en": "✅ Maintenance mode <b>OFF</b>. The bot is fully available.",
        "bn": "✅ মেইনটেন্যান্স মোড <b>OFF</b>। বট সম্পূর্ণভাবে কাজ করছে।",
    },
    "owner_settings": {
        "en": "⚙️ <b>Bot Settings</b>\n{details}",
        "bn": "⚙️ <b>বট সেটিংস</b>\n{details}",
    },
    "owner_groups": {
        "en": "👥 <b>Groups ({count})</b>\n{list}",
        "bn": "👥 <b>গ্রুপ ({count})</b>\n{list}",
    },
    "owner_backup_done": {
        "en": "💾 Backup created: <code>{path}</code> ({size} KB)",
        "bn": "💾 ব্যাকআপ তৈরি: <code>{path}</code> ({size} KB)",
    },
    "owner_logs": {
        "en": "📜 <b>Recent activity logs</b>\n{list}",
        "bn": "📜 <b>সাম্প্রতিক লগ</b>\n{list}",
    },
    "owner_errors": {
        "en": "❌ <b>Error logs</b>\n{list}",
        "bn": "❌ <b>এরর লগ</b>\n{list}",
    },
    "owner_restart": {
        "en": "♻️ <b>Restart instructions</b>\n\n1. Render Dashboard → your worker → <b>Restart</b>\n2. Or send a new deploy by pushing to the repo\n3. Local: stop the process and run <code>python bot.py</code>\n\nThe SQLite database lives at <code>{path}</code> and is not lost on restart.",
        "bn": "♻️ <b>রিস্টার্ট নির্দেশনা</b>\n\n1. Render Dashboard → আপনার worker → <b>Restart</b>\n2. অথবা repo-তে push করে নতুন deploy দিন\n3. লোকাল: প্রসেস বন্ধ করে <code>python bot.py</code> চালান\n\nSQLite ডাটাবেস <code>{path}</code>-এ আছে, রিস্টার্টে হারাবে না।",
    },
    "owner_banned_list": {
        "en": "🚫 <b>Banned users</b>\n{list}",
        "bn": "🚫 <b>ব্যান করা ইউজার</b>\n{list}",
    },
    "owner_no_banned": {
        "en": "✅ No banned users.",
        "bn": "✅ কোনো ব্যান করা ইউজার নেই।",
    },
    "owner_admins_list": {
        "en": "👑 <b>Bot admins</b>\n{list}",
        "bn": "👑 <b>বট অ্যাডমিন</b>\n{list}",
    },
    "maintenance_notice": {
        "en": "🔧 The bot is under maintenance. Please try again later.",
        "bn": "🔧 বটটি মেইনটেন্যান্সে আছে। কিছুক্ষণ পরে আবার চেষ্টা করুন।",
    },
    "user_banned_notice": {
        "en": "🚫 You are banned from using this bot.\nReason: {reason}",
        "bn": "🚫 আপনি এই বট ব্যবহার করতে নিষিদ্ধ।\nকারণ: {reason}",
    },
}


class _SafeFormatter(string.Formatter):
    """Formatter that keeps unknown placeholders instead of raising."""

    def get_value(self, key: Any, args: Any, kwargs: Any) -> Any:
        try:
            return super().get_value(key, args, kwargs)
        except (KeyError, IndexError):
            return "{" + str(key) + "}"

    def format_field(self, value: Any, format_spec: str) -> str:
        try:
            return super().format_field(value, format_spec)
        except (ValueError, TypeError):
            return str(value)


_FORMATTER = _SafeFormatter()


def t(key: str, lang: str = "en", **kwargs: object) -> str:
    """Translate ``key`` into ``lang`` with optional ``str.format`` placeholders."""
    entry = STRINGS.get(key)
    if entry is None:
        text = key
    else:
        text = entry.get(lang) or entry.get(DEFAULT_LANG) or key
    if kwargs or "{" in text:
        try:
            return _FORMATTER.vformat(text, (), kwargs)
        except (IndexError, ValueError):
            return text
    return text


def normalize_lang(value: str | None) -> str:
    """Map any language-ish string onto a supported language code."""
    if not value:
        return DEFAULT_LANG
    value = str(value).strip().lower()
    if value.startswith("bn") or value in {"bangla", "bengali", "bangla_"}:
        return "bn"
    return "en"
