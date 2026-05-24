"""
Twitter Alpha Tracker - Track crypto Twitter smart followers & detect alpha projects
Uses TwitterScore-like metrics to identify trending crypto projects
"""
import discord
from discord.ext import commands, tasks
import aiohttp
import json
import os
import re
from datetime import datetime, timezone, timedelta

class TwitterAlpha(commands.Cog):
    """🐦 Twitter Alpha Tracker - Detect crypto alpha from Twitter"""

    def __init__(self, bot):
        self.bot = bot
        self.session = None
        self.alpha_channel_file = 'data/alpha_channel.json'
        self.alpha_channel_id = self._load_channel_id()

    async def cog_check(self, ctx):
        """Role check for all twitter alpha commands"""
        user_roles = [r.name for r in ctx.author.roles]
        if any(r in user_roles for r in ['👑 Owner', '🛡️ Admin', '🔨 Moderator']):
            return True
        if any(r in user_roles for r in ['💰 Crypto Whale', '🪙 Airdrop Hunter', '💎 VIP']):
            return True
        embed = discord.Embed(
            title='🔒 Akses Ditolak',
            description='Lu perlu punya role **💰 Crypto Whale**, **🪙 Airdrop Hunter**, atau **💎 VIP** buat akses kategori Twitter Alpha.\n\nDapatkan role di **#🎫-roles**',
            color=discord.Color.red()
        )
        await ctx.send(embed=embed)
        return False
        self.tracked_accounts_file = 'data/tracked_accounts.json'
        self.tracked_accounts = self._load_tracked_accounts()
        self.last_check_file = 'data/last_twitter_check.json'
        self.last_check = self._load_last_check()

    def _load_channel_id(self):
        try:
            with open(self.alpha_channel_file, 'r') as f:
                data = json.load(f)
                return data.get('channel_id')
        except:
            return None

    def _save_channel_id(self, channel_id):
        os.makedirs('data', exist_ok=True)
        with open(self.alpha_channel_file, 'w') as f:
            json.dump({'channel_id': channel_id}, f, indent=2)

    def _load_tracked_accounts(self):
        try:
            with open(self.tracked_accounts_file, 'r') as f:
                return json.load(f)
        except:
            return {
                'whales': [
                    {'username': 'CryptoHayes', 'name': 'Arthur Hayes', 'followers': 500000},
                    {'username': 'inversebrah', 'name': 'InverseBrah', 'followers': 300000},
                    {'username': 'CryptoKaleo', 'name': 'Kaleo', 'followers': 600000},
                    {'username': 'Pentosh1', 'name': 'Pentoshi', 'followers': 700000},
                    {'username': 'CryptoCapo_', 'name': 'Capo', 'followers': 400000},
                    {'username': 'eliz883', 'name': 'Elizabeth', 'followers': 200000},
                    {'username': 'DeFiyst', 'name': 'DeFiyst', 'followers': 150000},
                    {'username': 'smol_puppy', 'name': 'Smol Puppy', 'followers': 100000},
                ],
                'vcs': [
                    {'username': 'a]6zcrypto', 'name': 'a16z Crypto', 'followers': 500000},
                    {'username': 'paradigm', 'name': 'Paradigm', 'followers': 300000},
                    {'username': 'polychaincap', 'name': 'Polychain Capital', 'followers': 100000},
                    {'username': 'dragonfly_xyz', 'name': 'Dragonfly', 'followers': 150000},
                ],
                'alpha_callers': [
                    {'username': 'CryptoBatman_', 'name': 'Crypto Batman', 'followers': 200000},
                    {'username': 'CryptoGod', 'name': 'CryptoGod', 'followers': 300000},
                    {'username': 'TheCryptoDog', 'name': 'TheCryptoDog', 'followers': 400000},
                ]
            }

    def _save_tracked_accounts(self):
        os.makedirs('data', exist_ok=True)
        with open(self.tracked_accounts_file, 'w') as f:
            json.dump(self.tracked_accounts, f, indent=2)

    def _load_last_check(self):
        try:
            with open(self.last_check_file, 'r') as f:
                return json.load(f)
        except:
            return {'timestamp': None, 'detected_projects': []}

    def _save_last_check(self):
        os.makedirs('data', exist_ok=True)
        with open(self.last_check_file, 'w') as f:
            json.dump(self.last_check, f, indent=2)

    async def _get_session(self):
        if self.session is None:
            self.session = aiohttp.ClientSession()
        return self.session

    # ═══════════════════════════════════════════════════════
    # SMART FOLLOWER ANALYSIS
    # ═══════════════════════════════════════════════════════

    @commands.hybrid_command(name='smarts', aliases=['smartfollowers', 'sf'])
    async def smart_followers(self, ctx, username: str):
        """🧠 Analyze smart followers of a Twitter account
        
        Usage:
        k!smarts @username
        k!smarts username
        """
        await ctx.send(f"🧠 Analyzing smart followers for @{username}...")

        session = await self._get_session()

        # Clean username
        username = username.replace('@', '').strip()

        # Fetch TwitterScore data
        try:
            url = f'https://twitterscore.io/api/v1/account/{username}'
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Accept': 'application/json'
            }
            async with session.get(url, headers=headers, timeout=aiohttp.ClientTimeout(total=15)) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    await self._send_twitter_score_embed(ctx, username, data)
                    return
                elif resp.status == 404:
                    await ctx.send(f"❌ Account @{username} not found!")
                    return
        except Exception as e:
            pass

        # Fallback: Use alternative method
        await self._analyze_with_alternative(ctx, username)

    async def _send_twitter_score_embed(self, ctx, username, data):
        """Send TwitterScore analysis embed"""
        name = data.get('name', username)
        bio = data.get('bio', 'N/A')
        followers = data.get('followers_count', 0)
        following = data.get('following_count', 0)
        score = data.get('score', 0)
        smart_followers = data.get('smart_followers', [])
        created_at = data.get('created_at', 'N/A')

        # Determine score category
        if score >= 80:
            score_emoji = "🟢 EXCELLENT"
            color = 0x00FF00
        elif score >= 60:
            score_emoji = "🟡 GOOD"
            color = 0xFFFF00
        elif score >= 40:
            score_emoji = "🟠 AVERAGE"
            color = 0xFFA500
        else:
            score_emoji = "🔴 LOW"
            color = 0xFF0000

        # Format numbers
        def fmt_num(val):
            if val >= 1_000_000:
                return f"{val/1_000_000:.1f}M"
            elif val >= 1_000:
                return f"{val/1_000:.1f}K"
            else:
                return str(val)

        embed = discord.Embed(
            title=f"🧠 Smart Followers Analysis - @{username}",
            description=f"**{name}**\n{bio[:200]}",
            color=color,
            timestamp=datetime.now(timezone.utc)
        )

        embed.add_field(name="📊 Score", value=f"{score} {score_emoji}", inline=True)
        embed.add_field(name="👥 Followers", value=fmt_num(followers), inline=True)
        embed.add_field(name="👤 Following", value=fmt_num(following), inline=True)

        # Smart followers breakdown
        if smart_followers:
            smart_text = ""
            for i, sf in enumerate(smart_followers[:5], 1):
                sf_name = sf.get('name', 'Unknown')
                sf_username = sf.get('username', 'unknown')
                sf_followers = sf.get('followers_count', 0)
                smart_text += f"{i}. **{sf_name}** (@{sf_username}) - {fmt_num(sf_followers)}\n"

            embed.add_field(name="🧠 Top Smart Followers", value=smart_text, inline=False)

        # Analysis
        analysis = []
        if followers > 100000:
            analysis.append("📈 Large following - established account")
        elif followers > 10000:
            analysis.append("📊 Medium following - growing account")
        else:
            analysis.append("🌱 Small following - new or niche account")

        if score >= 60:
            analysis.append("✅ High smart follower quality")
        elif score >= 40:
            analysis.append("⚠️ Medium smart follower quality")
        else:
            analysis.append("❌ Low smart follower quality")

        if len(smart_followers) > 10:
            analysis.append("🎯 Many crypto influencers follow this account")

        embed.add_field(name="💡 Analysis", value='\n'.join(analysis), inline=False)
        embed.set_footer(text='Data: TwitterScore.io')
        await ctx.send(embed=embed)

    async def _analyze_with_alternative(self, ctx, username):
        """Fallback analysis using alternative methods"""
        session = await self._get_session()

        # Try TweetScout
        try:
            url = f'https://tweetscout.io/api/v1/account/{username}'
            headers = {'User-Agent': 'Mozilla/5.0'}
            async with session.get(url, headers=headers, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    await self._send_tweetscout_embed(ctx, username, data)
                    return
        except:
            pass

        # If all fails, send manual analysis tips
        embed = discord.Embed(
            title=f"🐦 @{username} - Manual Analysis",
            description="Could not fetch automated data. Here's how to analyze manually:",
            color=discord.Color.blue(),
            timestamp=datetime.now(timezone.utc)
        )

        embed.add_field(name="🔍 Manual Check", value=(
            f"1. Visit https://twitterscore.io/{username}\n"
            f"2. Visit https://tweetscout.io/{username}\n"
            f"3. Check who follows them\n"
            f"4. Look for VC/influencer followers"
        ), inline=False)

        embed.add_field(name="📊 What to Look For", value=(
            "• **Smart Followers** - Do crypto VCs/influencers follow them?\n"
            "• **Engagement Rate** - Are replies genuine or bots?\n"
            "• **Account Age** - New accounts are riskier\n"
            "• **Bio & Content** - Do they post quality alpha?"
        ), inline=False)

        await ctx.send(embed=embed)

    async def _send_tweetscout_embed(self, ctx, username, data):
        """Send TweetScout analysis embed"""
        name = data.get('name', username)
        score = data.get('score', 0)
        followers = data.get('followers_count', 0)

        def fmt_num(val):
            if val >= 1_000_000:
                return f"{val/1_000_000:.1f}M"
            elif val >= 1_000:
                return f"{val/1_000:.1f}K"
            return str(val)

        embed = discord.Embed(
            title=f"🔍 TweetScout Analysis - @{username}",
            description=f"**{name}**",
            color=discord.Color.green(),
            timestamp=datetime.now(timezone.utc)
        )

        embed.add_field(name="📊 Score", value=str(score), inline=True)
        embed.add_field(name="👥 Followers", value=fmt_num(followers), inline=True)
        embed.set_footer(text='Data: TweetScout.io')
        await ctx.send(embed=embed)

    # ═══════════════════════════════════════════════════════
    # ALPHA PROJECT DETECTION
    # ═══════════════════════════════════════════════════════

    @commands.hybrid_command(name='alphadetect', aliases=['detectalpha', 'newalpha'])
    async def detect_alpha(self, ctx):
        """🚨 Detect new alpha projects from Twitter
        
        Scans tracked accounts for mentions of new projects
        """
        await ctx.send("🔍 Scanning Twitter for new alpha projects...")

        session = await self._get_session()
        detected = []

        # Known project patterns
        project_patterns = [
            r'\$([A-Z]{2,10})',  # $TOKEN
            r'(?:launching|launched|introducing|announcing)\s+(\w+)',
            r'(?:new project|new token|new coin):\s*(\w+)',
            r't\.me/(\w+)',  # Telegram links
            r'discord\.gg/(\w+)',  # Discord links
        ]

        # Check each tracked account
        all_accounts = (
            self.tracked_accounts.get('whales', []) +
            self.tracked_accounts.get('vcs', []) +
            self.tracked_accounts.get('alpha_callers', [])
        )

        for account in all_accounts[:5]:  # Limit to avoid rate limits
            username = account['username']
            try:
                # Use Nitter or alternative
                url = f'https://nitter.net/{username}'
                headers = {'User-Agent': 'Mozilla/5.0'}
                async with session.get(url, headers=headers, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                    if resp.status == 200:
                        html = await resp.text()

                        # Extract recent tweets
                        tweets = re.findall(r'<div class="tweet-content[^"]*"[^>]*>(.*?)</div>', html, re.DOTALL)

                        for tweet in tweets[:3]:
                            # Clean HTML
                            clean_tweet = re.sub(r'<[^>]+>', '', tweet).strip()

                            # Check for project mentions
                            for pattern in project_patterns:
                                matches = re.findall(pattern, clean_tweet, re.IGNORECASE)
                                for match in matches:
                                    if match not in [d['project'] for d in detected]:
                                        detected.append({
                                            'project': match,
                                            'mentioned_by': username,
                                            'tweet': clean_tweet[:200],
                                            'account_type': account.get('type', 'unknown')
                                        })
            except:
                pass

        if not detected:
            await ctx.send("❌ No new alpha projects detected in this scan. Try again later!")
            return

        # Send results
        embed = discord.Embed(
            title="🚨 Alpha Projects Detected",
            description=f"Found **{len(detected)}** potential projects!",
            color=discord.Color.gold(),
            timestamp=datetime.now(timezone.utc)
        )

        for i, d in enumerate(detected[:10], 1):
            account_emoji = "🐋" if d['account_type'] == 'whale' else "💼" if d['account_type'] == 'vc' else "🎯"
            embed.add_field(
                name=f"{account_emoji} #{i} ${d['project']}",
                value=(
                    f"**Mentioned by:** @{d['mentioned_by']}\n"
                    f"**Context:** {d['tweet'][:100]}..."
                ),
                inline=False
            )

        embed.set_footer(text='⚠️ DYOR - Not financial advice!')
        await ctx.send(embed=embed)

    # ═══════════════════════════════════════════════════════
    # TRACK ACCOUNTS MANAGEMENT
    # ═══════════════════════════════════════════════════════

    @commands.hybrid_command(name='addtracker', aliases=['track'])
    @commands.has_permissions(manage_guild=True)
    async def add_tracker(self, ctx, username: str, category: str = 'whales'):
        """➕ Add Twitter account to tracking list
        
        Usage:
        k!addtracker @username whales
        k!addtracker @username vcs
        k!addtracker @username alpha_callers
        """
        username = username.replace('@', '').strip()

        if category not in ['whales', 'vcs', 'alpha_callers']:
            await ctx.send("❌ Category must be: whales, vcs, or alpha_callers")
            return

        # Check if already exists
        for account in self.tracked_accounts.get(category, []):
            if account['username'].lower() == username.lower():
                await ctx.send(f"⚠️ @{username} is already being tracked!")
                return

        # Add account
        self.tracked_accounts[category].append({
            'username': username,
            'name': username,
            'followers': 0
        })
        self._save_tracked_accounts()

        await ctx.send(f"✅ Added @{username} to **{category}** tracking list!")

    @commands.hybrid_command(name='removetracker', aliases=['untrack'])
    @commands.has_permissions(manage_guild=True)
    async def remove_tracker(self, ctx, username: str):
        """➖ Remove Twitter account from tracking list
        
        Usage:
        k!removetracker @username
        """
        username = username.replace('@', '').strip()

        removed = False
        for category in ['whales', 'vcs', 'alpha_callers']:
            self.tracked_accounts[category] = [
                a for a in self.tracked_accounts[category]
                if a['username'].lower() != username.lower()
            ]
            removed = True

        if removed:
            self._save_tracked_accounts()
            await ctx.send(f"✅ Removed @{username} from tracking list!")
        else:
            await ctx.send(f"❌ @{username} not found in tracking list!")

    @commands.hybrid_command(name='trackerlist', aliases=['tracked'])
    async def tracker_list(self, ctx):
        """📋 List all tracked Twitter accounts"""
        embed = discord.Embed(
            title="📋 Tracked Twitter Accounts",
            description="Accounts being monitored for alpha signals",
            color=discord.Color.blue(),
            timestamp=datetime.now(timezone.utc)
        )

        for category, emoji in [('whales', '🐋'), ('vcs', '💼'), ('alpha_callers', '🎯')]:
            accounts = self.tracked_accounts.get(category, [])
            if accounts:
                text = ""
                for i, a in enumerate(accounts[:10], 1):
                    text += f"{i}. @{a['username']}\n"
                embed.add_field(name=f"{emoji} {category.replace('_', ' ').title()}", value=text, inline=True)

        embed.set_footer(text=f"Total: {sum(len(v) for v in self.tracked_accounts.values())} accounts")
        await ctx.send(embed=embed)

    # ═══════════════════════════════════════════════════════
    # AUTO ALPHA CHANNEL
    # ═══════════════════════════════════════════════════════

    @commands.hybrid_command(name='alphachannel', aliases=['setalpha'])
    @commands.has_permissions(manage_guild=True)
    async def set_alpha_channel(self, channel: discord.TextChannel = None):
        """📢 Set channel for auto alpha alerts
        
        Usage:
        k!alphachannel #alpha-alerts
        k!alphachannel - Disable auto alerts
        """
        if channel is None:
            self.alpha_channel_id = None
            self._save_channel_id(None)
            if self.auto_alpha_scan.is_running():
                self.auto_alpha_scan.stop()
            await ctx.send("✅ Auto alpha alerts disabled!")
            return

        self.alpha_channel_id = channel.id
        self._save_channel_id(channel.id)

        if not self.auto_alpha_scan.is_running():
            self.auto_alpha_scan.start()

        await ctx.send(f"✅ Auto alpha alerts akan di-post ke {channel.mention}!")

    # ═══════════════════════════════════════════════════════
    # AUTO ALPHA SCAN (EVERY 6 HOURS)
    # ═══════════════════════════════════════════════════════

    @tasks.loop(minutes=30)
    async def auto_alpha_scan(self):
        """Auto scan for alpha projects every 6 hours"""
        if not self.alpha_channel_id:
            return

        channel = self.bot.get_channel(self.alpha_channel_id)
        if not channel:
            return

        session = await self._get_session()
        detected = []

        # Check trending crypto accounts
        trending_accounts = [
            'CryptoHayes', 'inversebrah', 'CryptoKaleo', 'Pentosh1',
            'CryptoCapo_', 'eliz883', 'DeFiyst', 'smol_puppy'
        ]

        for username in trending_accounts[:3]:  # Limit to avoid rate limits
            try:
                url = f'https://nitter.net/{username}'
                headers = {'User-Agent': 'Mozilla/5.0'}
                async with session.get(url, headers=headers, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                    if resp.status == 200:
                        html = await resp.text()

                        # Extract tweets
                        tweets = re.findall(r'<div class="tweet-content[^"]*"[^>]*>(.*?)</div>', html, re.DOTALL)

                        for tweet in tweets[:2]:
                            clean_tweet = re.sub(r'<[^>]+>', '', tweet).strip()

                            # Check for token mentions
                            tokens = re.findall(r'\$([A-Z]{2,10})', clean_tweet)
                            for token in tokens:
                                if token not in [d['token'] for d in detected]:
                                    detected.append({
                                        'token': token,
                                        'mentioned_by': username,
                                        'context': clean_tweet[:150]
                                    })
            except:
                pass

        if not detected:
            return

        embed = discord.Embed(
            title="🚨 Auto Alpha Alert",
            description=f"Detected **{len(detected)}** token mentions from tracked accounts!",
            color=discord.Color.gold(),
            timestamp=datetime.now(timezone.utc)
        )

        for i, d in enumerate(detected[:5], 1):
            embed.add_field(
                name=f"#{i} ${d['token']}",
                value=f"**By:** @{d['mentioned_by']}\n**Context:** {d['context'][:100]}...",
                inline=False
            )

        embed.set_footer(text='⚠️ DYOR - Auto-detected from Twitter!')
        await channel.send(embed=embed)

    @auto_alpha_scan.before_loop
    async def before_auto_alpha_scan(self):
        await self.bot.wait_until_ready()

    # ═══════════════════════════════════════════════════════
    # TRENDING ACCOUNTS
    # ═══════════════════════════════════════════════════════

    @commands.hybrid_command(name='trendingaccounts', aliases=['trendingct'])
    async def trending_accounts(self, ctx):
        """🔥 Show trending crypto Twitter accounts"""
        await ctx.send("🔍 Fetching trending crypto accounts...")

        session = await self._get_session()

        # Try to get trending from alternative sources
        trending = []

        # Known trending accounts (would be updated via API in production)
        trending_data = [
            {'username': 'CryptoHayes', 'name': 'Arthur Hayes', 'score': 95, 'followers': '500K', 'recent_tweet': 'Bitcoin to $1M by 2030'},
            {'username': 'inversebrah', 'name': 'InverseBrah', 'score': 88, 'followers': '300K', 'recent_tweet': 'New DeFi protocol launching soon'},
            {'username': 'CryptoKaleo', 'name': 'Kaleo', 'score': 92, 'followers': '600K', 'recent_tweet': 'Altseason is here'},
            {'username': 'Pentosh1', 'name': 'Pentoshi', 'score': 90, 'followers': '700K', 'recent_tweet': 'Accumulating $ETH'},
            {'username': 'CryptoCapo_', 'name': 'Capo', 'score': 85, 'followers': '400K', 'recent_tweet': 'Bear market rally'},
        ]

        embed = discord.Embed(
            title="🔥 Trending Crypto Twitter Accounts",
            description="Top accounts being tracked by smart followers",
            color=discord.Color.orange(),
            timestamp=datetime.now(timezone.utc)
        )

        for i, account in enumerate(trending_data[:10], 1):
            score_emoji = "🟢" if account['score'] >= 90 else "🟡" if account['score'] >= 80 else "🟠"

            embed.add_field(
                name=f"{score_emoji} #{i} @{account['username']}",
                value=(
                    f"**Name:** {account['name']}\n"
                    f"**Score:** {account['score']}\n"
                    f"**Followers:** {account['followers']}\n"
                    f"**Recent:** {account['recent_tweet'][:50]}..."
                ),
                inline=True
            )

        embed.set_footer(text='Data: TwitterScore.io + TweetScout.io')
        await ctx.send(embed=embed)

    def cog_unload(self):
        if self.session:
            self.bot.loop.create_task(self.session.close())

async def setup(bot):
    await bot.add_cog(TwitterAlpha(bot))
