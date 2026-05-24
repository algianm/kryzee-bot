"""
Reaction Roles & Role Management Module
Pick roles, auto-assign, role config
"""
import discord
from discord.ext import commands
from datetime import datetime, timezone
import json
import os

class ReactionRoles(commands.Cog):
    """🎭 Reaction roles & role management"""

    def __init__(self, bot):
        self.bot = bot
        self.reaction_roles = {}  # message_id -> {emoji: role_id}
        self.role_messages = {}  # guild_id -> {channel_id: message_id}
        self._load_data()

    def _load_data(self):
        try:
            with open('data/reaction_roles.json', 'r') as f:
                data = json.load(f)
                self.reaction_roles = {int(k): {str(ek): int(ev) for ek, ev in v.items()} for k, v in data.get('reaction_roles', {}).items()}
                self.welcome_channel = data.get('welcome_channel')
                self.auto_role = data.get('auto_role')
        except:
            self.reaction_roles = {}
            self.welcome_channel = None
            self.auto_role = None

    def _save_data(self):
        os.makedirs('data', exist_ok=True)
        data = {
            'reaction_roles': {str(k): v for k, v in self.reaction_roles.items()}
        }
        with open('data/reaction_roles.json', 'w') as f:
            json.dump(data, f, indent=2)

    # ─── Reaction Role Setup ─────────────────────────
    @commands.hybrid_command(name='reactionrole', aliases=['rr', 'rolereact'])
    @commands.has_permissions(manage_roles=True)
    async def reactionrole(self, ctx, channel: discord.TextChannel, message_id: int, emoji: str, role: discord.Role):
        """🎭 Setup reaction role. k!reactionrole #roles 123456789 🎮 @Gamer """
        try:
            msg = await channel.fetch_message(message_id)
            await msg.add_reaction(emoji)
            if message_id not in self.reaction_roles:
                self.reaction_roles[message_id] = {}
            self.reaction_roles[message_id][emoji] = role.id
            self._save_data()
            await ctx.send(f'✅ Reaction role diset: {emoji} → {role.mention} di {channel.mention}')
        except Exception as e:
            await ctx.send(f'❌ Error: {str(e)[:200]}')

    @commands.hybrid_command(name='reactionrolemenu', aliases=['rrmenu', 'rolemenu'])
    @commands.has_permissions(manage_roles=True)
    async def reactionrolemenu(self, ctx, channel: discord.TextChannel = None, *, roles_text: str):
        """🎭 Buat menu reaction role. k!rolemenu #roles "🎮 Gamer,💰 Crypto,🎵 Music" """
        channel = channel or ctx.channel

        # Parse roles: "🎮 @Gamer,💰 @Crypto,🎵 @Music"
        entries = [e.strip() for e in roles_text.split(',')]
        embed = discord.Embed(
            title='🎭 Pick Your Roles!',
            description='React di bawah untuk mendapatkan role yang kamu mau!\n\n',
            color=discord.Color.blue(),
            timestamp=datetime.now(timezone.utc)
        )

        role_map = {}
        desc_parts = []
        for entry in entries:
            parts = entry.split(maxsplit=1)
            if len(parts) == 2:
                emoji = parts[0]
                role_name = parts[1].lstrip('@')
                role = discord.utils.get(ctx.guild.roles, name=role_name)
                if role:
                    role_map[emoji] = role
                    desc_parts.append(f'{emoji} → {role.mention}')

        embed.description += '\n'.join(desc_parts)
        embed.set_footer(text='React untuk ambil role, un-react untuk hapus role')

        msg = await channel.send(embed=embed)
        for emoji in role_map:
            await msg.add_reaction(emoji)

        # Save
        self.reaction_roles[msg.id] = {e: r.id for e, r in role_map.items()}
        self._save_data()

        await ctx.send(f'✅ Role menu dibuat di {channel.mention}!')

    # ─── Reaction Role Events ────────────────────────
    @commands.Cog.listener()
    async def on_raw_reaction_add(self, payload):
        if payload.user_id == self.bot.user.id:
            return
        msg_id = payload.message_id
        if msg_id in self.reaction_roles:
            emoji = str(payload.emoji)
            if emoji in self.reaction_roles[msg_id]:
                guild = self.bot.get_guild(payload.guild_id)
                if guild:
                    role = guild.get_role(self.reaction_roles[msg_id][emoji])
                    member = guild.get_member(payload.user_id)
                    if role and member:
                        try:
                            await member.add_roles(role, reason='Reaction role')
                        except:
                            pass

    @commands.Cog.listener()
    async def on_raw_reaction_remove(self, payload):
        if payload.user_id == self.bot.user.id:
            return
        msg_id = payload.message_id
        if msg_id in self.reaction_roles:
            emoji = str(payload.emoji)
            if emoji in self.reaction_roles[msg_id]:
                guild = self.bot.get_guild(payload.guild_id)
                if guild:
                    role = guild.get_role(self.reaction_roles[msg_id][emoji])
                    member = guild.get_member(payload.user_id)
                    if role and member:
                        try:
                            await member.remove_roles(role, reason='Reaction role')
                        except:
                            pass

    # ─── Role Management ─────────────────────────────
    @commands.hybrid_command(name='giverole', aliases=['addrole', 'ar'])
    @commands.has_permissions(manage_roles=True)
    async def giverole(self, ctx, member: discord.Member, role: discord.Role):
        """🎭 Kasih role ke user. k!giverole @user @Gamer """
        if role >= ctx.author.top_role:
            return await ctx.send('❌ Lu gak bisa kasih role yang lebih tinggi dari role lu!')
        await member.add_roles(role)
        await ctx.send(f'✅ {role.mention} diberikan ke {member.mention}!')

    @commands.hybrid_command(name='removerole', aliases=['rmrole', 'rr_role'])
    @commands.has_permissions(manage_roles=True)
    async def removerole(self, ctx, member: discord.Member, role: discord.Role):
        """🎭 Hapus role dari user. k!removerole @user @Gamer """
        if role >= ctx.author.top_role:
            return await ctx.send('❌ Lu gak bisa hapus role yang lebih tinggi dari role lu!')
        await member.remove_roles(role)
        await ctx.send(f'✅ {role.mention} dihapus dari {member.mention}!')

    @commands.hybrid_command(name='createrole', aliases=['cr'])
    @commands.has_permissions(manage_roles=True)
    async def createrole(self, ctx, name: str, color: str = None, hoist: bool = False):
        """🎨 Buat role baru. k!createrole "Pro Gamer" #ff0000 true """
        try:
            color_obj = discord.Color(int(color.replace('#', ''), 16)) if color else discord.Color.default()
        except:
            color_obj = discord.Color.default()
        role = await ctx.guild.create_role(name=name, color=color_obj, hoist=hoist)
        await ctx.send(f'✅ Role **{name}** dibuat! {role.mention}')

    @commands.hybrid_command(name='deleterole', aliases=['delrole', 'dr'])
    @commands.has_permissions(manage_roles=True)
    async def deleterole(self, ctx, role: discord.Role):
        """🗑️ Hapus role. k!deleterole @RoleName """
        name = role.name
        await role.delete()
        await ctx.send(f'✅ Role **{name}** dihapus!')

    @commands.hybrid_command(name='roleinfo')
    async def roleinfo(self, ctx, role: discord.Role):
        """ℹ️ Info role"""
        embed = discord.Embed(
            title=f'ℹ️ Role: {role.name}',
            color=role.color,
            timestamp=datetime.now(timezone.utc)
        )
        embed.add_field(name='🆔 ID', value=str(role.id), inline=True)
        embed.add_field(name='👥 Members', value=str(len(role.members)), inline=True)
        embed.add_field(name='🎨 Color', value=str(role.color), inline=True)
        embed.add_field(name='📅 Created', value=role.created_at.strftime('%Y-%m-%d'), inline=True)
        embed.add_field(name='📌 Hoist', value='Yes' if role.hoist else 'No', inline=True)
        embed.add_field(name='🔗 Mentionable', value='Yes' if role.mentionable else 'No', inline=True)
        await ctx.send(embed=embed)

    @commands.hybrid_command(name='roles', aliases=['listroles'])
    async def listroles(self, ctx):
        """📋 List semua role di server"""
        roles = [r for r in ctx.guild.roles if r.name != '@everyone']
        roles.reverse()
        embed = discord.Embed(
            title=f'📋 {ctx.guild.name} Roles ({len(roles)})',
            color=discord.Color.blue()
        )
        role_list = '\n'.join(f'{r.mention} ({len(r.members)} members)' for r in roles[:25])
        embed.description = role_list
        await ctx.send(embed=embed)

    @commands.hybrid_command(name='inrole')
    async def inrole(self, ctx, role: discord.Role):
        """👥 List user yang punya role tertentu"""
        members = role.members
        if not members:
            return await ctx.send(f'❌ Gak ada yang punya role {role.mention}!')
        embed = discord.Embed(
            title=f'👥 Members with {role.name} ({len(members)})',
            color=role.color()
        )
        names = ', '.join(m.display_name for m in members[:30])
        embed.description = names
        if len(members) > 30:
            embed.set_footer(text=f'...dan {len(members)-30} lainnya')
        await ctx.send(embed=embed)

    # ─── Self Role (anyone can use) ──────────────────
    @commands.hybrid_command(name='iam')
    async def iam(self, ctx, *, role_name: str):
        """🎭 Ambil role sendiri. k!iam Gamer """
        # Find role (case insensitive)
        role = discord.utils.find(lambda r: r.name.lower() == role_name.lower(), ctx.guild.roles)
        if not role:
            # Try partial match
            matches = [r for r in ctx.guild.roles if role_name.lower() in r.name.lower() and r.name != '@everyone']
            if len(matches) == 1:
                role = matches[0]
            elif len(matches) > 1:
                names = ', '.join(r.name for r in matches[:10])
                return await ctx.send(f'❌ Banyak cocok: {names}. Ketik yang lebih spesifik!')
            else:
                return await ctx.send(f'❌ Role **{role_name}** gak ditemukan!')

        # Check if role is assignable (below bot's top role)
        if role >= ctx.guild.me.top_role:
            return await ctx.send('❌ Role itu terlalu tinggi, gak bisa di-assign!')

        if role in ctx.author.roles:
            return await ctx.send(f'❌ Lu udah punya role **{role.name}**!')

        await ctx.author.add_roles(role, reason='Self-assign')
        await ctx.send(f'✅ {ctx.author.mention} sekarang punya role **{role.name}**!')

    @commands.hybrid_command(name='iamnot')
    async def iamnot(self, ctx, *, role_name: str):
        """🎭 Lepas role sendiri. k!iamnot Gamer """
        role = discord.utils.find(lambda r: r.name.lower() == role_name.lower(), ctx.guild.roles)
        if not role:
            matches = [r for r in ctx.guild.roles if role_name.lower() in r.name.lower() and r.name != '@everyone']
            if len(matches) == 1:
                role = matches[0]
            else:
                return await ctx.send(f'❌ Role **{role_name}** gak ditemukan!')

        if role not in ctx.author.roles:
            return await ctx.send(f'❌ Lu gak punya role **{role.name}**!')

        await ctx.author.remove_roles(role, reason='Self-remove')
        await ctx.send(f'✅ {ctx.author.mention} udah lepas role **{role.name}**!')

async def setup(bot):
    await bot.add_cog(ReactionRoles(bot))
