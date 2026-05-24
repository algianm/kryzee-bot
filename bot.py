"""
KRYZEE Bot - Crypto Gaming Hub
Main bot file with core functionality
"""
import discord
from discord.ext import commands, tasks
import aiohttp
import json
import os
import asyncio
import random
import logging
from datetime import datetime, timezone
from dotenv import load_dotenv

load_dotenv()

# ─── Logging ───────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    handlers=[
        logging.FileHandler('kryzee.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger('KRYZEE')

# ─── Role-Based Category Access ─────────────────────────
# Only users with matching role can use commands in these categories
ROLE_ACCESS = {
    'Crypto': ['💰 CRYPTO HOLDER', '🪙 CRYPTO TRADER', '👑 Owner', '🛡️ Admin', '🔨 Moderator'],
    'Gaming': ['🎮 GAMER', '🕹️ PRO PLAYER', '👑 Owner', '🛡️ Admin', '🔨 Moderator'],
    'Signals': ['💰 CRYPTO HOLDER', '🪙 CRYPTO TRADER', '👑 Owner', '🛡️ Admin', '🔨 Moderator'],
    'Airdrop': ['💰 CRYPTO HOLDER', '🪙 CRYPTO TRADER', '👑 Owner', '🛡️ Admin', '🔨 Moderator'],
    'TwitterAlpha': ['💰 CRYPTO HOLDER', '🪙 CRYPTO TRADER', '👑 Owner', '🛡️ Admin', '🔨 Moderator'],
}

def check_role_access(category):
    """Decorator to restrict command access by role"""
    async def predicate(ctx):
        # Always allow Owner, Admin, Moderator
        user_roles = [r.name for r in ctx.author.roles]
        allowed = ROLE_ACCESS.get(category, [])
        
        # Check if user has any allowed role
        for role in user_roles:
            if role in allowed:
                return True
        
        # If no matching role, send error
        allowed_roles = ', '.join(ROLE_ACCESS.get(category, []))
        embed = discord.Embed(
            title='🔒 Akses Ditolak',
            description=f'Lu perlu punya salah satu role ini buat akses kategori **{category}**:\n\n{allowed_roles}',
            color=discord.Color.red()
        )
        embed.set_footer(text='Dapatkan role di #🎫-roles atau hubungi Admin')
        await ctx.send(embed=embed)
        return False
    
    return commands.check(predicate)
intents = discord.Intents.default()
intents.members = True
intents.message_content = True

class KRYZEE(commands.Bot):
    def __init__(self):
        super().__init__(
            command_prefix=commands.when_mentioned_or('k!', 'K!'),
            intents=intents,
            help_command=commands.DefaultHelpCommand(no_category='Other'),
            activity=discord.Activity(
                type=discord.ActivityType.watching,
                name='Crypto Gaming Hub | k!help'
            )
        )
        self.start_time = datetime.now(timezone.utc)
        self.session = None

    async def setup_hook(self):
        self.session = aiohttp.ClientSession()
        cogs = [
            'cogs.setup',
            'cogs.crypto',
            'cogs.signals',
            'cogs.twitter_alpha',
            'cogs.gaming',
            'cogs.moderation',
            'cogs.fun',
            'cogs.airdrop',
            'cogs.welcome',
            'cogs.utility',
            'cogs.leveling',
            'cogs.reactionroles',
        ]
        for cog in cogs:
            try:
                await self.load_extension(cog)
                logger.info(f'✅ Loaded {cog}')
            except Exception as e:
                logger.error(f'❌ Failed to load {cog}: {e}')

    async def on_ready(self):
        logger.info(f'🤖 {self.user} is online!')
        logger.info(f'📊 Serving {len(self.guilds)} guild(s), {sum(g.member_count for g in self.guilds)} members')

        # Trigger setup cog if not done yet
        setup_cog = self.get_cog('AutoSetup')
        if setup_cog:
            for guild in self.guilds:
                if not setup_cog._is_setup_done(guild.id):
                    logger.info(f'🔧 Auto-setup for {guild.name}...')
                    await setup_cog._full_setup(guild)

        if not self.status_update.is_running():
            self.status_update.start()

    async def on_command_error(self, ctx, error):
        if isinstance(error, commands.CommandNotFound):
            return
        elif isinstance(error, commands.MissingPermissions):
            await ctx.send(f'❌ Lu gak punya permission bro! Butuh: **{", ".join(error.missing_permissions)}**')
        elif isinstance(error, commands.MissingRequiredArgument):
            await ctx.send(f'❌ Argument kurang bro! Cek `k!help {ctx.command}`')
        elif isinstance(error, commands.CommandOnCooldown):
            await ctx.send(f'⏳ Cooldown bro! Tunggu **{error.retry_after:.1f}s** lagi')
        elif isinstance(error, commands.BadArgument):
            await ctx.send(f'❌ Input salah bro! Cek `k!help {ctx.command}`')
        else:
            logger.error(f'Command error: {error}', exc_info=True)
            await ctx.send(f'❌ Error: {str(error)[:200]}')

    @tasks.loop(minutes=5)
    async def status_update(self):
        statuses = [
            f'💰 {sum(g.member_count for g in self.guilds)} members',
            '🎮 Crypto Gaming Hub',
            '📈 Crypto prices | k!price',
            '🪙 Airdrop alerts | k!airdrop',
            '🎯 Mabar finder | k!mabar',
        ]
        await self.change_presence(
            activity=discord.Activity(
                type=discord.ActivityType.watching,
                name=random.choice(statuses)
            )
        )

    async def close(self):
        if self.session:
            await self.session.close()
        await super().close()

# ─── Run Bot ───────────────────────────────────────────
def main():
    bot = KRYZEE()
    token = os.getenv('BOT_TOKEN')
    if not token or token == 'BOT_TOKEN_HERE':
        logger.error('BOT_TOKEN belum di-set! Cek file .env')
        return
    bot.run(token, log_handler=None)

if __name__ == '__main__':
    main()
