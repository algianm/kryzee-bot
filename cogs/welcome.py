"""
Welcome Module - Auto-role, welcome messages, verification
"""
import discord
from discord.ext import commands
from datetime import datetime, timezone

class Welcome(commands.Cog):
    """👋 Welcome system - auto-role, welcome messages"""

    def __init__(self, bot):
        self.bot = bot
        self.welcome_channels = {}  # guild_id -> channel_id
        self.auto_roles = {}  # guild_id -> role_id

    @commands.Cog.listener()
    async def on_member_join(self, member):
        if member.bot:
            return

        # Auto role
        gid = member.guild.id
        if gid in self.auto_roles:
            role = member.guild.get_role(self.auto_roles[gid])
            if role:
                try:
                    await member.add_roles(role, reason='Auto role on join')
                except:
                    pass

        # Welcome message
        if gid in self.welcome_channels:
            channel = member.guild.get_channel(self.welcome_channels[gid])
            if channel:
                embed = discord.Embed(
                    title=f'👋 Welcome to {member.guild.name}!',
                    description=(
                        f'Halo {member.mention}! Selamat datang di server!\n\n'
                        '📜 Baca rules di <#rules-channel>\n'
                        '🎭 Ambil role di <#roles-channel>\n'
                        '👋 Perkenalan diri di <#intro-channel>\n\n'
                        'Selamat bergabung! 🎉'
                    ),
                    color=discord.Color.green(),
                    timestamp=datetime.now(timezone.utc)
                )
                embed.set_thumbnail(url=member.display_avatar.url)
                embed.set_footer(text=f'Member #{member.guild.member_count}')
                try:
                    await channel.send(embed=embed)
                except:
                    pass

        # Welcome DM
        try:
            embed = discord.Embed(
                title=f'👋 Welcome to {member.guild.name}!',
                description=(
                    f'Halo {member.display_name}!\n\n'
                    'Terima kasih sudah join server kita!\n'
                    'Jangan lupa baca rules dan perkenalan diri ya!\n\n'
                    '💰 Crypto • 🎮 Gaming • 🪙 Airdrop'
                ),
                color=discord.Color.blue()
            )
            await member.send(embed=embed)
        except:
            pass

    @commands.Cog.listener()
    async def on_member_remove(self, member):
        if member.bot:
            return
        gid = member.guild.id
        if gid in self.welcome_channels:
            channel = member.guild.get_channel(self.welcome_channels[gid])
            if channel:
                embed = discord.Embed(
                    description=f'👋 **{member.display_name}** telah meninggalkan server...',
                    color=discord.Color.red(),
                    timestamp=datetime.now(timezone.utc)
                )
                try:
                    await channel.send(embed=embed)
                except:
                    pass

    @commands.hybrid_command(name='setwelcome')
    @commands.has_permissions(manage_guild=True)
    async def setwelcome(self, ctx, channel: discord.TextChannel = None):
        """👋 Set welcome channel. k!setwelcome #welcome """
        channel = channel or ctx.channel
        self.welcome_channels[ctx.guild.id] = channel.id
        await ctx.send(f'✅ Welcome channel diset ke {channel.mention}!')

    @commands.hybrid_command(name='setrole')
    @commands.has_permissions(manage_guild=True)
    async def setrole(self, ctx, role: discord.Role = None):
        """🎭 Set auto-role untuk member baru. k!setrole @Member """
        if not role:
            return await ctx.send('❌ Format: `k!setrole @RoleName`')
        self.auto_roles[ctx.guild.id] = role.id
        await ctx.send(f'✅ Auto-role diset ke {role.mention}!')

    @commands.hybrid_command(name='welcome')
    async def welcome(self, ctx, member: discord.Member = None):
        """👋 Welcome manual. k!welcome @user """
        member = member or ctx.author
        embed = discord.Embed(
            title=f'👋 Welcome!',
            description=f'Selamat datang {member.mention} di **{ctx.guild.name}**!',
            color=discord.Color.green(),
            timestamp=datetime.now(timezone.utc)
        )
        embed.set_thumbnail(url=member.display_avatar.url)
        await ctx.send(embed=embed)

async def setup(bot):
    await bot.add_cog(Welcome(bot))
