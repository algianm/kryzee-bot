"""
Utility Module - AFK, snipe, avatar, emoji, invite, ping, uptime
"""
import discord
from discord.ext import commands
from datetime import datetime, timezone
import time

class Utility(commands.Cog):
    """🔧 Utility commands - AFK, snipe, avatar, emoji, invite"""

    def __init__(self, bot):
        self.bot = bot
        self.afk_users = {}  # user_id -> {reason, time}
        self.snipe_messages = {}  # channel_id -> {content, author, time}
        self.edit_snipe = {}

    @commands.Cog.listener()
    async def on_message_delete(self, message):
        if message.author.bot:
            return
        self.snipe_messages[message.channel.id] = {
            'content': message.content,
            'author': message.author,
            'time': datetime.now(timezone.utc),
            'attachments': [a.url for a in message.attachments]
        }

    @commands.Cog.listener()
    async def on_message_edit(self, before, after):
        if before.author.bot:
            return
        self.edit_snipe[before.channel.id] = {
            'before': before.content,
            'after': after.content,
            'author': before.author,
            'time': datetime.now(timezone.utc)
        }

    @commands.Cog.listener()
    async def on_message(self, message):
        if message.author.bot:
            return
        # Check AFK
        uid = message.author.id
        if uid in self.afk_users:
            del self.afk_users[uid]
            await message.channel.send(f'👋 Welcome back **{message.author.display_name}**! AFK-nya udah dihapus.')

        # Check if mentioning AFK user
        for member in message.mentions:
            if member.id in self.afk_users:
                afk = self.afk_users[member.id]
                await message.channel.send(f'💤 **{member.display_name}** lagi AFK: {afk["reason"]} (sejak {afk["time"].strftime("%H:%M")})')

    # ─── AFK ─────────────────────────────────────────
    @commands.hybrid_command(name='afk')
    async def afk(self, ctx, *, reason: str = 'AFK'):
        """💤 Set AFK status. k!afk "Makan dulu" """
        self.afk_users[ctx.author.id] = {
            'reason': reason,
            'time': datetime.now(timezone.utc)
        }
        await ctx.send(f'💤 **{ctx.author.display_name}** sekarang AFK: {reason}')

    # ─── Snipe ───────────────────────────────────────
    @commands.hybrid_command(name='snipe')
    async def snipe(self, ctx):
        """🔫 Snipe pesan yang dihapus"""
        if ctx.channel.id not in self.snipe_messages:
            return await ctx.send('❌ Gak ada pesan yang bisa di-snipe!')
        s = self.snipe_messages[ctx.channel.id]
        embed = discord.Embed(
            description=s['content'] or '*No text content*',
            color=discord.Color.red(),
            timestamp=s['time']
        )
        embed.set_author(name=s['author'].display_name, icon_url=s['author'].display_avatar.url)
        if s.get('attachments'):
            embed.set_image(url=s['attachments'][0])
        embed.set_footer(text=f'Deleted')
        await ctx.send(embed=embed)

    @commands.hybrid_command(name='editsnipe', aliases=['esnipe'])
    async def editsnipe(self, ctx):
        """🔫 Snipe pesan yang di-edit"""
        if ctx.channel.id not in self.edit_snipe:
            return await ctx.send('❌ Gak ada edit yang bisa di-snipe!')
        s = self.edit_snipe[ctx.channel.id]
        embed = discord.Embed(
            color=discord.Color.orange(),
            timestamp=s['time']
        )
        embed.set_author(name=s['author'].display_name, icon_url=s['author'].display_avatar.url)
        embed.add_field(name='Before', value=s['before'][:1024] or '*Empty*', inline=False)
        embed.add_field(name='After', value=s['after'][:1024] or '*Empty*', inline=False)
        await ctx.send(embed=embed)

    # ─── Avatar ──────────────────────────────────────
    @commands.hybrid_command(name='avatar', aliases=['av', 'pfp'])
    async def avatar(self, ctx, member: discord.Member = None):
        """🖼️ Lihat avatar. k!avatar @user """
        member = member or ctx.author
        embed = discord.Embed(
            title=f'🖼️ {member.display_name}\'s Avatar',
            color=member.color
        )
        embed.set_image(url=member.display_avatar.url)
        await ctx.send(embed=embed)

    # ─── Server Banner ───────────────────────────────
    @commands.hybrid_command(name='serverbanner', aliases=['sb'])
    async def serverbanner(self, ctx):
        """🖼️ Lihat server banner"""
        if ctx.guild.banner:
            embed = discord.Embed(title=f'🖼️ {ctx.guild.name} Banner')
            embed.set_image(url=ctx.guild.banner.url)
            await ctx.send(embed=embed)
        else:
            await ctx.send('❌ Server gak punya banner!')

    @commands.hybrid_command(name='servericon', aliases=['sicon', 'icon'])
    async def servericon(self, ctx):
        """🖼️ Lihat server icon"""
        if ctx.guild.icon:
            embed = discord.Embed(title=f'🖼️ {ctx.guild.name} Icon')
            embed.set_image(url=ctx.guild.icon.url)
            await ctx.send(embed=embed)
        else:
            await ctx.send('❌ Server gak punya icon!')

    # ─── Emoji ───────────────────────────────────────
    @commands.hybrid_command(name='emoji', aliases=['e', 'enlarge'])
    async def emoji(self, ctx, emoji: discord.Emoji):
        """🔍 Perbesar emoji. k!emoji :emoji: """
        embed = discord.Embed(title=f'🔍 {emoji.name}')
        embed.set_image(url=emoji.url)
        await ctx.send(embed=embed)

    @commands.hybrid_command(name='stealemoji', aliases=['addemoji'])
    @commands.has_permissions(manage_emojis=True)
    async def stealemoji(self, ctx, emoji: discord.Emoji, name: str = None):
        """😎 Steal emoji dari server lain. k!stealemoji :emoji: name """
        try:
            async with self.bot.session.get(emoji.url) as r:
                data = await r.read()
            new_emoji = await ctx.guild.create_custom_emoji(name=name or emoji.name, image=data)
            await ctx.send(f'✅ Emoji ditambahkan: {new_emoji}')
        except Exception as e:
            await ctx.send(f'❌ Error: {str(e)[:200]}')

    # ─── Invite ──────────────────────────────────────
    @commands.hybrid_command(name='invite', aliases=['inv'])
    async def invite(self, ctx):
        """🔗 Link invite bot"""
        url = discord.utils.oauth_url(
            self.bot.user.id,
            permissions=discord.Permissions(permissions=8),
            scopes=('bot', 'applications.commands')
        )
        embed = discord.Embed(
            title='🔗 Invite KRYZEE Bot',
            description=f'[Klik di sini buat invite]({url})',
            color=discord.Color.blue()
        )
        await ctx.send(embed=embed)

    # ─── Ping ────────────────────────────────────────
    @commands.hybrid_command(name='ping')
    async def ping(self, ctx):
        """🏓 Cek ping bot"""
        start = time.time()
        msg = await ctx.send('🏓 Pong!')
        end = time.time()
        latency = (end - start) * 1000
        ws_latency = self.bot.latency * 1000
        embed = discord.Embed(title='🏓 Pong!', color=discord.Color.green())
        embed.add_field(name='📡 API Latency', value=f'{latency:.0f}ms', inline=True)
        embed.add_field(name='🌐 WebSocket', value=f'{ws_latency:.0f}ms', inline=True)
        await msg.edit(content=None, embed=embed)

    # ─── Uptime ──────────────────────────────────────
    @commands.hybrid_command(name='uptime')
    async def uptime(self, ctx):
        """⏱️ Cek uptime bot"""
        delta = datetime.now(timezone.utc) - self.bot.start_time
        hours, remainder = divmod(int(delta.total_seconds()), 3600)
        minutes, seconds = divmod(remainder, 60)
        days, hours = divmod(hours, 24)
        embed = discord.Embed(
            title='⏱️ Uptime',
            description=f'**{days}d {hours}h {minutes}m {seconds}s**',
            color=discord.Color.green()
        )
        await ctx.send(embed=embed)

    # ─── Bot Info ────────────────────────────────────
    @commands.hybrid_command(name='botinfo', aliases=['about', 'info'])
    async def botinfo(self, ctx):
        """ℹ️ Info bot"""
        embed = discord.Embed(
            title='🤖 KRYZEE Bot',
            description='Crypto Gaming Hub Discord Bot',
            color=discord.Color.blue()
        )
        embed.add_field(name='📊 Servers', value=str(len(self.bot.guilds)), inline=True)
        embed.add_field(name='👥 Users', value=str(sum(g.member_count for g in self.bot.guilds)), inline=True)
        embed.add_field(name='📝 Commands', value='50+', inline=True)
        embed.add_field(name='💰 Crypto', value='Price, Chart, Gas, Portfolio, Alerts', inline=False)
        embed.add_field(name='🎮 Gaming', value='Mabar, Tournament, Stats, Leaderboard', inline=False)
        embed.add_field(name='🪙 Airdrop', value='Tracker, Alerts, Legit Check', inline=False)
        embed.add_field(name='🛡️ Moderation', value='Warn, Ban, Mute, Purge, Lock', inline=False)
        embed.add_field(name='🎉 Fun', value='8Ball, Dice, Poll, Meme, Joke, RPS', inline=False)
        embed.set_footer(text='Made with ❤️ for Crypto Gaming Hub')
        await ctx.send(embed=embed)

    # ─── Link Shortcut ───────────────────────────────
    @commands.hybrid_command(name='links', aliases=['link', 'social'])
    async def links(self, ctx):
        """🔗 Useful links"""
        embed = discord.Embed(
            title='🔗 Useful Links',
            color=discord.Color.blue()
        )
        embed.add_field(
            name='💰 Crypto',
            value=(
                '• [CoinGecko](https://www.coingecko.com)\n'
                '• [CoinMarketCap](https://coinmarketcap.com)\n'
                '• [DeFiLlama](https://defillama.com)\n'
                '• [Etherscan](https://etherscan.io)\n'
                '• [Revoke.cash](https://revoke.cash)'
            ),
            inline=False
        )
        embed.add_field(
            name='🪙 Airdrop',
            value=(
                '• [AirdropAlert](https://airdropalert.com)\n'
                '• [Airdrops.io](https://airdrops.io)\n'
                '• [CoinMarketCap Airdrop](https://coinmarketcap.com/airdrop/)'
            ),
            inline=False
        )
        embed.add_field(
            name='🎮 Gaming',
            value=(
                '• [Steam](https://store.steampowered.com)\n'
                '• [Epic Games](https://store.epicgames.com)\n'
                '• [GG.deals](https://gg.deals)'
            ),
            inline=False
        )
        await ctx.send(embed=embed)

async def setup(bot):
    await bot.add_cog(Utility(bot))
