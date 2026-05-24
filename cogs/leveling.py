"""
Leveling Module - XP, levels, rank, leaderboard
"""
import discord
from discord.ext import commands
import random
from datetime import datetime, timezone

class Leveling(commands.Cog):
    """📈 Leveling system - XP, levels, rank, leaderboard"""

    def __init__(self, bot):
        self.bot = bot
        self.xp_cooldown = {}  # user_id -> last_xp_time
        self.user_xp = {}  # user_id -> {xp, level, total_messages}
        self.xp_per_message = (15, 25)  # min, max
        self.xp_cooldown_seconds = 60

    def _get_user(self, user_id):
        uid = str(user_id)
        if uid not in self.user_xp:
            self.user_xp[uid] = {'xp': 0, 'level': 0, 'total_messages': 0}
        return self.user_xp[uid]

    def _xp_for_level(self, level):
        return 5 * (level ** 2) + 50 * level + 100

    @commands.Cog.listener()
    async def on_message(self, message):
        if message.author.bot or not message.guild:
            return

        uid = message.author.id
        now = datetime.now(timezone.utc).timestamp()

        # Cooldown
        if uid in self.xp_cooldown:
            if now - self.xp_cooldown[uid] < self.xp_cooldown_seconds:
                return
        self.xp_cooldown[uid] = now

        # Add XP
        user = self._get_user(uid)
        xp_gain = random.randint(*self.xp_per_message)
        user['xp'] += xp_gain
        user['total_messages'] += 1

        # Level up check
        leveled_up = False
        while user['xp'] >= self._xp_for_level(user['level']):
            user['xp'] -= self._xp_for_level(user['level'])
            user['level'] += 1
            leveled_up = True

        if leveled_up:
            embed = discord.Embed(
                title='🎉 Level Up!',
                description=f'{message.author.mention} naik ke level **{user["level"]}**!',
                color=discord.Color.gold()
            )
            try:
                await message.channel.send(embed=embed)
            except:
                pass

    @commands.hybrid_command(name='level', aliases=['lvl', 'xp', 'rank'])
    async def rank_cmd(self, ctx, member: discord.Member = None):
        """📊 Lihat rank lu. k!level / k!level @user """
        member = member or ctx.author
        user = self._get_user(member.id)
        xp_needed = self._xp_for_level(user['level'])
        xp_progress = user['xp']

        bar_len = 20
        filled = int((xp_progress / xp_needed) * bar_len) if xp_needed > 0 else 0
        bar = '█' * filled + '░' * (bar_len - filled)

        embed = discord.Embed(
            title=f'📊 {member.display_name}\'s Rank',
            color=member.color
        )
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.add_field(name='🏆 Level', value=str(user['level']), inline=True)
        embed.add_field(name='⭐ XP', value=f'{xp_progress}/{xp_needed}', inline=True)
        embed.add_field(name='💬 Messages', value=str(user['total_messages']), inline=True)
        embed.add_field(name='📈 Progress', value=f'[{bar}] {xp_progress/xp_needed*100:.0f}%' if xp_needed > 0 else '[██████████] 100%', inline=False)
        await ctx.send(embed=embed)

    @commands.hybrid_command(name='xpleaderboard', aliases=['xplb', 'xptop', 'richlist'])
    async def xpleaderboard(self, ctx):
        """🏆 Leaderboard XP server"""
        # Filter members in this guild
        guild_members = {m.id for m in ctx.guild.members}
        rankings = []
        for uid, data in self.user_xp.items():
            if int(uid) in guild_members:
                rankings.append((uid, data['level'], data['xp'], data['total_messages']))

        if not rankings:
            return await ctx.send('📭 Belum ada data leveling!')

        rankings.sort(key=lambda x: (x[1], x[2]), reverse=True)

        embed = discord.Embed(
            title='🏆 Server Leaderboard',
            color=discord.Color.gold(),
            timestamp=datetime.now(timezone.utc)
        )
        for i, (uid, level, xp, msgs) in enumerate(rankings[:10]):
            medal = ['🥇', '🥈', '🥉'][i] if i < 3 else f'#{i+1}'
            member = ctx.guild.get_member(int(uid))
            name = member.display_name if member else f'User {uid}'
            embed.add_field(
                name=f'{medal} {name}',
                value=f'Level {level} | {xp} XP | {msgs} msgs',
                inline=False
            )
        await ctx.send(embed=embed)

    @commands.hybrid_command(name='givexp')
    @commands.has_permissions(administrator=True)
    async def givexp(self, ctx, member: discord.Member, amount: int):
        """⭐ Give XP ke user. k!givexp @user 100 """
        user = self._get_user(member.id)
        user['xp'] += amount
        await ctx.send(f'✅ **{amount}** XP diberikan ke {member.mention}!')

    @commands.hybrid_command(name='resetxp')
    @commands.has_permissions(administrator=True)
    async def resetxp(self, ctx, member: discord.Member):
        """🔄 Reset XP user. k!resetxp @user """
        uid = str(member.id)
        if uid in self.user_xp:
            self.user_xp[uid] = {'xp': 0, 'level': 0, 'total_messages': 0}
        await ctx.send(f'✅ XP **{member.display_name}** di-reset!')

async def setup(bot):
    await bot.add_cog(Leveling(bot))
