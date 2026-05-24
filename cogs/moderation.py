"""
Moderation Module - Auto-mod, warn, ban, mute, kick, purge
"""
import discord
from discord.ext import commands
from datetime import datetime, timezone
import asyncio

class Moderation(commands.Cog):
    """🛡️ Moderation commands - warn, ban, mute, kick, purge"""

    def __init__(self, bot):
        self.bot = bot
        self.warns = {}  # guild_id -> {user_id: [reasons]}
        self.muted_users = {}  # guild_id -> {user_id: unmute_time}

    def _get_warns(self, guild_id, user_id):
        gid = str(guild_id)
        uid = str(user_id)
        if gid not in self.warns:
            self.warns[gid] = {}
        if uid not in self.warns[gid]:
            self.warns[gid][uid] = []
        return self.warns[gid][uid]

    @commands.hybrid_command(name='warn')
    @commands.has_permissions(moderate_members=True)
    async def warn(self, ctx, member: discord.Member, *, reason: str = 'No reason given'):
        """⚠️ Warn user. k!warn @user "Spam" """
        if member.top_role >= ctx.author.top_role:
            return await ctx.send('❌ Lu gak bisa warn orang yang role-nya sama/lebih tinggi!')
        warns = self._get_warns(ctx.guild.id, member.id)
        warns.append({'reason': reason, 'mod': str(ctx.author.id), 'time': datetime.now(timezone.utc).isoformat()})
        embed = discord.Embed(
            title='⚠️ User Warned',
            description=f'**{member._display_name}** telah di-warn!',
            color=discord.Color.orange(),
            timestamp=datetime.now(timezone.utc)
        )
        embed.add_field(name='📝 Reason', value=reason, inline=True)
        embed.add_field(name='👮 Moderator', value=ctx.author.mention, inline=True)
        embed.add_field(name='📊 Total Warns', value=str(len(warns)), inline=True)
        await ctx.send(embed=embed)

        # DM the user
        try:
            await member.send(f'⚠️ Lu di-warn di **{ctx.guild.name}**\nReason: **{reason}**\nModerator: {ctx.author.display_name}')
        except:
            pass

    @commands.hybrid_command(name='warns')
    @commands.has_permissions(moderate_members=True)
    async def warns(self, ctx, member: discord.Member):
        """📊 Lihat warns user. k!warns @user """
        warns = self._get_warns(ctx.guild.id, member.id)
        if not warns:
            return await ctx.send(f'✅ **{member.display_name}** gak punya warns!')

        embed = discord.Embed(
            title=f'📊 Warns - {member.display_name}',
            color=discord.Color.orange(),
            timestamp=datetime.now(timezone.utc)
        )
        for i, w in enumerate(warns[-10:]):
            embed.add_field(
                name=f'⚠️ Warn #{i+1}',
                value=f'Reason: {w["reason"]}\nMod: <@{w["mod"]}>\nTime: {w["time"][:10]}',
                inline=False
            )
        embed.set_footer(text=f'Total: {len(warns)} warns')
        await ctx.send(embed=embed)

    @commands.hybrid_command(name='clearwarns', aliases=['unwarn'])
    @commands.has_permissions(moderate_members=True)
    async def clearwarns(self, ctx, member: discord.Member):
        """✅ Hapus semua warns user. k!clearwarns @user """
        gid = str(ctx.guild.id)
        uid = str(member.id)
        if gid in self.warns and uid in self.warns[gid]:
            self.warns[gid][uid] = []
            await ctx.send(f'✅ Semua warns **{member.display_name}** udah dihapus!')
        else:
            await ctx.send(f'✅ **{member.display_name}** gak punya warns!')

    @commands.hybrid_command(name='mute')
    @commands.has_permissions(moderate_members=True)
    async def mute(self, ctx, member: discord.Member, duration: str = '1h', *, reason: str = 'No reason'):
        """🔇 Mute user. k!mute @user 1h "Spam" """
        if member.top_role >= ctx.author.top_role:
            return await ctx.send('❌ Lu gak bisa mute orang yang role-nya sama/lebih tinggi!')

        # Parse duration
        seconds = self._parse_duration(duration)
        if seconds is None:
            return await ctx.send('❌ Format durasi salah! Contoh: `1h`, `30m`, `1d`')

        until = discord.utils.utcnow() + __import__('datetime').timedelta(seconds=seconds)
        try:
            await member.timeout(until, reason=reason)
            embed = discord.Embed(
                title='🔇 User Muted',
                description=f'**{member.mention}** di-mute!',
                color=discord.Color.red(),
                timestamp=datetime.now(timezone.utc)
            )
            embed.add_field(name='⏱️ Duration', value=duration, inline=True)
            embed.add_field(name='📝 Reason', value=reason, inline=True)
            embed.add_field(name='👮 Moderator', value=ctx.author.mention, inline=True)
            await ctx.send(embed=embed)
        except Exception as e:
            await ctx.send(f'❌ Error: {str(e)[:200]}')

    @commands.hybrid_command(name='unmute')
    @commands.has_permissions(moderate_members=True)
    async def unmute(self, ctx, member: discord.Member):
        """🔊 Unmute user. k!unmute @user """
        try:
            await member.timeout(None)
            await ctx.send(f'🔊 **{member.mention}** di-unmute!')
        except Exception as e:
            await ctx.send(f'❌ Error: {str(e)[:200]}')

    @commands.hybrid_command(name='kick')
    @commands.has_permissions(kick_members=True)
    async def kick(self, ctx, member: discord.Member, *, reason: str = 'No reason'):
        """👢 Kick user. k!kick @user "Reason" """
        if member.top_role >= ctx.author.top_role:
            return await ctx.send('❌ Lu gak bisa kick orang yang role-nya sama/lebih tinggi!')
        try:
            await member.send(f'👢 Lu di-kick dari **{ctx.guild.name}**\nReason: **{reason}**')
        except:
            pass
        await member.kick(reason=reason)
        await ctx.send(f'👢 **{member.display_name}** di-kick! Reason: {reason}')

    @commands.hybrid_command(name='ban')
    @commands.has_permissions(ban_members=True)
    async def ban(self, ctx, member: discord.Member, *, reason: str = 'No reason'):
        """🔨 Ban user. k!ban @user "Reason" """
        if member.top_role >= ctx.author.top_role:
            return await ctx.send('❌ Lu gak bisa ban orang yang role-nya sama/lebih tinggi!')
        try:
            await member.send(f'🔨 Lu di-ban dari **{ctx.guild.name}**\nReason: **{reason}**')
        except:
            pass
        await member.ban(reason=reason, delete_message_days=1)
        await ctx.send(f'🔨 **{member.display_name}** di-ban! Reason: {reason}')

    @commands.hybrid_command(name='unban')
    @commands.has_permissions(ban_members=True)
    async def unban(self, ctx, user_id: int):
        """✅ Unban user. k!unban 123456789 """
        try:
            user = await self.bot.fetch_user(user_id)
            await ctx.guild.unban(user)
            await ctx.send(f'✅ **{user}** di-unban!')
        except Exception as e:
            await ctx.send(f'❌ Error: {str(e)[:200]}')

    @commands.hybrid_command(name='purge', aliases=['clear', 'delete'])
    @commands.has_permissions(manage_messages=True)
    async def purge(self, ctx, amount: int = 10):
        """🗑️ Hapus pesan. k!purge 50 """
        if amount < 1 or amount > 100:
            return await ctx.send('❌ Jumlah harus 1-100!')
        deleted = await ctx.channel.purge(limit=amount + 1)
        msg = await ctx.send(f'🗑️ **{len(deleted)-1}** pesan dihapus!')
        await asyncio.sleep(3)
        await msg.delete()

    @commands.hybrid_command(name='slowmode', aliases=['slow'])
    @commands.has_permissions(manage_channels=True)
    async def slowmode(self, ctx, seconds: int = 0):
        """🐌 Set slowmode. k!slowmode 5 """
        await ctx.channel.edit(slowmode_delay=min(seconds, 21600))
        if seconds > 0:
            await ctx.send(f'🐌 Slowmode diset ke **{seconds} detik**')
        else:
            await ctx.send('🐌 Slowmode dimatikan!')

    @commands.hybrid_command(name='lock')
    @commands.has_permissions(manage_channels=True)
    async def lock(self, ctx):
        """🔒 Lock channel. k!lock """
        await ctx.channel.set_permissions(ctx.guild.default_role, send_messages=False)
        await ctx.send(f'🔒 **{ctx.channel.mention}** di-lock!')

    @commands.hybrid_command(name='unlock')
    @commands.has_permissions(manage_channels=True)
    async def unlock(self, ctx):
        """🔓 Unlock channel. k!unlock """
        await ctx.channel.set_permissions(ctx.guild.default_role, send_messages=True)
        await ctx.send(f'🔓 **{ctx.channel.mention}** di-unlock!')

    @commands.hybrid_command(name='nuke')
    @commands.has_permissions(manage_channels=True)
    async def nuke(self, ctx):
        """💣 Clone channel (hapus semua pesan). k!nuke """
        await ctx.send('💣 Nuking channel in 3 seconds...')
        await asyncio.sleep(3)
        new_channel = await ctx.channel.clone(reason=f'Nuked by {ctx.author}')
        await ctx.channel.delete()
        await new_channel.send(f'💣 Channel nuked by {ctx.author.mention}!')

    @commands.hybrid_command(name='userinfo', aliases=['whois', 'ui'])
    async def userinfo(self, ctx, member: discord.Member = None):
        """ℹ️ Info user. k!userinfo @user """
        member = member or ctx.author
        embed = discord.Embed(
            title=f'ℹ️ {member.display_name}',
            color=member.color,
            timestamp=datetime.now(timezone.utc)
        )
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.add_field(name='🆔 ID', value=str(member.id), inline=True)
        embed.add_field(name='📛 Username', value=str(member), inline=True)
        embed.add_field(name='🤖 Bot', value='Yes' if member.bot else 'No', inline=True)
        embed.add_field(name='📅 Joined', value=member.joined_at.strftime('%Y-%m-%d') if member.joined_at else '?', inline=True)
        embed.add_field(name='📅 Created', value=member.created_at.strftime('%Y-%m-%d'), inline=True)
        embed.add_field(name='🎭 Roles', value=', '.join(r.mention for r in member.roles[1:][:10]) or 'None', inline=False)
        warns = self._get_warns(ctx.guild.id, member.id)
        embed.add_field(name='⚠️ Warns', value=str(len(warns)), inline=True)
        await ctx.send(embed=embed)

    @commands.hybrid_command(name='serverinfo', aliases=['si', 'guildinfo'])
    async def serverinfo(self, ctx):
        """ℹ️ Info server"""
        g = ctx.guild
        embed = discord.Embed(
            title=f'ℹ️ {g.name}',
            color=discord.Color.blue(),
            timestamp=datetime.now(timezone.utc)
        )
        if g.icon:
            embed.set_thumbnail(url=g.icon.url)
        embed.add_field(name='🆔 ID', value=str(g.id), inline=True)
        embed.add_field(name='👑 Owner', value=str(g.owner), inline=True)
        embed.add_field(name='👥 Members', value=str(g.member_count), inline=True)
        embed.add_field(name='💬 Channels', value=f'{len(g.text_channels)} text, {len(g.voice_channels)} voice', inline=True)
        embed.add_field(name='🎭 Roles', value=str(len(g.roles)), inline=True)
        embed.add_field(name='📅 Created', value=g.created_at.strftime('%Y-%m-%d'), inline=True)
        embed.add_field(name='🚀 Boost Level', value=f'Level {g.premium_tier} ({g.premium_subscription_count} boosts)', inline=True)
        await ctx.send(embed=embed)

    def _parse_duration(self, s):
        units = {'s': 1, 'm': 60, 'h': 3600, 'd': 86400, 'w': 604800}
        try:
            num = int(s[:-1])
            unit = s[-1].lower()
            return num * units.get(unit, 0)
        except:
            return None

async def setup(bot):
    await bot.add_cog(Moderation(bot))
