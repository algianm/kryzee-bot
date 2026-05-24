# KRYZEE Discord Bot

Full-featured Discord bot with crypto signals, Twitter alpha tracking, gaming, moderation, and more.

## Features

- 💰 **Crypto** - Price, chart, gas, market overview
- 📈 **Signals** - Futures, meme scanner, whale alerts, trending
- 🐦 **Twitter Alpha** - Smart follower analysis, alpha detection
- 🎮 **Gaming** - Mabar, duel, coinflip, trivia
- 🛡️ **Moderation** - Warn, mute, kick, ban, purge
- 🎉 **Fun** - Meme, joke, roast, poll
- 🪙 **Airdrop** - List, claim, tracker
- 👋 **Welcome** - Welcome, rules, intro
- 🔧 **Utility** - Weather, translate, calculator, remind
- 📊 **Leveling** - Rank, leaderboard, role rewards
- 🎫 **Reaction Roles** - Pick roles
- 🔧 **Auto Setup** - Server config

## Quick Start

### 1. Clone & Install

```bash
git clone https://github.com/algianm/kryzee-bot.git
cd kryzee-bot
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Config

```bash
cp .env.example .env
# Edit .env with your bot token
```

### 3. Run

```bash
python bot.py
```

## Environment Variables

| Variable | Description |
|----------|-------------|
| `BOT_TOKEN` | Discord bot token |
| `SERVER_ID` | Discord server ID |

## Commands

### Crypto
- `k!price btc` - Check price
- `k!chart eth` - Price chart
- `k!gas` - Gas fee
- `k!market` - Market overview
- `k!topgainers` - Top gainers
- `k!toplosers` - Top losers

### Signals
- `k!signal` - Crypto signals
- `k!futures` - Futures signals
- `k!whale` - Whale alerts
- `k!memescan` - Meme coin scanner
- `k!trendingsignals` - Trending

### Twitter Alpha
- `k!smarts @username` - Smart follower analysis
- `k!alphadetect` - Detect alpha projects
- `k!trendingaccounts` - Trending accounts
- `k!trackerlist` - List tracked accounts

### Gaming
- `k!mabar` - Find gaming partners
- `k!duel @user` - Duel
- `k!coinflip` - Coin flip
- `k!trivia` - Trivia

### Moderation
- `k!warn @user` - Warn
- `k!mute @user` - Mute
- `k!kick @user` - Kick
- `k!ban @user` - Ban
- `k!purge 10` - Delete messages

### Fun
- `k!meme` - Random meme
- `k!joke` - Random joke
- `k!roast @user` - Roast
- `k!poll "Question"` - Create poll

### Utility
- `k!weather city` - Weather
- `k!translate text` - Translate
- `k!calc expression` - Calculator
- `k!remind 1h message` - Reminder

### Leveling
- `k!level` - Your rank
- `k!leaderboard` - Server leaderboard

## Auto Signals

| Channel | Interval |
|---------|----------|
| 🐦 alpha-alerts | 30 min |
| 🐋 whale-alerts | 4 hours |
| 🚀 futures-signals | 6 hours |
| 🔥 trending | 6 hours |
| 📊 crypto-signals | 12 hours |
| 🐸 meme-scanner | 24 hours |

## License

MIT
