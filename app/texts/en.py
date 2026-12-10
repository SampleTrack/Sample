START_NEW = (
    "👋 Hi, I'm <b>GroupGuard</b>.\n\n"
    "I keep Telegram groups clean: warns, bans, captcha, anti-spam, welcome messages and more.\n\n"
    "➕ Add me to a group and make me admin to begin."
)
START_BACK = "👋 Welcome back, {first}.\n\nYour groups ({n}):\n{lines}\n\nTap a group to manage it."
NO_GROUPS = "You don't manage any groups with me yet. Add me to a group and promote me to admin."
HELP = (
    "<b>📖 Commands (use in group, as admin)</b>\n\n"
    "⚠️ /warn /dwarn /rmwarn /resetwarns /warns\n"
    "🚫 /ban /tban 2h /unban\n"
    "🔇 /mute /tmute 30m /unmute\n"
    "👢 /kick\n"
    "🧹 /del /purge (reply to the first message)\n"
    "🔒 /lock &lt;type&gt; /unlock &lt;type&gt; /locks\n"
    "📋 /setrules /rules\n"
    "📝 /save name text · #name · /clear name · /notes\n"
    "📣 /report (anyone, reply to a message)\n"
    "⚙️ /settings\n\n"
    "Lock types: links forward sticker gif media url mention bot inline poll game contact location"
)
SETTINGS_HOME = "⚙️ <b>{title}</b> › Settings\nPlan: {plan}  ·  Members: {members}"
PREMIUM_INTRO = (
    "💎 <b>GroupGuard Pro</b>\n\n"
    "• Unlimited notes, filters and blocklist\n"
    "• Image and math captcha\n"
    "• Federations (shared ban lists)\n"
    "• Scheduled messages and analytics\n"
    "• 90-day logs, no 'Powered by' footer\n\n"
    "Pay with Telegram Stars inside Telegram. No card needed here. Cancel anytime.\n"
    "Refunds within 48 hours if the bot failed to work."
)
CAP_HIT = (
    "🔒 <b>{key} limit reached ({current}/{limit})</b>\n\n"
    "Pro removes this limit and adds image captcha, federations, scheduled messages and analytics.\n\n"
    "⭐ 250 Stars / month · cancel anytime"
)
BOT_READY = "✅ I'm ready. Admins: tap below to configure."
BOT_NEEDS_ADMIN = "⚠️ Make me admin with <b>Delete messages</b> and <b>Ban users</b> so I can work."
PAID = "🎉 <b>{title}</b> is now Pro until {until}. {renew}"
