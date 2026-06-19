# Purrion Auto-Daily Bot 🐱

Full HTTP automation for Purrion daily tasks. Human-like timing with random delays.

## Features

- 🔄 **Multi-account** support (one `auth.txt` for all accounts)
- 🕐 **Human-like delays** — random timing, jitter, UA rotation
- 📋 **Daily check-in** (+10 coins/day)
- 📦 **Auto open box** (every 4h window)
- 🍖 **Auto feed & play** (buy food/toy when bars are low)
- 💊 **Auto heal** (buy elixir when sick)
- 🔐 **Auto session refresh** via Twitter OAuth

## Setup

1. Clone this repo:
```bash
git clone https://github.com/Whoisgie/purrion-bot.git
cd purrion-bot
```

2. Install dependencies:
```bash
pip install requests
```

3. Create `auth.txt` with your Twitter cookies:
```bash
cp auth.txt.example auth.txt
# Edit auth.txt with your credentials
```

Format: `auth_token:ct0` (one account per line)

4. Run:
```bash
python3 daily.py
```

## How to Get Twitter Cookies

1. Login to [x.com](https://x.com) in your browser
2. Open DevTools (F12) → Application → Cookies → `x.com`
3. Copy `auth_token` and `ct0` values
4. Paste in `auth.txt` as: `auth_token:ct0`

## Cron Setup (auto every 4h)

```bash
crontab -e
# Add this line:
0 */4 * * * cd /path/to/purrion-bot && python3 daily.py >> daily.log 2>&1
```

## Disclaimer

This is for educational purposes only. Use at your own risk.
