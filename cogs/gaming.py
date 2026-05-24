"""
Gaming Module - Mabar finder, tournaments, game stats, leaderboard
"""
import discord
from discord.ext import commands
import random
from datetime import datetime, timezone

class Gaming(commands.Cog):
    """🎮 Gaming commands - mabar, tournaments, game stats"""

    def __init__(self, bot):
        self.bot = bot
        self.mabar_sessions = {}  # channel_id -> {game, host, players, max_players, time}
        self.tournaments = {}

    async def cog_check(self, ctx):
        """Role check for all gaming commands"""
        user_roles = [r.name for r in ctx.author.roles]
        # Always allow Owner, Admin, Moderator
        if any(r in user_roles for r in ['👑 Owner', '🛡️ Admin', '🔨 Moderator']):
            return True
        # Check gaming-specific roles
        if any(r in user_roles for r in ['🎮 Pro Gamer', '💎 VIP']):
            return True
        # Deny access
        embed = discord.Embed(
            title='🔒 Akses Ditolak',
            description='Lu perlu punya role **🎮 Pro Gamer** atau **💎 VIP** buat akses kategori Gaming.\n\nDapatkan role di **#🎫-roles**',
            color=discord.Color.red()
        )
        await ctx.send(embed=embed)
        return False
        self.game_stats = {}  # user_id -> {game: {wins, losses, games}}

    # ─── Mabar Finder ───────────────────────────────
    @commands.hybrid_command(name='mabar', aliases=['lfg', 'looking'])
    async def mabar(self, ctx, game: str = None, max_players: int = None, description: str = None):
        """🎯 Cari temen main! k!mabar "Mobile Legends" 5 ranked"""
        if not game:
            # List active mabar sessions
            if not self.mabar_sessions:
                return await ctx.send('📭 Belum ada mabar aktif! Buat pakai `k!mabar <game> <max_players> [desc]`')
            embed = discord.Embed(
                title='🎯 Active Mabar Sessions',
                color=discord.Color.green(),
                timestamp=datetime.now(timezone.utc)
            )
            for ch_id, session in list(self.mabar_sessions.items()):
                players = ', '.join(f'<@{p}>' for p in session['players']) or 'Belum ada'
                embed.add_field(
                    name=f'🎮 {session["game"]}',
                    value=f'Host: <@{session["host"]}>\nPlayers: {players}\nMax: {session.get("max", "?")}',
                    inline=False
                )
            return await ctx.send(embed=embed)

        session = {
            'game': game,
            'host': ctx.author.id,
            'players': [ctx.author.id],
            'max': max_players or 10,
            'description': description or '',
            'channel': ctx.channel.id,
            'created': datetime.now(timezone.utc).isoformat()
        }
        self.mabar_sessions[ctx.channel.id] = session

        embed = discord.Embed(
            title=f'🎯 Mabar {game}',
            description=description or f'<@{ctx.author.id}> lagi cari temen main!',
            color=discord.Color.green(),
            timestamp=datetime.now(timezone.utc)
        )
        embed.add_field(name='👥 Players', value=f'<@{ctx.author.id}> (1/{session["max"]})', inline=True)
        embed.add_field(name='🎮 Game', value=game, inline=True)
        embed.set_footer(text='Klik ✅ untuk join!')
        msg = await ctx.send(embed=embed)
        await msg.add_reaction('✅')
        await msg.add_reaction('❌')

    @commands.Cog.listener()
    async def on_reaction_add(self, reaction, user):
        if user.bot:
            return
        if reaction.message.channel.id in self.mabar_sessions:
            session = self.mabar_sessions[reaction.message.channel.id]
            if reaction.emoji == '✅' and user.id not in session['players']:
                if len(session['players']) >= session['max']:
                    return
                session['players'].append(user.id)
                embed = reaction.message.embeds[0]
                players_str = ', '.join(f'<@{p}>' for p in session['players'])
                embed.set_field_at(0, name='👥 Players', value=f'{players_str} ({len(session["players"])}/{session["max"]})')
                await reaction.message.edit(embed=embed)
            elif reaction.emoji == '❌' and user.id == session['host']:
                del self.mabar_sessions[reaction.message.channel.id]
                await reaction.message.channel.send(f'❌ Mabar **{session["game"]}** dibatalkan!')

    # ─── Game Randomizer ─────────────────────────────
    @commands.hybrid_command(name='randomgame', aliases=['rg', 'pickgame'])
    async def randomgame(self, ctx, game1: str = None, game2: str = None, game3: str = None, game4: str = None, game5: str = None):
        """🎲 Pilih game random. k!randomgame "ML" "Valorant" "GTA" """
        games = [g for g in [game1, game2, game3, game4, game5] if g]
        if not games:
            default_games = [
                'Mobile Legends', 'Valorant', 'GTA V', 'Minecraft',
                'PUBG', 'Free Fire', 'CS2', 'Dota 2',
                'Among Us', 'Fortnite', 'Apex Legends', 'Overwatch 2',
                'League of Legends', 'Rocket League', 'Genshin Impact'
            ]
            game = random.choice(default_games)
            await ctx.send(f'🎲 Game random: **{game}**')
        else:
            game = random.choice(games)
            await ctx.send(f'🎲 Dipilih: **{game}**')

    # ─── 1v1 Challenge ──────────────────────────────
    @commands.hybrid_command(name='duel', aliases=['1v1', 'challenge'])
    async def duel(self, ctx, opponent: discord.Member, game: str = 'Valorant'):
        """⚔️ Challenge 1v1! k!duel @user "Valorant" """
        if opponent.bot:
            return await ctx.send('❌ Gak bisa duel sama bot bro!')
        if opponent == ctx.author:
            return await ctx.send('❌ Gak bisa duel diri sendiri bro!')

        embed = discord.Embed(
            title=f'⚔️ 1v1 Challenge!',
            description=f'<@{ctx.author.id}> menantang <@{opponent.id}> di **{game}**!',
            color=discord.Color.red(),
            timestamp=datetime.now(timezone.utc)
        )
        embed.add_field(name='🎮 Game', value=game, inline=True)
        embed.set_footer(text='Klik ✅ untuk accept, ❌ untuk decline')
        msg = await ctx.send(f'<@{opponent.id}>', embed=embed)
        await msg.add_reaction('✅')
        await msg.add_reaction('❌')

        def check(reaction, user):
            return user == opponent and str(reaction.emoji) in ['✅', '❌'] and reaction.message.id == msg.id

        try:
            reaction, user = await self.bot.wait_for('reaction_add', timeout=60.0, check=check)
            if str(reaction.emoji) == '✅':
                await ctx.send(f'⚔️ **{opponent.display_name}** accepted! Good luck both of you! 🎮')
            else:
                await ctx.send(f'❌ **{opponent.display_name}** declined the challenge.')
        except:
            await ctx.send(f'⏳ Challenge expired! <@{opponent.id}> gak respond.')

    # ─── Tournament ──────────────────────────────────
    @commands.hybrid_command(name='tournament', aliases=['tour', 'tourney'])
    @commands.has_permissions(manage_guild=True)
    async def tournament(self, ctx, action: str = 'create', game: str = None, max_players: int = 16):
        """🏆 Buat tournament! k!tournament create "Valorant" 16"""
        if action == 'create':
            if not game:
                return await ctx.send('❌ Format: `k!tournament create <game> <max_players>`')
            tour_id = f'{ctx.guild.id}_{len(self.tournaments)}'
            self.tournaments[tour_id] = {
                'game': game,
                'host': ctx.author.id,
                'max': max_players,
                'players': [ctx.author.id],
                'status': 'open'
            }
            embed = discord.Embed(
                title=f'🏆 Tournament: {game}',
                description=f'Host: <@{ctx.author.id}>\nMax Players: {max_players}\nStatus: OPEN',
                color=discord.Color.gold(),
                timestamp=datetime.now(timezone.utc)
            )
            embed.add_field(name='👥 Players (1)', value=f'<@{ctx.author.id}>', inline=False)
            embed.set_footer(text='Klik ✅ untuk join tournament!')
            msg = await ctx.send(embed=embed)
            await msg.add_reaction('✅')

        elif action == 'list':
            if not self.tournaments:
                return await ctx.send('📭 Belum ada tournament!')
            embed = discord.Embed(title='🏆 Active Tournaments', color=discord.Color.gold())
            for tid, t in self.tournaments.items():
                if t['status'] == 'open':
                    embed.add_field(
                        name=f'🎮 {t["game"]}',
                        value=f'Host: <@{t["host"]}>\nPlayers: {len(t["players"])}/{t["max"]}',
                        inline=True
                    )
            await ctx.send(embed=embed)

    # ─── Game Stats ──────────────────────────────────
    @commands.hybrid_command(name='stats', aliases=['mystats'])
    async def stats(self, ctx, game: str = None):
        """📊 Lihat statistik game lu. k!stats / k!stats "Valorant" """
        uid = str(ctx.author.id)
        if uid not in self.game_stats:
            return await ctx.send('📊 Lu belum punya stats! Tambah pakai `k!win` atau `k!lose`')

        if game:
            game_lower = game.lower()
            if game_lower not in self.game_stats[uid]:
                return await ctx.send(f'📊 Lu belum punya stats untuk **{game}**!')
            s = self.game_stats[uid][game_lower]
            total = s['wins'] + s['losses']
            winrate = (s['wins'] / total * 100) if total > 0 else 0
            embed = discord.Embed(
                title=f'📊 {ctx.author.display_name} - {game}',
                color=discord.Color.blue()
            )
            embed.add_field(name='🏆 Wins', value=str(s['wins']), inline=True)
            embed.add_field(name='💀 Losses', value=str(s['losses']), inline=True)
            embed.add_field(name='📈 Winrate', value=f'{winrate:.1f}%', inline=True)
            embed.add_field(name='🎮 Total Games', value=str(total), inline=True)
            await ctx.send(embed=embed)
        else:
            embed = discord.Embed(
                title=f'📊 {ctx.author.display_name}\'s Game Stats',
                color=discord.Color.blue()
            )
            for g, s in self.game_stats[uid].items():
                total = s['wins'] + s['losses']
                winrate = (s['wins'] / total * 100) if total > 0 else 0
                embed.add_field(name=g, value=f'W:{s["wins"]} L:{s["losses"]} WR:{winrate:.0f}%', inline=True)
            await ctx.send(embed=embed)

    @commands.hybrid_command(name='win', aliases=['w'])
    async def win(self, ctx, game: str = 'general'):
        """🏆 Catet kemenangan! k!win "Valorant" """
        uid = str(ctx.author.id)
        if uid not in self.game_stats:
            self.game_stats[uid] = {}
        if game.lower() not in self.game_stats[uid]:
            self.game_stats[uid][game.lower()] = {'wins': 0, 'losses': 0}
        self.game_stats[uid][game.lower()]['wins'] += 1
        s = self.game_stats[uid][game.lower()]
        total = s['wins'] + s['losses']
        winrate = (s['wins'] / total * 100) if total > 0 else 0
        await ctx.send(f'🏆 **{ctx.author.display_name}** menang di **{game}**! (W:{s["wins"]} L:{s["losses"]} WR:{winrate:.0f}%)')

    @commands.hybrid_command(name='lose', aliases=['l', 'loss'])
    async def lose(self, ctx, game: str = 'general'):
        """💀 Catet kekalahan! k!lose "Valorant" """
        uid = str(ctx.author.id)
        if uid not in self.game_stats:
            self.game_stats[uid] = {}
        if game.lower() not in self.game_stats[uid]:
            self.game_stats[uid][game.lower()] = {'wins': 0, 'losses': 0}
        self.game_stats[uid][game.lower()]['losses'] += 1
        s = self.game_stats[uid][game.lower()]
        total = s['wins'] + s['losses']
        winrate = (s['wins'] / total * 100) if total > 0 else 0
        await ctx.send(f'💀 **{ctx.author.display_name}** kalah di **{game}**... (W:{s["wins"]} L:{s["losses"]} WR:{winrate:.0f}%)')

    # ─── Leaderboard ─────────────────────────────────
    @commands.hybrid_command(name='leaderboard', aliases=['lb'])
    async def leaderboard(self, ctx, game: str = 'general'):
        """🏆 Leaderboard game server! k!leaderboard / k!leaderboard "Valorant" """
        game_lower = game.lower()
        rankings = []
        for uid, games in self.game_stats.items():
            if game_lower in games:
                s = games[game_lower]
                total = s['wins'] + s['losses']
                if total > 0:
                    rankings.append((uid, s['wins'], s['losses'], total))

        if not rankings:
            return await ctx.send(f'📭 Belum ada leaderboard untuk **{game}**!')

        rankings.sort(key=lambda x: x[1], reverse=True)
        embed = discord.Embed(
            title=f'🏆 Leaderboard - {game}',
            color=discord.Color.gold(),
            timestamp=datetime.now(timezone.utc)
        )
        for i, (uid, wins, losses, total) in enumerate(rankings[:10]):
            medal = ['🥇', '🥈', '🥉'][i] if i < 3 else f'#{i+1}'
            winrate = (wins / total * 100) if total > 0 else 0
            embed.add_field(
                name=f'{medal} <@{uid}>',
                value=f'W:{wins} L:{losses} WR:{winrate:.0f}%',
                inline=False
            )
        await ctx.send(embed=embed)

    # ─── Game Info ───────────────────────────────────
    @commands.hybrid_command(name='gameinfo', aliases=['gi'])
    async def gameinfo(self, ctx, game_name: str = None):
        """ℹ️ Info tentang game. k!gameinfo Valorant"""
        if not game_name:
            return await ctx.send('❌ Format: `k!gameinfo <nama_game>`')
        # Simple game database
        game_db = {
            'valorant': {'genre': 'FPS Tactical', 'platform': 'PC', 'players': '5v5', 'free': '✅'},
            'mobile legends': {'genre': 'MOBA', 'platform': 'Mobile', 'players': '5v5', 'free': '✅'},
            'ml': {'genre': 'MOBA', 'platform': 'Mobile', 'players': '5v5', 'free': '✅'},
            'pubg': {'genre': 'Battle Royale', 'platform': 'PC/Mobile', 'players': '100', 'free': '✅'},
            'free fire': {'genre': 'Battle Royale', 'platform': 'Mobile', 'players': '50', 'free': '✅'},
            'cs2': {'genre': 'FPS Tactical', 'platform': 'PC', 'players': '5v5', 'free': '✅'},
            'dota 2': {'genre': 'MOBA', 'platform': 'PC', 'players': '5v5', 'free': '✅'},
            'minecraft': {'genre': 'Sandbox', 'platform': 'PC/Mobile/Console', 'players': 'Unlimited', 'free': '❌'},
            'gta v': {'genre': 'Action/Open World', 'platform': 'PC/Console', 'players': '30', 'free': '❌'},
            'fortnite': {'genre': 'Battle Royale', 'platform': 'PC/Mobile/Console', 'players': '100', 'free': '✅'},
            'apex legends': {'genre': 'Battle Royale', 'platform': 'PC/Console', 'players': '60', 'free': '✅'},
            'genshin impact': {'genre': 'RPG/Gacha', 'platform': 'PC/Mobile', 'players': '4 coop', 'free': '✅'},
            'among us': {'genre': 'Party/Social', 'platform': 'PC/Mobile', 'players': '4-15', 'free': '✅'},
            'overwatch 2': {'genre': 'FPS', 'platform': 'PC/Console', 'players': '5v5', 'free': '✅'},
            'rocket league': {'genre': 'Sports/Racing', 'platform': 'PC/Console', 'players': '3v3', 'free': '✅'},
            'league of legends': {'genre': 'MOBA', 'platform': 'PC', 'players': '5v5', 'free': '✅'},
            'lol': {'genre': 'MOBA', 'platform': 'PC', 'players': '5v5', 'free': '✅'},
        }

        info = game_db.get(game_name.lower())
        if not info:
            return await ctx.send(f'ℹ️ Info untuk **{game_name}** belum ada di database. Coba game lain!')

        embed = discord.Embed(
            title=f'ℹ️ {game_name.title()}',
            color=discord.Color.blue()
        )
        embed.add_field(name='🎯 Genre', value=info['genre'], inline=True)
        embed.add_field(name='🖥️ Platform', value=info['platform'], inline=True)
        embed.add_field(name='👥 Players', value=info['players'], inline=True)
        embed.add_field(name='💰 Free to Play', value=info['free'], inline=True)
        await ctx.send(embed=embed)

    # ─── Team Generator ──────────────────────────────
    @commands.hybrid_command(name='teams', aliases=['team', 'split'])
    async def teams(self, ctx, team_size: int = 2):
        """🔀 Bagi tim random! k!teams 2 @user1 @user2 @user3 @user4"""
        # Parse mentions
        mentions = ctx.message.mentions
        if len(mentions) < 2:
            return await ctx.send('❌ Mention minimal 2 orang bro!')

        shuffled = list(mentions)
        random.shuffle(shuffled)

        teams_list = []
        for i in range(0, len(shuffled), team_size):
            team = shuffled[i:i+team_size]
            teams_list.append(team)

        embed = discord.Embed(
            title='🔀 Random Teams',
            color=discord.Color.green(),
            timestamp=datetime.now(timezone.utc)
        )
        for i, team in enumerate(teams_list):
            names = ', '.join(m.display_name for m in team)
            embed.add_field(name=f'Team {i+1}', value=names, inline=False)
        await ctx.send(embed=embed)

async def setup(bot):
    await bot.add_cog(Gaming(bot))
