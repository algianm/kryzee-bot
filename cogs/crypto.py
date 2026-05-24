"""
Crypto Module - Price check, alerts, portfolio, gas tracker, market data
"""
import discord
from discord.ext import commands, tasks
import aiohttp
import json
from datetime import datetime, timezone

class Crypto(commands.Cog):
    """💰 Crypto commands - price check, alerts, portfolio, market data"""

    def __init__(self, bot):
        self.bot = bot
        self.portfolios = {}
        self.allowed_roles = ['💰 CRYPTO HOLDER', '🪙 CRYPTO TRADER', '👑 Owner', '🛡️ Admin', '🔨 Moderator']

    async def cog_check(self, ctx):
        """Role check for all crypto commands"""
        user_roles = [r.name for r in ctx.author.roles]
        # Always allow Owner, Admin, Moderator
        if any(r in user_roles for r in ['👑 Owner', '🛡️ Admin', '🔨 Moderator']):
            return True
        # Check crypto-specific roles
        if any(r in user_roles for r in ['💰 Crypto Whale', '🪙 Airdrop Hunter', '💎 VIP']):
            return True
        # Deny access
        embed = discord.Embed(
            title='🔒 Akses Ditolak',
            description='Lu perlu punya role **💰 Crypto Whale**, **🪙 Airdrop Hunter**, atau **💎 VIP** buat akses kategori Crypto.\n\nDapatkan role di **#🎫-roles**',
            color=discord.Color.red()
        )
        await ctx.send(embed=embed)
        return False
        self.alerts = {}
        self.price_cache = {}
        self.cache_time = None
        self.alert_check.start()

    def cog_unload(self):
        self.alert_check.cancel()

    @commands.hybrid_command(name='price', aliases=['p'])
    @commands.cooldown(1, 5, commands.BucketType.user)
    async def price(self, ctx, symbol: str = 'bitcoin'):
        """💰 Cek harga crypto. Contoh: k!price bitcoin / k!price eth"""
        await ctx.defer()
        url = f'https://api.coingecko.com/api/v3/simple/price'
        params = {
            'ids': symbol.lower(),
            'vs_currencies': 'usd,idr',
            'include_24hr_change': 'true',
            'include_market_cap': 'true',
            'include_24hr_vol': 'true'
        }
        try:
            async with self.bot.session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=10)) as r:
                data = await r.json()
                if not data:
                    search_url = 'https://api.coingecko.com/api/v3/search'
                    async with self.bot.session.get(search_url, params={'query': symbol}, timeout=aiohttp.ClientTimeout(total=10)) as sr:
                        search_data = await sr.json()
                        if search_data.get('coins'):
                            coin = search_data['coins'][0]
                            coin_id = coin['id']
                            params['ids'] = coin_id
                            async with self.bot.session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=10)) as r2:
                                data = await r2.json()
                                symbol = coin_id
                        else:
                            return await ctx.send(f'❌ Crypto **{symbol}** gak ditemukan bro!')

                coin_data = list(data.values())[0]
                usd = coin_data.get('usd', 0)
                idr = coin_data.get('idr', 0)
                change = coin_data.get('usd_24h_change', 0)
                mcap = coin_data.get('usd_market_cap', 0)
                vol = coin_data.get('usd_24h_vol', 0)

                emoji = '🟢' if change >= 0 else '🔴'
                change_str = f'+{change:.2f}%' if change >= 0 else f'{change:.2f}%'

                embed = discord.Embed(
                    title=f'💰 {symbol.upper()} Price',
                    color=discord.Color.green() if change >= 0 else discord.Color.red(),
                    timestamp=datetime.now(timezone.utc)
                )
                embed.add_field(name='💵 USD', value=f'**${usd:,.2f}**', inline=True)
                embed.add_field(name='💵 IDR', value=f'**Rp {idr:,.0f}**', inline=True)
                embed.add_field(name='📊 24h Change', value=f'{emoji} **{change_str}**', inline=True)
                embed.add_field(name='🏦 Market Cap', value=f'${mcap:,.0f}', inline=True)
                embed.add_field(name='📈 Volume 24h', value=f'${vol:,.0f}', inline=True)
                embed.set_footer(text='Data from CoinGecko')
                await ctx.send(embed=embed)
        except Exception as e:
            await ctx.send(f'❌ Error: {str(e)[:200]}')

    @commands.hybrid_command(name='chart', aliases=['c'])
    @commands.cooldown(1, 10, commands.BucketType.user)
    async def chart(self, ctx, symbol: str = 'bitcoin', days: int = 7):
        """📈 Lihat chart crypto. Contoh: k!chart bitcoin 30"""
        await ctx.defer()
        url = f'https://api.coingecko.com/api/v3/coins/{symbol.lower()}/market_chart'
        params = {'vs_currency': 'usd', 'days': min(days, 365)}
        try:
            async with self.bot.session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=15)) as r:
                data = await r.json()
                if 'prices' not in data:
                    return await ctx.send(f'❌ Chart untuk **{symbol}** gak ditemukan!')

                prices = data['prices']
                recent = prices[-24:]
                max_p = max(p[1] for p in recent)
                min_p = min(p[1] for p in recent)
                range_p = max_p - min_p if max_p != min_p else 1

                chart_lines = []
                for _, price in recent:
                    bar_len = int(((price - min_p) / range_p) * 20)
                    chart_lines.append(f'{"█" * bar_len}{"░" * (20 - bar_len)} ${price:,.0f}')

                embed = discord.Embed(
                    title=f'📈 {symbol.upper()} Chart ({days}d)',
                    description=f'```\n' + '\n'.join(chart_lines[-12:]) + '\n```',
                    color=discord.Color.gold(),
                    timestamp=datetime.now(timezone.utc)
                )
                embed.add_field(name='🔺 High', value=f'${max_p:,.2f}', inline=True)
                embed.add_field(name='🔻 Low', value=f'${min_p:,.2f}', inline=True)
                embed.add_field(name='📊 Current', value=f'${recent[-1][1]:,.2f}', inline=True)
                await ctx.send(embed=embed)
        except Exception as e:
            await ctx.send(f'❌ Error: {str(e)[:200]}')

    @commands.hybrid_command(name='prices', aliases=['ps', 'ticker'])
    @commands.cooldown(1, 10, commands.BucketType.user)
    async def prices_cmd(self, ctx, symbol1: str = 'bitcoin', symbol2: str = 'ethereum', symbol3: str = 'solana', symbol4: str = 'cardano', symbol5: str = 'dogecoin'):
        """💰 Cek banyak harga sekaligus. Contoh: k!prices bitcoin ethereum solana"""
        await ctx.defer()
        ids = ','.join([symbol1, symbol2, symbol3, symbol4, symbol5])
        url = 'https://api.coingecko.com/api/v3/simple/price'
        params = {
            'ids': ids,
            'vs_currencies': 'usd',
            'include_24hr_change': 'true'
        }
        try:
            async with self.bot.session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=10)) as r:
                data = await r.json()
                embed = discord.Embed(
                    title='💰 Crypto Prices',
                    color=discord.Color.gold(),
                    timestamp=datetime.now(timezone.utc)
                )
                for coin_id, info in data.items():
                    usd = info.get('usd', 0)
                    change = info.get('usd_24h_change', 0)
                    emoji = '🟢' if change >= 0 else '🔴'
                    change_str = f'+{change:.2f}%' if change >= 0 else f'{change:.2f}%'
                    embed.add_field(
                        name=f'{coin_id.upper()}',
                        value=f'${usd:,.2f} {emoji} {change_str}',
                        inline=True
                    )
                embed.set_footer(text='Data from CoinGecko')
                await ctx.send(embed=embed)
        except Exception as e:
            await ctx.send(f'❌ Error: {str(e)[:200]}')

    @commands.hybrid_command(name='gas', aliases=['gasfee'])
    @commands.cooldown(1, 10, commands.BucketType.user)
    async def gas(self, ctx):
        """⛽ Cek gas fee Ethereum"""
        await ctx.defer()
        try:
            url = 'https://api.etherscan.io/api'
            params = {
                'module': 'gastracker',
                'action': 'gasoracle',
                'apikey': 'YourApiKeyToken'
            }
            async with self.bot.session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=10)) as r:
                data = await r.json()
                if data.get('status') == '1':
                    result = data['result']
                    embed = discord.Embed(
                        title='⛽ Ethereum Gas Tracker',
                        color=discord.Color.orange(),
                        timestamp=datetime.now(timezone.utc)
                    )
                    embed.add_field(name='🐢 Slow', value=f"{result.get('SafeGasPrice', '?')} gwei", inline=True)
                    embed.add_field(name='🚶 Standard', value=f"{result.get('ProposeGasPrice', '?')} gwei", inline=True)
                    embed.add_field(name='🚀 Fast', value=f"{result.get('FastGasPrice', '?')} gwei", inline=True)
                    embed.set_footer(text='Data from Etherscan')
                    await ctx.send(embed=embed)
                else:
                    await ctx.send('❌ Gak bisa fetch gas data, coba lagi nanti!')
        except Exception as e:
            await ctx.send(f'❌ Error: {str(e)[:200]}')

    @commands.hybrid_command(name='trending', aliases=['trend'])
    @commands.cooldown(1, 15, commands.BucketType.user)
    async def trending(self, ctx):
        """🔥 Lihat crypto yang lagi trending"""
        await ctx.defer()
        try:
            url = 'https://api.coingecko.com/api/v3/search/trending'
            async with self.bot.session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as r:
                data = await r.json()
                embed = discord.Embed(
                    title='🔥 Trending Crypto (24h)',
                    color=discord.Color.red(),
                    timestamp=datetime.now(timezone.utc)
                )
                for i, coin in enumerate(data.get('coins', [])[:10]):
                    item = coin['item']
                    symbol = item.get('symbol', '?')
                    name = item.get('name', '?')
                    rank = item.get('market_cap_rank', '?')
                    embed.add_field(
                        name=f'#{i+1} {name} ({symbol})',
                        value=f'Rank: #{rank}',
                        inline=True
                    )
                embed.set_footer(text='Data from CoinGecko')
                await ctx.send(embed=embed)
        except Exception as e:
            await ctx.send(f'❌ Error: {str(e)[:200]}')

    @commands.hybrid_command(name='portfolio', aliases=['port', 'pf'])
    async def portfolio(self, ctx, action: str = 'show', symbol: str = None, amount: float = None):
        """📊 Kelola portfolio crypto. k!portfolio add bitcoin 0.5 / k!portfolio show"""
        uid = str(ctx.author.id)
        if action == 'show' or action == 'view':
            if uid not in self.portfolios or not self.portfolios[uid]:
                return await ctx.send('📊 Portfolio lu masih kosong! Tambah pakai `k!portfolio add <symbol> <amount>`')
            ids = ','.join(self.portfolios[uid].keys())
            url = 'https://api.coingecko.com/api/v3/simple/price'
            params = {'ids': ids, 'vs_currencies': 'usd'}
            try:
                async with self.bot.session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=10)) as r:
                    prices = await r.json()
                    embed = discord.Embed(
                        title=f'📊 {ctx.author.display_name}\'s Portfolio',
                        color=discord.Color.blue(),
                        timestamp=datetime.now(timezone.utc)
                    )
                    total = 0
                    for sym, amt in self.portfolios[uid].items():
                        price = prices.get(sym, {}).get('usd', 0)
                        value = price * amt
                        total += value
                        embed.add_field(
                            name=f'{sym.upper()}',
                            value=f'{amt} coins = **${value:,.2f}**',
                            inline=True
                        )
                    embed.add_field(name='💰 Total Value', value=f'**${total:,.2f}**', inline=False)
                    await ctx.send(embed=embed)
            except Exception as e:
                await ctx.send(f'❌ Error: {str(e)[:200]}')

        elif action == 'add':
            if not symbol or amount is None:
                return await ctx.send('❌ Format: `k!portfolio add <symbol> <amount>`')
            if uid not in self.portfolios:
                self.portfolios[uid] = {}
            self.portfolios[uid][symbol.lower()] = amount
            await ctx.send(f'✅ Ditambahkan: **{amount} {symbol.upper()}** ke portfolio lu!')

        elif action == 'remove':
            if not symbol:
                return await ctx.send('❌ Format: `k!portfolio remove <symbol>`')
            if uid in self.portfolios and symbol.lower() in self.portfolios[uid]:
                del self.portfolios[uid][symbol.lower()]
                await ctx.send(f'✅ **{symbol.upper()}** dihapus dari portfolio!')
            else:
                await ctx.send(f'❌ **{symbol.upper()}** gak ada di portfolio!')

        elif action == 'clear':
            self.portfolios[uid] = {}
            await ctx.send('✅ Portfolio dibersihkan!')

    @commands.hybrid_command(name='market', aliases=['mk'])
    @commands.cooldown(1, 15, commands.BucketType.user)
    async def market(self, ctx):
        """🌍 Overview pasar crypto global"""
        await ctx.defer()
        try:
            url = 'https://api.coingecko.com/api/v3/global'
            async with self.bot.session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as r:
                data = await r.json()
                g = data.get('data', {})
                embed = discord.Embed(
                    title='🌍 Global Crypto Market',
                    color=discord.Color.purple(),
                    timestamp=datetime.now(timezone.utc)
                )
                mcap = g.get('total_market_cap', {}).get('usd', 0)
                vol = g.get('total_volume', {}).get('usd', 0)
                btc_dom = g.get('market_cap_percentage', {}).get('btc', 0)
                eth_dom = g.get('market_cap_percentage', {}).get('eth', 0)
                embed.add_field(name='🏦 Total Market Cap', value=f'${mcap:,.0f}', inline=True)
                embed.add_field(name='📊 24h Volume', value=f'${vol:,.0f}', inline=True)
                embed.add_field(name='🪙 Active Cryptos', value=f"{g.get('active_cryptocurrencies', '?')}", inline=True)
                embed.add_field(name='🔶 BTC Dominance', value=f'{btc_dom:.1f}%', inline=True)
                embed.add_field(name='🔷 ETH Dominance', value=f'{eth_dom:.1f}%', inline=True)
                embed.add_field(name='📈 Markets', value=f"{g.get('markets', '?')}", inline=True)
                embed.set_footer(text='Data from CoinGecko')
                await ctx.send(embed=embed)
        except Exception as e:
            await ctx.send(f'❌ Error: {str(e)[:200]}')

    @commands.hybrid_command(name='convert', aliases=['cv'])
    @commands.cooldown(1, 5, commands.BucketType.user)
    async def convert(self, ctx, amount: float, from_coin: str, to_coin: str = 'usd'):
        """💱 Convert crypto. Contoh: k!convert 1 bitcoin usd"""
        await ctx.defer()
        url = 'https://api.coingecko.com/api/v3/simple/price'
        if to_coin.lower() == 'usd':
            params = {'ids': from_coin.lower(), 'vs_currencies': 'usd'}
        else:
            params = {'ids': f'{from_coin.lower()},{to_coin.lower()}', 'vs_currencies': 'usd'}
        try:
            async with self.bot.session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=10)) as r:
                data = await r.json()
                from_price = data.get(from_coin.lower(), {}).get('usd', 0)
                if to_coin.lower() == 'usd':
                    result = amount * from_price
                    await ctx.send(f'💱 **{amount} {from_coin.upper()}** = **${result:,.2f} USD**')
                else:
                    to_price = data.get(to_coin.lower(), {}).get('usd', 0)
                    if to_price == 0:
                        return await ctx.send(f'❌ Coin **{to_coin}** gak ditemukan!')
                    result = (amount * from_price) / to_price
                    await ctx.send(f'💱 **{amount} {from_coin.upper()}** = **{result:,.6f} {to_coin.upper()}**')
        except Exception as e:
            await ctx.send(f'❌ Error: {str(e)[:200]}')

    @commands.hybrid_command(name='top', aliases=['top10'])
    @commands.cooldown(1, 15, commands.BucketType.user)
    async def top(self, ctx, category: str = 'gainers'):
        """🏆 Top 10 crypto. k!top gainers / k!top losers / k!top volume"""
        await ctx.defer()
        try:
            url = 'https://api.coingecko.com/api/v3/coins/markets'
            if category == 'gainers':
                params = {'vs_currency': 'usd', 'order': 'price_change_percentage_24h_desc', 'per_page': 10, 'page': 1}
            elif category == 'losers':
                params = {'vs_currency': 'usd', 'order': 'price_change_percentage_24h_asc', 'per_page': 10, 'page': 1}
            elif category == 'volume':
                params = {'vs_currency': 'usd', 'order': 'volume_desc', 'per_page': 10, 'page': 1}
            else:
                params = {'vs_currency': 'usd', 'order': 'market_cap_desc', 'per_page': 10, 'page': 1}

            async with self.bot.session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=10)) as r:
                data = await r.json()
                title_map = {'gainers': '🏆 Top 10 Gainers (24h)', 'losers': '📉 Top 10 Losers (24h)', 'volume': '📊 Top 10 Volume'}
                embed = discord.Embed(
                    title=title_map.get(category, '🏆 Top 10 Crypto'),
                    color=discord.Color.gold(),
                    timestamp=datetime.now(timezone.utc)
                )
                for i, coin in enumerate(data):
                    name = coin.get('symbol', '?').upper()
                    change = coin.get('price_change_percentage_24h', 0) or 0
                    price = coin.get('current_price', 0)
                    emoji = '🟢' if change >= 0 else '🔴'
                    embed.add_field(
                        name=f'#{i+1} {name}',
                        value=f'${price:,.2f} {emoji} {change:+.2f}%',
                        inline=True
                    )
                embed.set_footer(text='Data from CoinGecko')
                await ctx.send(embed=embed)
        except Exception as e:
            await ctx.send(f'❌ Error: {str(e)[:200]}')

    @commands.hybrid_command(name='alert', alerts=['alerts'])
    async def alert(self, ctx, action: str = 'list', symbol: str = None, target: float = None):
        """🔔 Set price alert. k!alert add bitcoin 50000 / k!alert list"""
        uid = str(ctx.author.id)
        if action == 'add':
            if not symbol or target is None:
                return await ctx.send('❌ Format: `k!alert add <symbol> <price>`')
            if uid not in self.alerts:
                self.alerts[uid] = []
            self.alerts[uid].append({'symbol': symbol.lower(), 'target': target, 'above': True, 'below': True})
            await ctx.send(f'🔔 Alert diset: **{symbol.upper()}** pada **${target:,.2f}**')
        elif action == 'list':
            if uid not in self.alerts or not self.alerts[uid]:
                return await ctx.send('📭 Lu gak punya alert aktif!')
            embed = discord.Embed(title='🔔 Price Alerts', color=discord.Color.gold())
            for a in self.alerts[uid]:
                embed.add_field(name=a['symbol'].upper(), value=f'Target: ${a["target"]:,.2f}', inline=True)
            await ctx.send(embed=embed)
        elif action == 'remove':
            if uid in self.alerts:
                self.alerts[uid] = [a for a in self.alerts[uid] if a['symbol'] != symbol.lower()]
                await ctx.send(f'✅ Alert **{symbol.upper()}** dihapus!')
        elif action == 'clear':
            self.alerts[uid] = []
            await ctx.send('✅ Semua alert dibersihkan!')

    @tasks.loop(minutes=5)
    async def alert_check(self):
        if not self.alerts:
            return
        try:
            all_symbols = set()
            for uid_alerts in self.alerts.values():
                for alert in uid_alerts:
                    all_symbols.add(alert['symbol'])
            if not all_symbols:
                return
            ids = ','.join(all_symbols)
            url = 'https://api.coingecko.com/api/v3/simple/price'
            params = {'ids': ids, 'vs_currencies': 'usd'}
            async with self.bot.session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=10)) as r:
                prices = await r.json()
                for uid, alerts in list(self.alerts.items()):
                    for alert in list(alerts):
                        current = prices.get(alert['symbol'], {}).get('usd', 0)
                        triggered = False
                        if alert.get('above') and current >= alert['target']:
                            triggered = True
                        elif alert.get('below') and current <= alert['target']:
                            triggered = True
                        if triggered:
                            try:
                                user = await self.bot.fetch_user(int(uid))
                                if user:
                                    embed = discord.Embed(
                                        title='🔔 Price Alert Triggered!',
                                        description=f'**{alert["symbol"].upper()}** sekarang **${current:,.2f}**\nTarget: ${alert["target"]:,.2f}',
                                        color=discord.Color.gold()
                                    )
                                    await user.send(embed=embed)
                            except:
                                pass
                            alerts.remove(alert)
        except:
            pass

async def setup(bot):
    await bot.add_cog(Crypto(bot))
