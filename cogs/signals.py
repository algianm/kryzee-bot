"""
Crypto Signal Module - Daily free crypto signals
Based on price action, momentum, and trend analysis
"""
import discord
from discord.ext import commands, tasks
import aiohttp
import json
import os
from datetime import datetime, timezone

class CryptoSignals(commands.Cog):
    """📈 Crypto Signal - Daily free signals"""

    def __init__(self, bot):
        self.bot = bot
        self.allowed_roles = ['💰 CRYPTO HOLDER', '🪙 CRYPTO TRADER', '👑 Owner', '🛡️ Admin', '🔨 Moderator']

    async def cog_check(self, ctx):
        """Role check for all signals commands"""
        user_roles = [r.name for r in ctx.author.roles]
        if any(r in user_roles for r in ['👑 Owner', '🛡️ Admin', '🔨 Moderator']):
            return True
        if any(r in user_roles for r in ['💰 Crypto Whale', '🪙 Airdrop Hunter', '💎 VIP']):
            return True
        embed = discord.Embed(
            title='🔒 Akses Ditolak',
            description='Lu perlu punya role **💰 Crypto Whale**, **🪙 Airdrop Hunter**, atau **💎 VIP** buat akses kategori Signals.\n\nDapatkan role di **#🎫-roles**',
            color=discord.Color.red()
        )
        await ctx.send(embed=embed)
        return False
        self.session = None
        self.signal_channel_file = 'data/signal_channel.json'
        self.signal_channel_id = self._load_channel_id()
        
        # Load other channel IDs
        self.futures_channel_id = self._load_futures_channel_id()
        
        # Start auto tasks
        if self.signal_channel_id:
            self.daily_signal.start()
        if self.futures_channel_id:
            self.daily_futures.start()
        
        # Always start these (they check channel ID internally)
        self.daily_meme_scan.start()
        self.auto_whale_alert.start()
        self.auto_trending.start()

    def _load_channel_id(self):
        try:
            with open(self.signal_channel_file, 'r') as f:
                data = json.load(f)
                return data.get('channel_id')
        except:
            return None

    def _save_channel_id(self, channel_id):
        os.makedirs('data', exist_ok=True)
        with open(self.signal_channel_file, 'w') as f:
            json.dump({'channel_id': channel_id}, f, indent=2)

    async def _get_session(self):
        if self.session is None:
            self.session = aiohttp.ClientSession()
        return self.session

    async def _fetch_prices(self, coin_ids):
        """Fetch price data from CoinGecko"""
        session = await self._get_session()
        ids_str = ','.join(coin_ids)
        url = f'https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&ids={ids_str}&order=market_cap_desc&sparkline=false&price_change_percentage=1h,24h,7d,30d'
        
        try:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                if resp.status == 200:
                    return await resp.json()
                else:
                    print(f"CoinGecko API error: {resp.status}")
                    return None
        except Exception as e:
            print(f"CoinGecko fetch error: {e}")
            return None

    def _analyze_signal(self, coin):
        """Analyze coin and generate signal"""
        name = coin.get('name', 'Unknown')
        symbol = coin.get('symbol', '?').upper()
        price = coin.get('current_price', 0)
        change_1h = coin.get('price_change_percentage_1h_in_currency', 0) or 0
        change_24h = coin.get('price_change_percentage_24h_in_currency', 0) or 0
        change_7d = coin.get('price_change_percentage_7d_in_currency', 0) or 0
        change_30d = coin.get('price_change_percentage_30d_in_currency', 0) or 0
        volume = coin.get('total_volume', 0)
        market_cap = coin.get('market_cap', 0)
        ath = coin.get('ath', 0)
        ath_change = coin.get('ath_change_percentage', 0) or 0

        # Signal logic based on multiple factors
        score = 0
        reasons = []

        # Factor 1: Short-term momentum (1h)
        if change_1h > 3:
            score += 1
            reasons.append(f"📈 1h momentum kuat (+{change_1h:.1f}%)")
        elif change_1h < -3:
            score -= 1
            reasons.append(f"📉 1h momentum lemah ({change_1h:.1f}%)")

        # Factor 2: Daily trend (24h)
        if change_24h > 8:
            score += 2
            reasons.append(f"🚀 Rally 24h (+{change_24h:.1f}%) - Take Profit zone")
        elif change_24h > 3:
            score += 1
            reasons.append(f"📈 Bullish 24h (+{change_24h:.1f}%)")
        elif change_24h < -8:
            score -= 2
            reasons.append(f"💥 Crash 24h ({change_24h:.1f}%) - Potential dip buy")
        elif change_24h < -3:
            score -= 1
            reasons.append(f"📉 Bearish 24h ({change_24h:.1f}%)")

        # Factor 3: Weekly trend (7d)
        if change_7d > 15:
            score += 1
            reasons.append(f"📊 Strong weekly uptrend (+{change_7d:.1f}%)")
        elif change_7d < -15:
            score -= 1
            reasons.append(f"📊 Strong weekly downtrend ({change_7d:.1f}%)")

        # Factor 4: Monthly trend (30d)
        if change_30d > 30:
            score += 1
            reasons.append(f"🔥 Hot monthly (+{change_30d:.1f}%)")
        elif change_30d < -30:
            score -= 1
            reasons.append(f"❄️ Cold monthly ({change_30d:.1f}%)")

        # Factor 5: ATH distance
        if ath_change > -20:
            reasons.append(f"👑 Near ATH ({ath_change:.1f}%)")
        elif ath_change < -70:
            reasons.append(f"💤 Far from ATH ({ath_change:.1f}%)")

        # Factor 6: Volume analysis
        if volume > 1_000_000_000:
            reasons.append("💰 High volume (>$1B)")

        # Generate signal
        if score >= 3:
            signal = "🟢 STRONG BUY"
            emoji = "🟢"
            color = 0x00FF00
        elif score >= 1:
            signal = "🟢 BUY"
            emoji = "🟢"
            color = 0x00CC00
        elif score <= -3:
            signal = "🔴 STRONG SELL"
            emoji = "🔴"
            color = 0xFF0000
        elif score <= -1:
            signal = "🔴 SELL"
            emoji = "🔴"
            color = 0xCC0000
        else:
            signal = "🟡 HOLD"
            emoji = "🟡"
            color = 0xFFFF00

        # Risk level
        volatility = abs(change_24h) + abs(change_7d) / 2
        if volatility > 20:
            risk = "🔴 HIGH"
        elif volatility > 10:
            risk = "🟡 MEDIUM"
        else:
            risk = "🟢 LOW"

        return {
            'name': name,
            'symbol': symbol,
            'price': price,
            'change_1h': change_1h,
            'change_24h': change_24h,
            'change_7d': change_7d,
            'change_30d': change_30d,
            'volume': volume,
            'market_cap': market_cap,
            'ath': ath,
            'ath_change': ath_change,
            'signal': signal,
            'emoji': emoji,
            'color': color,
            'score': score,
            'reasons': reasons,
            'risk': risk,
        }

    def _format_signal_embed(self, signals, title="📊 Crypto Signals"):
        """Format signals into Discord embed"""
        embed = discord.Embed(
            title=title,
            description='Signal berdasarkan analisis price action, momentum, dan trend.',
            color=discord.Color.blue(),
            timestamp=datetime.now(timezone.utc)
        )

        for s in signals:
            # Format price
            if s['price'] >= 1:
                price_str = f"${s['price']:,.2f}"
            else:
                price_str = f"${s['price']:,.6f}"

            # Format volume
            vol = s['volume']
            if vol >= 1_000_000_000:
                vol_str = f"${vol/1_000_000_000:.1f}B"
            elif vol >= 1_000_000:
                vol_str = f"${vol/1_000_000:.1f}M"
            else:
                vol_str = f"${vol:,.0f}"

            # Format market cap
            mc = s['market_cap']
            if mc >= 1_000_000_000:
                mc_str = f"${mc/1_000_000_000:.1f}B"
            elif mc >= 1_000_000:
                mc_str = f"${mc/1_000_000:.1f}M"
            else:
                mc_str = f"${mc:,.0f}"

            # Price changes
            def fmt_change(val):
                if val > 0:
                    return f"+{val:.1f}%"
                return f"{val:.1f}%"

            value = (
                f"**Signal:** {s['signal']}\n"
                f"**Price:** {price_str}\n"
                f"**1h:** {fmt_change(s['change_1h'])} | **24h:** {fmt_change(s['change_24h'])} | **7d:** {fmt_change(s['change_7d'])}\n"
                f"**Volume:** {vol_str} | **MCap:** {mc_str}\n"
                f"**Risk:** {s['risk']}\n"
            )

            if s['reasons']:
                value += f"**Reasons:** {', '.join(s['reasons'][:3])}"

            embed.add_field(
                name=f"{s['emoji']} {s['name']} ({s['symbol']})",
                value=value,
                inline=False
            )

        embed.set_footer(text='⚠️ Bukan financial advice! Selalu DYOR.')
        return embed

    @commands.hybrid_command(name='signal', aliases=['signals', 'crypto_signal'])
    async def signal_command(self, ctx, coins: str = 'top10'):
        """📈 Cek crypto signal sekarang
        
        Usage:
        k!signal - Top 10 coins
        k!signal btc,eth,sol - Specific coins
        k!signal defi - DeFi tokens
        k!signal meme - Meme coins
        """
        await ctx.send("📊 Fetching crypto data...")

        # Determine which coins to fetch
        top_coins = ['bitcoin', 'ethereum', 'binancecoin', 'solana', 'ripple', 'cardano', 'dogecoin', 'polkadot', 'avalanche-2', 'chainlink']
        defi_coins = ['uniswap', 'aave', 'maker', 'compound-governance-token', 'curve-dao-token', 'sushi', 'yearn-finance', 'synthetix-network-token']
        meme_coins = ['dogecoin', 'shiba-inu', 'pepe', 'floki', 'bonk', 'dogwifcoin', 'brett', 'popcat']

        if coins.lower() == 'top10':
            coin_ids = top_coins
        elif coins.lower() == 'defi':
            coin_ids = defi_coins
        elif coins.lower() == 'meme':
            coin_ids = meme_coins
        else:
            # Parse custom coins
            coin_map = {
                'btc': 'bitcoin', 'eth': 'ethereum', 'bnb': 'binancecoin',
                'sol': 'solana', 'xrp': 'ripple', 'ada': 'cardano',
                'doge': 'dogecoin', 'dot': 'polkadot', 'avax': 'avalanche-2',
                'link': 'chainlink', 'uni': 'uniswap', 'aave': 'aave',
                'mkr': 'maker', 'comp': 'compound-governance-token',
                'crv': 'curve-dao-token', 'sushi': 'sushi',
                'yfi': 'yearn-finance', 'snx': 'synthetix-network-token',
                'shib': 'shiba-inu', 'pepe': 'pepe', 'floki': 'floki',
                'bonk': 'bonk', 'wif': 'dogwifcoin', 'brett': 'brett',
                'popcat': 'popcat', 'matic': 'matic-network',
                'arb': 'arbitrum', 'op': 'optimism', 'apt': 'aptos',
                'sui': 'sui', 'near': 'near', 'ftm': 'fantom',
                'atom': 'cosmos', 'algo': 'algorand', 'vet': 'vechain',
                'icp': 'internet-computer', 'fil': 'filecoin',
                'ltc': 'litecoin', 'bch': 'bitcoin-cash',
                'etc': 'ethereum-classic', 'xlm': 'stellar',
                'hbar': 'hedera-hashgraph', 'mnt': 'mantle',
                'inj': 'injective-protocol', 'render': 'render-token',
                'fet': 'fetch-ai', 'rndr': 'render-token',
                'tia': 'celestia', 'sei': 'sei-network',
                'jup': 'jupiter-exchange-solana', 'ray': 'raydium',
                'orca': 'orca', 'stepn': 'green-metaverse-token',
            }
            input_coins = [c.strip().lower() for c in coins.split(',')]
            coin_ids = []
            for c in input_coins:
                if c in coin_map:
                    coin_ids.append(coin_map[c])
                else:
                    coin_ids.append(c)  # Try as CoinGecko ID directly

        if not coin_ids:
            await ctx.send("❌ Coin gak dikenal! Contoh: `k!signal btc,eth,sol`")
            return

        # Fetch data
        data = await self._fetch_prices(coin_ids)
        if not data:
            await ctx.send("❌ Gagal fetch data! Coba lagi nanti.")
            return

        # Analyze each coin
        signals = []
        for coin in data:
            result = self._analyze_signal(coin)
            signals.append(result)

        # Sort by score (best opportunities first)
        signals.sort(key=lambda x: x['score'], reverse=True)

        # Create embed
        embed = self._format_signal_embed(signals, "📊 Crypto Signal - Live Analysis")
        await ctx.send(embed=embed)

    @commands.hybrid_command(name='setchannel', aliases=['setsignal'])
    @commands.has_permissions(manage_guild=True)
    async def set_signal_channel(self, channel: discord.TextChannel = None):
        """📢 Set channel untuk daily signal
        
        Usage:
        k!setchannel #crypto-signals
        k!setchannel - Disable auto signal
        """
        if channel is None:
            self.signal_channel_id = None
            self._save_channel_id(None)
            if self.daily_signal.is_running():
                self.daily_signal.stop()
            await ctx.send("✅ Auto signal disabled!")
            return

        self.signal_channel_id = channel.id
        self._save_channel_id(channel.id)
        
        if not self.daily_signal.is_running():
            self.daily_signal.start()

        await ctx.send(f"✅ Daily signal akan di-post ke {channel.mention} setiap jam 8:00 WIB & 20:00 WIB!")

    @tasks.loop(hours=12)
    async def daily_signal(self):
        """Post daily signal to configured channel"""
        if not self.signal_channel_id:
            return

        channel = self.bot.get_channel(self.signal_channel_id)
        if not channel:
            return

        # Top 10 coins
        coin_ids = ['bitcoin', 'ethereum', 'binancecoin', 'solana', 'ripple', 'cardano', 'dogecoin', 'polkadot', 'avalanche-2', 'chainlink']
        
        data = await self._fetch_prices(coin_ids)
        if not data:
            return

        signals = []
        for coin in data:
            result = self._analyze_signal(coin)
            signals.append(result)

        signals.sort(key=lambda x: x['score'], reverse=True)

        now = datetime.now(timezone.utc)
        title = f"📊 Daily Crypto Signal - {now.strftime('%d %b %Y %H:%M UTC')}"
        embed = self._format_signal_embed(signals, title)

        try:
            await channel.send(embed=embed)
        except Exception as e:
            print(f"Failed to send daily signal: {e}")

    @daily_signal.before_loop
    async def before_daily_signal(self):
        await self.bot.wait_until_ready()

    @commands.hybrid_command(name='whale', aliases=['whalealert'])
    async def whale_alert(self, ctx, coin: str = 'bitcoin'):
        """🐋 Check whale activity & large transactions
        
        Usage:
        k!whale - Bitcoin whale alert
        k!whale eth - Ethereum whale alert
        """
        await ctx.send(f"🐋 Checking whale activity for {coin}...")

        session = await self._get_session()
        
        # Map coin names
        coin_map = {
            'btc': 'bitcoin', 'eth': 'ethereum', 'bnb': 'binancecoin',
            'sol': 'solana', 'xrp': 'ripple', 'ada': 'cardano',
            'doge': 'dogecoin', 'dot': 'polkadot', 'avax': 'avalanche-2',
            'link': 'chainlink',
        }
        coin_id = coin_map.get(coin.lower(), coin.lower())

        # Fetch coin data
        url = f'https://api.coingecko.com/api/v3/coins/{coin_id}?localization=false&tickers=false&community_data=false&developer_data=false'
        
        try:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                if resp.status != 200:
                    await ctx.send(f"❌ Coin '{coin}' gak ditemukan!")
                    return
                data = await resp.json()
        except Exception as e:
            await ctx.send(f"❌ Error: {e}")
            return

        name = data.get('name', coin)
        symbol = data.get('symbol', '?').upper()
        market_data = data.get('market_data', {})
        
        price = market_data.get('current_price', {}).get('usd', 0)
        change_24h = market_data.get('price_change_percentage_24h', 0) or 0
        volume = market_data.get('total_volume', {}).get('usd', 0)
        market_cap = market_data.get('market_cap', {}).get('usd', 0)
        circulating = market_data.get('circulating_supply', 0)
        total_supply = market_data.get('total_supply', 0)
        max_supply = market_data.get('max_supply', 0)

        # Calculate whale metrics
        vol_to_mc = (volume / market_cap * 100) if market_cap > 0 else 0
        
        # Estimate large tx volume (rough estimate)
        large_tx_vol = volume * 0.4  # ~40% of volume is typically whale activity

        def fmt_num(val):
            if val >= 1_000_000_000:
                return f"${val/1_000_000_000:.2f}B"
            elif val >= 1_000_000:
                return f"${val/1_000_000:.2f}M"
            else:
                return f"${val:,.0f}"

        def fmt_supply(val):
            if val >= 1_000_000_000:
                return f"{val/1_000_000_000:.2f}B"
            elif val >= 1_000_000:
                return f"{val/1_000_000:.2f}M"
            else:
                return f"{val:,.0f}"

        # Determine whale sentiment
        if vol_to_mc > 20:
            whale_sentiment = "🔴 EXTREME ACTIVITY - Whales sangat aktif!"
            whale_emoji = "🔴"
        elif vol_to_mc > 10:
            whale_sentiment = "🟡 HIGH ACTIVITY - Banyak whale movement"
            whale_emoji = "🟡"
        elif vol_to_mc > 5:
            whale_sentiment = "🟢 NORMAL - Whale activity normal"
            whale_emoji = "🟢"
        else:
            whale_sentiment = "💤 LOW - Whale sedang tidur"
            whale_emoji = "💤"

        embed = discord.Embed(
            title=f"🐋 Whale Alert - {name} ({symbol})",
            color=discord.Color.blue(),
            timestamp=datetime.now(timezone.utc)
        )

        embed.add_field(name="💰 Price", value=f"${price:,.2f}", inline=True)
        embed.add_field(name="📊 24h Change", value=f"{change_24h:+.1f}%", inline=True)
        embed.add_field(name="📈 Volume 24h", value=fmt_num(volume), inline=True)

        embed.add_field(name="🏦 Market Cap", value=fmt_num(market_cap), inline=True)
        embed.add_field(name="🐋 Est. Whale Volume", value=fmt_num(large_tx_vol), inline=True)
        embed.add_field(name="📊 Vol/MCap Ratio", value=f"{vol_to_mc:.1f}%", inline=True)

        embed.add_field(name="🔄 Circulating Supply", value=f"{fmt_supply(circulating)} {symbol}", inline=True)
        if max_supply:
            embed.add_field(name="📦 Max Supply", value=f"{fmt_supply(max_supply)} {symbol}", inline=True)
            embed.add_field(name="📊 % Minted", value=f"{(circulating/max_supply*100):.1f}%", inline=True)

        embed.add_field(name=f"{whale_emoji} Whale Sentiment", value=whale_sentiment, inline=False)

        embed.set_footer(text='⚠️ Data dari CoinGecko. Whale volume adalah estimasi.')
        await ctx.send(embed=embed)

    @commands.hybrid_command(name='trendingsignals', aliases=['hotsignals', 'gainersig'])
    async def trending_coins(self, ctx):
        """🔥 Trending coins & top gainers/losers"""
        await ctx.send("🔥 Fetching trending data...")

        session = await self._get_session()

        # Fetch trending
        try:
            async with session.get('https://api.coingecko.com/api/v3/search/trending', timeout=aiohttp.ClientTimeout(total=10)) as resp:
                if resp.status != 200:
                    await ctx.send("❌ Gagal fetch data!")
                    return
                trending = await resp.json()
        except Exception as e:
            await ctx.send(f"❌ Error: {e}")
            return

        coins = trending.get('coins', [])[:7]

        embed = discord.Embed(
            title="🔥 Trending on CoinGecko",
            description="Coins yang lagi trending di market!",
            color=discord.Color.orange(),
            timestamp=datetime.now(timezone.utc)
        )

        for i, coin_data in enumerate(coins, 1):
            coin = coin_data.get('item', {})
            name = coin.get('name', '?')
            symbol = coin.get('symbol', '?').upper()
            market_cap_rank = coin.get('market_cap_rank', '?')
            price_btc = coin.get('price_btc', 0)
            
            embed.add_field(
                name=f"#{i} {name} ({symbol})",
                value=f"**MCap Rank:** #{market_cap_rank}\n**Price BTC:** {price_btc:.8f}",
                inline=True
            )

        embed.set_footer(text='Data: CoinGecko')
        await ctx.send(embed=embed)

    # ═══════════════════════════════════════════════════════
    # FUTURES SIGNAL
    # ═══════════════════════════════════════════════════════

    @commands.hybrid_command(name='futures', aliases=['future', 'leverage'])
    async def futures_signal(self, ctx, coin: str = 'bitcoin'):
        """📊 Futures Signal - Long/Short recommendation
        
        Usage:
        k!futures - Bitcoin futures
        k!futures eth - Ethereum futures
        k!futures sol - Solana futures
        """
        await ctx.send(f"📊 Analyzing futures signal for {coin}...")

        session = await self._get_session()

        # Map coin names
        coin_map = {
            'btc': 'bitcoin', 'eth': 'ethereum', 'bnb': 'binancecoin',
            'sol': 'solana', 'xrp': 'ripple', 'ada': 'cardano',
            'doge': 'dogecoin', 'dot': 'polkadot', 'avax': 'avalanche-2',
            'link': 'chainlink', 'matic': 'matic-network', 'arb': 'arbitrum',
            'op': 'optimism', 'apt': 'aptos', 'sui': 'sui',
            'near': 'near', 'ftm': 'fantom', 'atom': 'cosmos',
            'inj': 'injective-protocol', 'render': 'render-token',
            'fet': 'fetch-ai', 'tia': 'celestia', 'sei': 'sei-network',
        }
        coin_id = coin_map.get(coin.lower(), coin.lower())

        # Fetch detailed data
        url = f'https://api.coingecko.com/api/v3/coins/{coin_id}?localization=false&tickers=true&community_data=false&developer_data=false'
        
        try:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                if resp.status != 200:
                    await ctx.send(f"❌ Coin '{coin}' gak ditemukan!")
                    return
                data = await resp.json()
        except Exception as e:
            await ctx.send(f"❌ Error: {e}")
            return

        name = data.get('name', coin)
        symbol = data.get('symbol', '?').upper()
        market_data = data.get('market_data', {})
        
        price = market_data.get('current_price', {}).get('usd', 0)
        change_1h = market_data.get('price_change_percentage_1h_in_currency', 0) or 0
        change_24h = market_data.get('price_change_percentage_24h', 0) or 0
        change_7d = market_data.get('price_change_percentage_7d_in_currency', 0) or 0
        change_30d = market_data.get('price_change_percentage_30d_in_currency', 0) or 0
        high_24h = market_data.get('high_24h', {}).get('usd', 0)
        low_24h = market_data.get('low_24h', {}).get('usd', 0)
        volume = market_data.get('total_volume', {}).get('usd', 0)
        market_cap = market_data.get('market_cap', {}).get('usd', 0)

        # Technical Analysis for Futures
        score = 0
        reasons = []

        # 1. Trend Analysis
        if change_1h > 0 and change_24h > 0 and change_7d > 0:
            score += 3
            reasons.append("📈 Strong uptrend (1h + 24h + 7d all green)")
        elif change_1h < 0 and change_24h < 0 and change_7d < 0:
            score -= 3
            reasons.append("📉 Strong downtrend (1h + 24h + 7d all red)")
        elif change_24h > 0 and change_7d > 0:
            score += 1
            reasons.append("📊 Medium-term bullish")
        elif change_24h < 0 and change_7d < 0:
            score -= 1
            reasons.append("📊 Medium-term bearish")

        # 2. Momentum
        if change_1h > 2:
            score += 1
            reasons.append(f"🚀 Strong 1h momentum (+{change_1h:.1f}%)")
        elif change_1h < -2:
            score -= 1
            reasons.append(f"💥 Weak 1h momentum ({change_1h:.1f}%)")

        # 3. Volatility (good for futures)
        volatility = abs(high_24h - low_24h) / low_24h * 100 if low_24h > 0 else 0
        if volatility > 5:
            reasons.append(f"⚡ High volatility ({volatility:.1f}%) - Good for futures!")
        elif volatility > 3:
            reasons.append(f"📊 Medium volatility ({volatility:.1f}%)")

        # 4. Volume Analysis
        vol_to_mc = (volume / market_cap * 100) if market_cap > 0 else 0
        if vol_to_mc > 15:
            score += 1
            reasons.append(f"💰 High trading activity ({vol_to_mc:.1f}%)")
        elif vol_to_mc > 8:
            reasons.append(f"📊 Good volume ({vol_to_mc:.1f}%)")

        # 5. Support/Resistance
        price_range = high_24h - low_24h
        if price > low_24h + price_range * 0.8:
            reasons.append("⚠️ Near 24h HIGH - Potential resistance")
            score -= 1
        elif price < low_24h + price_range * 0.2:
            reasons.append("✅ Near 24h LOW - Potential support")
            score += 1

        # Generate Signal
        if score >= 3:
            direction = "🟢 LONG"
            leverage = "3x-5x"
            entry = f"${price:,.2f}"
            stop_loss = f"${price * 0.97:,.2f} (-3%)"
            take_profit_1 = f"${price * 1.03:,.2f} (+3%)"
            take_profit_2 = f"${price * 1.05:,.2f} (+5%)"
            take_profit_3 = f"${price * 1.10:,.2f} (+10%)"
            confidence = "HIGH"
            color = 0x00FF00
        elif score >= 1:
            direction = "🟢 LONG"
            leverage = "2x-3x"
            entry = f"${price:,.2f}"
            stop_loss = f"${price * 0.97:,.2f} (-3%)"
            take_profit_1 = f"${price * 1.02:,.2f} (+2%)"
            take_profit_2 = f"${price * 1.04:,.2f} (+4%)"
            take_profit_3 = f"${price * 1.07:,.2f} (+7%)"
            confidence = "MEDIUM"
            color = 0x00CC00
        elif score <= -3:
            direction = "🔴 SHORT"
            leverage = "3x-5x"
            entry = f"${price:,.2f}"
            stop_loss = f"${price * 1.03:,.2f} (+3%)"
            take_profit_1 = f"${price * 0.97:,.2f} (-3%)"
            take_profit_2 = f"${price * 0.95:,.2f} (-5%)"
            take_profit_3 = f"${price * 0.90:,.2f} (-10%)"
            confidence = "HIGH"
            color = 0xFF0000
        elif score <= -1:
            direction = "🔴 SHORT"
            leverage = "2x-3x"
            entry = f"${price:,.2f}"
            stop_loss = f"${price * 1.03:,.2f} (+3%)"
            take_profit_1 = f"${price * 0.98:,.2f} (-2%)"
            take_profit_2 = f"${price * 0.96:,.2f} (-4%)"
            take_profit_3 = f"${price * 0.93:,.2f} (-7%)"
            confidence = "MEDIUM"
            color = 0xCC0000
        else:
            direction = "🟡 NEUTRAL"
            leverage = "1x (spot only)"
            entry = "Wait for clear signal"
            stop_loss = "N/A"
            take_profit_1 = "N/A"
            take_profit_2 = "N/A"
            take_profit_3 = "N/A"
            confidence = "LOW"
            color = 0xFFFF00

        # Risk Assessment
        if volatility > 8:
            risk = "🔴 EXTREME"
        elif volatility > 5:
            risk = "🟠 HIGH"
        elif volatility > 3:
            risk = "🟡 MEDIUM"
        else:
            risk = "🟢 LOW"

        def fmt_num(val):
            if val >= 1_000_000_000:
                return f"${val/1_000_000_000:.2f}B"
            elif val >= 1_000_000:
                return f"${val/1_000_000:.2f}M"
            else:
                return f"${val:,.0f}"

        def fmt_change(val):
            return f"+{val:.1f}%" if val > 0 else f"{val:.1f}%"

        embed = discord.Embed(
            title=f"📊 Futures Signal - {name} ({symbol})",
            description=f"**{direction}** | Confidence: **{confidence}**",
            color=color,
            timestamp=datetime.now(timezone.utc)
        )

        embed.add_field(name="💰 Entry Price", value=entry, inline=True)
        embed.add_field(name="🎯 Leverage", value=leverage, inline=True)
        embed.add_field(name="⚠️ Risk", value=risk, inline=True)

        embed.add_field(name="🛑 Stop Loss", value=stop_loss, inline=True)
        embed.add_field(name="✅ Take Profit 1", value=take_profit_1, inline=True)
        embed.add_field(name="✅ Take Profit 2", value=take_profit_2, inline=True)

        embed.add_field(name="🚀 Take Profit 3", value=take_profit_3, inline=True)
        embed.add_field(name="📊 24h Range", value=f"${low_24h:,.2f} - ${high_24h:,.2f}", inline=True)
        embed.add_field(name="📈 Volatility", value=f"{volatility:.1f}%", inline=True)

        embed.add_field(name="📊 Price Changes", value=(
            f"**1h:** {fmt_change(change_1h)} | **24h:** {fmt_change(change_24h)}\n"
            f"**7d:** {fmt_change(change_7d)} | **30d:** {fmt_change(change_30d)}"
        ), inline=False)

        embed.add_field(name="💡 Analysis", value='\n'.join(reasons[:5]), inline=False)

        embed.add_field(name="⚠️ Risk Management", value=(
            "• **Selalu pakai Stop Loss!**\n"
            "• Jangan leverage >5x kecuali expert\n"
            "• Risk per trade max 2% portfolio\n"
            "• Ini BUKAN financial advice!"
        ), inline=False)

        embed.set_footer(text='⚠️ HIGH RISK - Futures trading bisa habisin modal! DYOR!')
        await ctx.send(embed=embed)

    # ═══════════════════════════════════════════════════════
    # MEME COIN SCANNER
    # ═══════════════════════════════════════════════════════

    @commands.hybrid_command(name='memescan', aliases=['memecheck', 'legitmeme'])
    async def meme_scanner(self, ctx, coin: str = None):
        """🔍 Scan meme coins - Check if legit or scam
        
        Usage:
        k!memescan - Show top legit meme coins
        k!memescan pepe - Check specific meme coin
        k!memescan doge,shib,floki - Check multiple
        """
        await ctx.send("🔍 Scanning meme coins...")

        session = await self._get_session()

        if coin is None:
            # Show top legit meme coins
            url = 'https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&category=meme-token&order=market_cap_desc&per_page=10&page=1&sparkline=false&price_change_percentage=1h,24h,7d'
            
            try:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                    if resp.status != 200:
                        await ctx.send("❌ Gagal fetch data!")
                        return
                    data = await resp.json()
            except Exception as e:
                await ctx.send(f"❌ Error: {e}")
                return

            embed = discord.Embed(
                title="🐸 Top Legit Meme Coins",
                description="Meme coins dengan market cap besar = lebih aman (bukanjamin 100% safe)",
                color=0x00FF00,
                timestamp=datetime.now(timezone.utc)
            )

            for i, c in enumerate(data[:10], 1):
                name = c.get('name', '?')
                symbol = c.get('symbol', '?').upper()
                price = c.get('current_price', 0)
                change_24h = c.get('price_change_percentage_24h', 0) or 0
                mcap = c.get('market_cap', 0)
                vol = c.get('total_volume', 0)

                def fmt_mc(val):
                    if val >= 1_000_000_000:
                        return f"${val/1_000_000_000:.1f}B"
                    elif val >= 1_000_000:
                        return f"${val/1_000_000:.1f}M"
                    else:
                        return f"${val:,.0f}"

                # Legitimacy score based on market cap
                if mcap > 1_000_000_000:
                    legit = "🟢 LEGIT"
                elif mcap > 100_000_000:
                    legit = "🟡 OK"
                elif mcap > 10_000_000:
                    legit = "🟠 RISKY"
                else:
                    legit = "🔴 DANGER"

                price_str = f"${price:,.6f}" if price < 0.01 else f"${price:,.2f}"
                change_str = f"+{change_24h:.1f}%" if change_24h > 0 else f"{change_24h:.1f}%"

                embed.add_field(
                    name=f"#{i} {name} ({symbol})",
                    value=(
                        f"**Price:** {price_str}\n"
                        f"**24h:** {change_str}\n"
                        f"**MCap:** {fmt_mc(mcap)}\n"
                        f"**Status:** {legit}"
                    ),
                    inline=True
                )

            embed.set_footer(text='⚠️ Meme coins are HIGH RISK! Never invest more than you can lose!')
            await ctx.send(embed=embed)
            return

        # Check specific meme coin(s)
        coins_input = [c.strip().lower() for c in coin.split(',')]
        
        coin_map = {
            'doge': 'dogecoin', 'shib': 'shiba-inu', 'pepe': 'pepe',
            'floki': 'floki', 'bonk': 'bonk', 'wif': 'dogwifcoin',
            'brett': 'brett', 'popcat': 'popcat', 'babydoge': 'baby-doge-coin',
            'safemoon': 'safemoon', 'elon': 'dogelon-mars', 'kishu': 'kishu-inu',
            'akita': 'akita-inu', 'hoge': 'hoge-finance', 'cate': 'catecoin',
            'samoyedcoin': 'samoyedcoin', 'wojak': 'wojak', 'turbo': 'turbo',
            'mog': 'mog-coin', 'ponke': 'ponke', 'giga': 'giga-chad',
            'bobo': 'bobo', 'toshi': 'toshi', 'neiro': 'neiro',
        }

        coin_ids = []
        for c in coins_input:
            if c in coin_map:
                coin_ids.append(coin_map[c])
            else:
                coin_ids.append(c)

        ids_str = ','.join(coin_ids)
        url = f'https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&ids={ids_str}&order=market_cap_desc&sparkline=false&price_change_percentage=1h,24h,7d'

        try:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                if resp.status != 200:
                    await ctx.send(f"❌ Coin gak ditemukan!")
                    return
                data = await resp.json()
        except Exception as e:
            await ctx.send(f"❌ Error: {e}")
            return

        if not data:
            await ctx.send("❌ Data kosong!")
            return

        for c in data:
            name = c.get('name', '?')
            symbol = c.get('symbol', '?').upper()
            price = c.get('current_price', 0)
            change_1h = c.get('price_change_percentage_1h_in_currency', 0) or 0
            change_24h = c.get('price_change_percentage_24h', 0) or 0
            change_7d = c.get('price_change_percentage_7d_in_currency', 0) or 0
            mcap = c.get('market_cap', 0)
            vol = c.get('total_volume', 0)
            ath = c.get('ath', 0)
            ath_change = c.get('ath_change_percentage', 0) or 0

            def fmt_mc(val):
                if val >= 1_000_000_000:
                    return f"${val/1_000_000_000:.2f}B"
                elif val >= 1_000_000:
                    return f"${val/1_000_000:.2f}M"
                else:
                    return f"${val:,.0f}"

            # Safety Score
            safety_score = 0
            safety_reasons = []

            # Market Cap check
            if mcap > 1_000_000_000:
                safety_score += 3
                safety_reasons.append("🟢 Large market cap (>$1B) - Established")
            elif mcap > 100_000_000:
                safety_score += 2
                safety_reasons.append("🟡 Medium market cap ($100M-$1B)")
            elif mcap > 10_000_000:
                safety_score += 1
                safety_reasons.append("🟠 Small market cap ($10M-$100M) - Risky")
            else:
                safety_reasons.append("🔴 Micro market cap (<$10M) - VERY RISKY")

            # Volume check
            vol_ratio = (vol / mcap * 100) if mcap > 0 else 0
            if vol_ratio > 20:
                safety_score += 1
                safety_reasons.append("💰 High trading volume")
            elif vol_ratio > 5:
                safety_reasons.append("📊 Normal volume")
            else:
                safety_reasons.append("⚠️ Low volume - Hard to sell")

            # ATH check
            if ath_change > -50:
                safety_reasons.append(f"📈 Near ATH ({ath_change:.0f}%)")
            elif ath_change > -80:
                safety_reasons.append(f"📉 Far from ATH ({ath_change:.0f}%)")
            else:
                safety_score -= 1
                safety_reasons.append(f"💀 Very far from ATH ({ath_change:.0f}%) - Down bad")

            # Age check (approximate by market cap rank)
            rank = c.get('market_cap_rank', 999)
            if rank and rank < 100:
                safety_score += 2
                safety_reasons.append("🏆 Top 100 - Established project")
            elif rank and rank < 300:
                safety_score += 1
                safety_reasons.append("📊 Top 300 - Known project")

            # Final verdict
            if safety_score >= 4:
                verdict = "🟢 LEGIT - Relatively safe for meme coin"
                color = 0x00FF00
            elif safety_score >= 2:
                verdict = "🟡 OK - Do your research"
                color = 0xFFFF00
            elif safety_score >= 0:
                verdict = "🟠 RISKY - Be careful"
                color = 0xFFA500
            else:
                verdict = "🔴 DANGER - Probably a trap"
                color = 0xFF0000

            price_str = f"${price:,.8f}" if price < 0.0001 else f"${price:,.6f}" if price < 0.01 else f"${price:,.4f}" if price < 1 else f"${price:,.2f}"

            def fmt_change(val):
                return f"+{val:.1f}%" if val > 0 else f"{val:.1f}%"

            embed = discord.Embed(
                title=f"🔍 Meme Coin Scan - {name} ({symbol})",
                description=f"**Verdict:** {verdict}",
                color=color,
                timestamp=datetime.now(timezone.utc)
            )

            embed.add_field(name="💰 Price", value=price_str, inline=True)
            embed.add_field(name="📊 MCap", value=fmt_mc(mcap), inline=True)
            embed.add_field(name="📈 Volume 24h", value=fmt_mc(vol), inline=True)

            embed.add_field(name="📊 1h", value=fmt_change(change_1h), inline=True)
            embed.add_field(name="📊 24h", value=fmt_change(change_24h), inline=True)
            embed.add_field(name="📊 7d", value=fmt_change(change_7d), inline=True)

            embed.add_field(name="👑 ATH", value=f"${ath:,.6f}" if ath < 1 else f"${ath:,.2f}", inline=True)
            embed.add_field(name="📉 From ATH", value=f"{ath_change:.1f}%", inline=True)
            embed.add_field(name="🏆 Rank", value=f"#{rank}" if rank else "N/A", inline=True)

            embed.add_field(name="🔍 Safety Analysis", value='\n'.join(safety_reasons), inline=False)

            embed.add_field(name="💡 Tips", value=(
                "• Cek **liquidity** di DEX sebelum buy\n"
                "• Cek **contract** di BSCScan/Etherscan\n"
                "• Cek **social media** - Twitter, Telegram\n"
                "• Cek **holders** - Jangan beli yang 1 holder >50%\n"
                "• **Take profit** - Jangan greedy!"
            ), inline=False)

            embed.set_footer(text='⚠️ Meme coins are EXTREMELY RISKY! Never invest more than you can lose!')
            await ctx.send(embed=embed)

    # ═══════════════════════════════════════════════════════
    # DAILY FUTURES SIGNAL (AUTO)
    # ═══════════════════════════════════════════════════════

    @commands.hybrid_command(name='futureschannel', aliases=['setfutures'])
    @commands.has_permissions(manage_guild=True)
    async def set_futures_channel(self, channel: discord.TextChannel = None):
        """📢 Set channel untuk daily futures signal
        
        Usage:
        k!futureschannel #futures-signals
        k!futureschannel - Disable auto futures signal
        """
        if channel is None:
            self.futures_channel_id = None
            self._save_futures_channel_id(None)
            if self.daily_futures.is_running():
                self.daily_futures.stop()
            await ctx.send("✅ Auto futures signal disabled!")
            return

        self.futures_channel_id = channel.id
        self._save_futures_channel_id(channel.id)
        
        if not self.daily_futures.is_running():
            self.daily_futures.start()

        await ctx.send(f"✅ Daily futures signal akan di-post ke {channel.mention}!")

    def _load_futures_channel_id(self):
        try:
            with open('data/futures_channel.json', 'r') as f:
                data = json.load(f)
                return data.get('channel_id')
        except:
            return None

    def _save_futures_channel_id(self, channel_id):
        os.makedirs('data', exist_ok=True)
        with open('data/futures_channel.json', 'w') as f:
            json.dump({'channel_id': channel_id}, f, indent=2)

    @tasks.loop(hours=6)
    async def daily_futures(self):
        """Post futures signal every 6 hours"""
        if not hasattr(self, 'futures_channel_id') or not self.futures_channel_id:
            return

        channel = self.bot.get_channel(self.futures_channel_id)
        if not channel:
            return

        # Top futures coins
        futures_coins = [
            ('bitcoin', 'BTC'), ('ethereum', 'ETH'), ('solana', 'SOL'),
            ('binancecoin', 'BNB'), ('ripple', 'XRP'), ('avalanche-2', 'AVAX'),
            ('arbitrum', 'ARB'), ('optimism', 'OP'), ('injective-protocol', 'INJ'),
        ]

        signals = []
        for coin_id, symbol in futures_coins:
            try:
                url = f'https://api.coingecko.com/api/v3/coins/{coin_id}?localization=false&tickers=false&community_data=false&developer_data=false'
                async with self.session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        md = data.get('market_data', {})
                        
                        price = md.get('current_price', {}).get('usd', 0)
                        change_1h = md.get('price_change_percentage_1h_in_currency', 0) or 0
                        change_24h = md.get('price_change_percentage_24h', 0) or 0
                        change_7d = md.get('price_change_percentage_7d_in_currency', 0) or 0
                        high_24h = md.get('high_24h', {}).get('usd', 0)
                        low_24h = md.get('low_24h', {}).get('usd', 0)

                        # Quick analysis
                        score = 0
                        if change_1h > 0 and change_24h > 0 and change_7d > 0:
                            score = 3
                        elif change_24h > 0 and change_7d > 0:
                            score = 1
                        elif change_1h < 0 and change_24h < 0 and change_7d < 0:
                            score = -3
                        elif change_24h < 0 and change_7d < 0:
                            score = -1

                        volatility = abs(high_24h - low_24h) / low_24h * 100 if low_24h > 0 else 0

                        signals.append({
                            'symbol': symbol,
                            'price': price,
                            'change_1h': change_1h,
                            'change_24h': change_24h,
                            'change_7d': change_7d,
                            'score': score,
                            'volatility': volatility,
                        })
            except:
                pass

        if not signals:
            return

        embed = discord.Embed(
            title="📊 6-Hourly Futures Signal",
            description="Top futures coins analysis",
            color=discord.Color.blue(),
            timestamp=datetime.now(timezone.utc)
        )

        for s in sorted(signals, key=lambda x: x['score'], reverse=True):
            if s['score'] >= 3:
                direction = "🟢 LONG 3-5x"
            elif s['score'] >= 1:
                direction = "🟢 LONG 2-3x"
            elif s['score'] <= -3:
                direction = "🔴 SHORT 3-5x"
            elif s['score'] <= -1:
                direction = "🔴 SHORT 2-3x"
            else:
                direction = "🟡 NEUTRAL"

            def fmt_c(val):
                return f"+{val:.1f}%" if val > 0 else f"{val:.1f}%"

            embed.add_field(
                name=f"{s['symbol']}",
                value=(
                    f"**{direction}**\n"
                    f"${s['price']:,.2f}\n"
                    f"1h: {fmt_c(s['change_1h'])} | 24h: {fmt_c(s['change_24h'])}\n"
                    f"Vol: {s['volatility']:.1f}%"
                ),
                inline=True
            )

        embed.set_footer(text='⚠️ HIGH RISK - Not financial advice! Always use Stop Loss!')
        await channel.send(embed=embed)

    @daily_futures.before_loop
    async def before_daily_futures(self):
        await self.bot.wait_until_ready()

    # ═══════════════════════════════════════════════════════
    # AUTO MEME SCANNER (DAILY)
    # ═══════════════════════════════════════════════════════

    def _load_meme_channel_id(self):
        try:
            with open('data/meme_channel.json', 'r') as f:
                data = json.load(f)
                return data.get('channel_id')
        except:
            return None

    @tasks.loop(hours=24)
    async def daily_meme_scan(self):
        """Auto scan top meme coins daily"""
        meme_channel_id = self._load_meme_channel_id()
        if not meme_channel_id:
            return

        channel = self.bot.get_channel(meme_channel_id)
        if not channel:
            return

        session = await self._get_session()
        url = 'https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&category=meme-token&order=market_cap_desc&per_page=10&page=1&sparkline=false&price_change_percentage=1h,24h,7d'

        try:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                if resp.status != 200:
                    return
                data = await resp.json()
        except:
            return

        if not data:
            return

        embed = discord.Embed(
            title="🐸 Daily Meme Coin Scan",
            description="Top 10 meme coins by market cap - Auto scan!",
            color=discord.Color.gold(),
            timestamp=datetime.now(timezone.utc)
        )

        for i, c in enumerate(data[:10], 1):
            name = c.get('name', '?')
            symbol = c.get('symbol', '?').upper()
            price = c.get('current_price', 0) or 0
            change_24h = c.get('price_change_percentage_24h', 0) or 0
            mcap = c.get('market_cap', 0) or 0
            
            # Handle dict values from CoinGecko
            if isinstance(mcap, dict):
                mcap = mcap.get('usd', 0) or 0
            if isinstance(price, dict):
                price = price.get('usd', 0) or 0

            def fmt_mc(val):
                if val >= 1_000_000_000:
                    return f"${val/1_000_000_000:.1f}B"
                elif val >= 1_000_000:
                    return f"${val/1_000_000:.1f}M"
                else:
                    return f"${val:,.0f}"

            if mcap > 1_000_000_000:
                legit = "🟢 LEGIT"
            elif mcap > 100_000_000:
                legit = "🟡 OK"
            elif mcap > 10_000_000:
                legit = "🟠 RISKY"
            else:
                legit = "🔴 DANGER"

            price_str = f"${price:,.6f}" if price < 0.01 else f"${price:,.2f}"
            change_str = f"+{change_24h:.1f}%" if change_24h > 0 else f"{change_24h:.1f}%"

            embed.add_field(
                name=f"#{i} {name} ({symbol})",
                value=f"**Price:** {price_str}\n**24h:** {change_str}\n**MCap:** {fmt_mc(mcap)}\n**Status:** {legit}",
                inline=True
            )

        embed.set_footer(text='⚠️ Meme coins are HIGH RISK! Never invest more than you can lose!')
        await channel.send(embed=embed)

    @daily_meme_scan.before_loop
    async def before_daily_meme_scan(self):
        await self.bot.wait_until_ready()

    # ═══════════════════════════════════════════════════════
    # AUTO WHALE ALERTS (EVERY 4 HOURS)
    # ═══════════════════════════════════════════════════════

    def _load_whale_channel_id(self):
        try:
            with open('data/whale_channel.json', 'r') as f:
                data = json.load(f)
                return data.get('channel_id')
        except:
            return None

    @tasks.loop(hours=4)
    async def auto_whale_alert(self):
        """Auto whale alert every 4 hours"""
        whale_channel_id = self._load_whale_channel_id()
        if not whale_channel_id:
            return

        channel = self.bot.get_channel(whale_channel_id)
        if not channel:
            return

        session = await self._get_session()
        
        # Check top 5 coins for whale activity
        whale_coins = ['bitcoin', 'ethereum', 'solana', 'binancecoin', 'ripple']
        
        alerts = []
        for coin_id in whale_coins:
            try:
                url = f'https://api.coingecko.com/api/v3/coins/{coin_id}?localization=false&tickers=false&community_data=false&developer_data=false'
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        md = data.get('market_data', {})
                        
                        name = data.get('name', coin_id)
                        symbol = data.get('symbol', '?').upper()
                        volume = md.get('total_volume', {}).get('usd', 0)
                        mcap = md.get('market_cap', {}).get('usd', 0)
                        change_24h = md.get('price_change_percentage_24h', 0) or 0
                        
                        vol_ratio = (volume / mcap * 100) if mcap > 0 else 0
                        
                        # Only alert if high activity
                        if vol_ratio > 10 or abs(change_24h) > 5:
                            alerts.append({
                                'name': name,
                                'symbol': symbol,
                                'volume': volume,
                                'mcap': mcap,
                                'vol_ratio': vol_ratio,
                                'change_24h': change_24h,
                            })
            except:
                pass

        if not alerts:
            return

        embed = discord.Embed(
            title="🐋 Whale Alert - Auto",
            description="High activity detected!",
            color=discord.Color.blue(),
            timestamp=datetime.now(timezone.utc)
        )

        for a in alerts:
            def fmt_num(val):
                if val >= 1_000_000_000:
                    return f"${val/1_000_000_000:.2f}B"
                elif val >= 1_000_000:
                    return f"${val/1_000_000:.2f}M"
                else:
                    return f"${val:,.0f}"

            change_str = f"+{a['change_24h']:.1f}%" if a['change_24h'] > 0 else f"{a['change_24h']:.1f}%"
            
            if a['vol_ratio'] > 15:
                sentiment = "🔴 EXTREME"
            elif a['vol_ratio'] > 10:
                sentiment = "🟡 HIGH"
            else:
                sentiment = "🟢 NORMAL"

            embed.add_field(
                name=f"{a['symbol']}",
                value=(
                    f"**Vol:** {fmt_num(a['volume'])}\n"
                    f"**Vol/MCap:** {a['vol_ratio']:.1f}%\n"
                    f"**24h:** {change_str}\n"
                    f"**Activity:** {sentiment}"
                ),
                inline=True
            )

        embed.set_footer(text='⚠️ Whale data from CoinGecko')
        await channel.send(embed=embed)

    @auto_whale_alert.before_loop
    async def before_auto_whale_alert(self):
        await self.bot.wait_until_ready()

    # ═══════════════════════════════════════════════════════
    # AUTO TRENDING (EVERY 6 HOURS)
    # ═══════════════════════════════════════════════════════

    def _load_trending_channel_id(self):
        try:
            with open('data/trending_channel.json', 'r') as f:
                data = json.load(f)
                return data.get('channel_id')
        except:
            return None

    @tasks.loop(hours=6)
    async def auto_trending(self):
        """Auto trending every 6 hours"""
        trending_channel_id = self._load_trending_channel_id()
        if not trending_channel_id:
            return

        channel = self.bot.get_channel(trending_channel_id)
        if not channel:
            return

        session = await self._get_session()

        # Fetch trending
        try:
            async with session.get('https://api.coingecko.com/api/v3/search/trending', timeout=aiohttp.ClientTimeout(total=10)) as resp:
                if resp.status != 200:
                    return
                trending = await resp.json()
        except:
            return

        coins = trending.get('coins', [])[:7]

        embed = discord.Embed(
            title="🔥 Trending on CoinGecko - Auto",
            description="Coins yang lagi hot di market!",
            color=discord.Color.orange(),
            timestamp=datetime.now(timezone.utc)
        )

        for i, coin_data in enumerate(coins, 1):
            coin = coin_data.get('item', {})
            name = coin.get('name', '?')
            symbol = coin.get('symbol', '?').upper()
            market_cap_rank = coin.get('market_cap_rank', '?')
            price_btc = coin.get('price_btc', 0)

            embed.add_field(
                name=f"#{i} {name} ({symbol})",
                value=f"**MCap Rank:** #{market_cap_rank}\n**Price BTC:** {price_btc:.8f}",
                inline=True
            )

        # Also fetch top gainers/losers
        try:
            url = 'https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&order=market_cap_desc&per_page=20&page=1&sparkline=false&price_change_percentage=24h'
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                if resp.status == 200:
                    market_data = await resp.json()
                    
                    # Top gainers
                    gainers = sorted(market_data, key=lambda x: x.get('price_change_percentage_24h', 0) or 0, reverse=True)[:3]
                    losers = sorted(market_data, key=lambda x: x.get('price_change_percentage_24h', 0) or 0)[:3]
                    
                    gainer_text = ""
                    for g in gainers:
                        change = g.get('price_change_percentage_24h', 0) or 0
                        gainer_text += f"• **{g['symbol'].upper()}** +{change:.1f}%\n"
                    
                    loser_text = ""
                    for l in losers:
                        change = l.get('price_change_percentage_24h', 0) or 0
                        loser_text += f"• **{l['symbol'].upper()}** {change:.1f}%\n"
                    
                    embed.add_field(name="📈 Top Gainers (24h)", value=gainer_text, inline=True)
                    embed.add_field(name="📉 Top Losers (24h)", value=loser_text, inline=True)
        except:
            pass

        embed.set_footer(text='Data: CoinGecko')
        await channel.send(embed=embed)

    @auto_trending.before_loop
    async def before_auto_trending(self):
        await self.bot.wait_until_ready()

async def setup(bot):
    await bot.add_cog(CryptoSignals(bot))
