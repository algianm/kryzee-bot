"""
Smart Auto Setup - Creates roles in correct order so positions are right
"""
import discord
from discord.ext import commands
import asyncio
import json
import os

class AutoSetup(commands.Cog):
    """🔧 Smart auto setup"""

    def __init__(self, bot):
        self.bot = bot
        self.setup_done_file = 'data/setup_done.json'

    def _is_setup_done(self, guild_id):
        try:
            with open(self.setup_done_file, 'r') as f:
                data = json.load(f)
                return str(guild_id) in data
        except:
            return False

    def _mark_setup_done(self, guild_id):
        os.makedirs('data', exist_ok=True)
        try:
            with open(self.setup_done_file, 'r') as f:
                data = json.load(f)
        except:
            data = {}
        data[str(guild_id)] = True
        with open(self.setup_done_file, 'w') as f:
            json.dump(data, f, indent=2)

    @commands.command(name='setup')
    @commands.has_permissions(administrator=True)
    async def manual_setup(self, ctx):
        """🔧 Manual setup - admin only. Resets ALL roles!"""
        await ctx.send("🔧 Starting full server setup... (this will reset all roles)")
        await self._full_setup(ctx.guild)
        await ctx.send("✅ Setup complete!")

    @commands.command(name='resetsetup')
    @commands.has_permissions(administrator=True)
    async def reset_setup(self, ctx):
        """🔄 Reset setup flag so it runs again on next restart"""
        os.makedirs('data', exist_ok=True)
        try:
            with open(self.setup_done_file, 'r') as f:
                data = json.load(f)
        except:
            data = {}
        data.pop(str(ctx.guild.id), None)
        with open(self.setup_done_file, 'w') as f:
            json.dump(data, f, indent=2)
        await ctx.send("✅ Setup flag reset! Restart bot to run setup again.")

    async def _full_setup(self, guild):
        """Complete server setup"""
        print(f"🔧 Starting smart setup for {guild.name}...")

        # Step 1: Delete ALL non-managed roles except @everyone
        print("  Step 1: Cleaning old roles...")
        for role in guild.roles:
            if role.name == '@everyone' or role.managed:
                continue
            try:
                await role.delete(reason="KRYZEE auto-setup: resetting roles")
                print(f"    Deleted: {role.name}")
                await asyncio.sleep(0.3)
            except Exception as e:
                print(f"    Failed to delete {role.name}: {e}")

        await asyncio.sleep(1)

        # Step 2: Create roles in BOTTOM-TO-TOP order
        # Discord assigns positions incrementally as roles are created
        # So creating in this order gives correct hierarchy
        print("  Step 2: Creating role hierarchy...")
        
        role_defs = [
            # (name, color_hex, hoist, mentionable, perms_flag)
            ("🆕 Newbie",         0x95A5A6, False, False, "none"),
            ("👤 Member",         0x3498DB, False, False, "none"),
            ("📢 Event Host",     0x00CED1, False, True,  "none"),
            ("🎵 DJ",             0xFF69B4, False, True,  "none"),
            ("🪙 Airdrop Hunter", 0x9932CC, True,  True,  "none"),
            ("🎮 Pro Gamer",      0x00BFFF, True,  True,  "none"),
            ("💰 Crypto Whale",   0xFFA500, True,  True,  "none"),
            ("💎 VIP",            0xE91E63, True,  True,  "none"),
            ("🔨 Moderator",      0xE67E22, True,  False, "mod"),
            ("🛡️ Admin",          0xFF4444, True,  False, "admin"),
            ("👑 Owner",          0xFFD700, True,  False, "admin"),
        ]

        created_roles = {}
        for name, color, hoist, mentionable, perm_type in role_defs:
            try:
                perms = discord.Permissions.none()
                if perm_type == "admin":
                    perms = discord.Permissions.all()
                elif perm_type == "mod":
                    perms = discord.Permissions(
                        manage_messages=True,
                        kick_members=True,
                        ban_members=True,
                        moderate_members=True,
                        manage_roles=True,
                        manage_channels=True,
                        view_audit_log=True,
                    )

                role = await guild.create_role(
                    name=name,
                    color=discord.Color(color),
                    hoist=hoist,
                    mentionable=mentionable,
                    permissions=perms,
                    reason="KRYZEE auto-setup"
                )
                created_roles[name] = role
                print(f"    ✅ {name} -> pos:{role.position}, color:#{color:06X}")
                await asyncio.sleep(0.5)
            except Exception as e:
                print(f"    ❌ {name}: {e}")

        # Step 3: Set @everyone permissions
        print("  Step 3: Setting @everyone permissions...")
        try:
            await guild.default_role.edit(
                permissions=discord.Permissions(
                    send_messages=True,
                    read_messages=True,
                    add_reactions=True,
                    connect=True,
                    speak=True,
                    use_application_commands=True,
                    read_message_history=True,
                    use_external_emojis=True,
                    change_nickname=True,
                ),
                reason="KRYZEE auto-setup: basic member perms"
            )
            print("    ✅ @everyone updated")
        except Exception as e:
            print(f"    ❌ @everyone: {e}")

        # Step 4: Set channel permissions
        print("  Step 4: Configuring channel permissions...")
        newbie_role = created_roles.get("🆕 Newbie")
        mod_role = created_roles.get("🔨 Moderator")
        
        if newbie_role:
            for channel in guild.text_channels:
                try:
                    await channel.set_permissions(newbie_role,
                        send_messages=True,
                        read_messages=True,
                        add_reactions=True,
                        read_message_history=True,
                    )
                    await asyncio.sleep(0.2)
                except:
                    pass
            print("    ✅ Newbie permissions set on all text channels")

        # Lock bot-logs to mods only
        if mod_role:
            for ch in guild.text_channels:
                if 'log' in ch.name.lower() or 'mod' in ch.name.lower():
                    try:
                        await ch.set_permissions(guild.default_role, read_messages=False)
                        await ch.set_permissions(mod_role, read_messages=True, send_messages=True)
                        print(f"    ✅ Locked {ch.name} to Moderator+")
                    except:
                        pass

        # Step 5: Create reaction role menu
        print("  Step 5: Setting up reaction roles...")
        roles_channel = None
        for ch in guild.text_channels:
            if 'role' in ch.name.lower():
                roles_channel = ch
                break

        if roles_channel:
            # Clear old messages
            try:
                async for msg in roles_channel.history(limit=10):
                    if msg.author == guild.me:
                        await msg.delete()
                        await asyncio.sleep(0.3)
            except:
                pass

            # Main role menu
            embed = discord.Embed(
                title='🎭 Pick Your Roles!',
                description=(
                    'React untuk dapat role! Un-react untuk lepas.\n\n'
                    '**💰 Crypto Whale** - 💰 Trading, holding, & discussing crypto\n'
                    '**🎮 Pro Gamer** - 🎮 Mobile, PC, atau Console gaming\n'
                    '**🪙 Airdrop Hunter** - 🪙 Farming & sharing airdrop info\n'
                    '**🎵 DJ** - 🎵 Muter musik di voice channel\n'
                    '**📢 Event Host** - 📢 Bikin & manage event server'
                ),
                color=discord.Color.blue()
            )
            embed.set_footer(text='✅ React = Ambil role | Un-react = Lepas role')
            if guild.icon:
                embed.set_thumbnail(url=guild.icon.url)

            role_map = {}
            try:
                msg = await roles_channel.send(embed=embed)
                for emoji, role_name in [
                    ('💰', '💰 Crypto Whale'),
                    ('🎮', '🎮 Pro Gamer'),
                    ('🪙', '🪙 Airdrop Hunter'),
                    ('🎵', '🎵 DJ'),
                    ('📢', '📢 Event Host'),
                ]:
                    role = created_roles.get(role_name)
                    if role:
                        await msg.add_reaction(emoji)
                        role_map[emoji] = role.id
                
                # Save
                os.makedirs('data', exist_ok=True)
                data = {'reaction_roles': {str(msg.id): role_map}}
                data['auto_role'] = created_roles.get("🆕 Newbie", {}).id if "🆕 Newbie" in created_roles else None
                with open('data/reaction_roles.json', 'w') as f:
                    json.dump(data, f, indent=2)
                
                print(f"    ✅ Reaction role menu: {msg.id}")
            except Exception as e:
                print(f"    ❌ Reaction role menu: {e}")

        # Step 6: Post welcome messages
        print("  Step 6: Posting welcome messages...")
        
        # Welcome
        ann_ch = None
        for ch in guild.text_channels:
            if 'announce' in ch.name.lower():
                ann_ch = ch
                break
        
        if ann_ch:
            try:
                welcome = discord.Embed(
                    title=f'🎉 Welcome to {guild.name}!',
                    description=(
                        'Selamat datang di komunitas crypto & gaming!\n\n'
                        '**📜 Rules** → Baca rules sebelum aktif\n'
                        '**🎭 Roles** → Ambil role sesuai minat\n'
                        '**👋 Intro** → Perkenalan diri\n\n'
                        '💰 **Crypto** • 🎮 **Gaming** • 🪙 **Airdrop**\n\n'
                        'Enjoy & have fun! 🚀'
                    ),
                    color=discord.Color.gold()
                )
                if guild.icon:
                    welcome.set_thumbnail(url=guild.icon.url)
                await ann_ch.send(embed=welcome)
                print("    ✅ Welcome posted")
            except:
                pass

        # Rules
        rules_ch = None
        for ch in guild.text_channels:
            if 'rule' in ch.name.lower():
                rules_ch = ch
                break
        
        if rules_ch:
            try:
                rules = discord.Embed(
                    title='📜 Server Rules',
                    description='Baca rules sebelum aktif di server:',
                    color=discord.Color.gold()
                )
                rules_text = [
                    '1️⃣ **Saling hormat** - No racism/toxic',
                    '2️⃣ **No spam** - Jangan flood chat',
                    '3️⃣ **No NSFW** - Konten 18+ dilarang',
                    '4️⃣ **No scam** - No phishing links',
                    '5️⃣ **DYOR** - Bukan financial advice',
                    '6️⃣ **No pump & dump**',
                    '7️⃣ **Channel yang tepat**',
                    '8️⃣ **Discord ToS**',
                    '9️⃣ **No self-promo**',
                    '🔟 **Have fun!** 🎉',
                ]
                rules.description += '\n\n' + '\n'.join(rules_text)
                rules.set_footer(text='Join = setuju dengan rules')
                await rules_ch.send(embed=rules)
                print("    ✅ Rules posted")
            except:
                pass

        # Intro
        intro_ch = None
        for ch in guild.text_channels:
            if 'intro' in ch.name.lower():
                intro_ch = ch
                break
        
        if intro_ch:
            try:
                intro = discord.Embed(
                    title='👋 Introductions',
                    description='Perkenalan diri kamu di sini!',
                    color=discord.Color.green()
                )
                intro.add_field(name='📋 Template', value=(
                    '**Nama:** \n**Umur:** \n**Dari:** \n'
                    '**Main game:** \n**Crypto favorit:** \n**Kenapa join:** '
                ), inline=False)
                await intro_ch.send(embed=intro)
                print("    ✅ Intro template posted")
            except:
                pass

        # Step 2.5: Fix role positions using batch API
        print("  Step 2.5: Setting role positions...")
        try:
            import aiohttp as aiohttp_lib
            token = os.getenv('BOT_TOKEN')
            headers = {"Authorization": f"Bot {token}", "Content-Type": "application/json"}
            
            async with aiohttp_lib.ClientSession() as session:
                async with session.get(
                    f"https://discord.com/api/v10/guilds/{guild.id}/roles",
                    headers=headers
                ) as resp:
                    all_roles = await resp.json()
                
                role_name_to_id = {}
                for r in all_roles:
                    role_name_to_id[r['name']] = int(r['id'])
                
                positions = []
                target_order = [
                    ("@everyone", 0),
                    ("🆕 Newbie", 1),
                    ("👤 Member", 2),
                    ("📢 Event Host", 3),
                    ("🎵 DJ", 4),
                    ("🪙 Airdrop Hunter", 5),
                    ("🎮 Pro Gamer", 6),
                    ("💰 Crypto Whale", 7),
                    ("💎 VIP", 8),
                    ("🔨 Moderator", 9),
                    ("🛡️ Admin", 10),
                    ("👑 Owner", 11),
                ]
                
                for name, pos in target_order:
                    rid = role_name_to_id.get(name)
                    if rid:
                        positions.append({"id": rid, "position": pos})
                
                async with session.patch(
                    f"https://discord.com/api/v10/guilds/{guild.id}/roles",
                    headers=headers,
                    json=positions
                ) as resp:
                    if resp.status == 200:
                        print("    ✅ Role positions set correctly")
                    else:
                        print(f"    ❌ Position update failed: {resp.status}")
        except Exception as e:
            print(f"    ❌ Position fix error: {e}")

        self._mark_setup_done(guild.id)
        print(f"\n🎉 Smart setup complete for {guild.name}!")

async def setup(bot):
    await bot.add_cog(AutoSetup(bot))
