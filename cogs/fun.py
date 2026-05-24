"""
Fun & Utility Module - Memes, polls, reminders, 8ball, dice, etc
"""
import discord
from discord.ext import commands
import random
import asyncio
import aiohttp
from datetime import datetime, timezone

class Fun(commands.Cog):
    """🎉 Fun commands - memes, polls, 8ball, dice, etc"""

    def __init__(self, bot):
        self.bot = bot

    @commands.hybrid_command(name='8ball', aliases=['8b', 'ask'])
    async def eightball(self, ctx, *, question: str):
        """🎱 Tanya magic 8ball. k!8ball "Apakah saya akan kaya?" """
        responses = [
            '✅ Pasti bro!', '✅ Yakin 100%', '✅ Tanpa ragu', '✅ Iya bro',
            '✅ Bisa jadi', '🤔 Mungkin', '🤔 Gak tau juga', '🤔 Tanya lagi nanti',
            '❌ Gak bro', '❌ Jangan berharap', '❌ Impossible', '❌ Nope',
            '🔥 Insyaallah', '💰 Pasti cuan', '🚀 To the moon!', '📉 Rug pull bro',
        ]
        embed = discord.Embed(
            title='🎱 Magic 8Ball',
            color=discord.Color.purple()
        )
        embed.add_field(name='❓ Question', value=question, inline=False)
        embed.add_field(name='🎱 Answer', value=random.choice(responses), inline=False)
        await ctx.send(embed=embed)

    @commands.hybrid_command(name='dice', aliases=['roll', 'd'])
    async def dice(self, ctx, dice_str: str = '1d6'):
        """🎲 Roll dice. k!dice 2d20 """
        try:
            num, sides = dice_str.lower().split('d')
            num = int(num) if num else 1
            sides = int(sides)
            if num > 100 or sides > 1000:
                return await ctx.send('❌ Max 100d1000!')
            rolls = [random.randint(1, sides) for _ in range(num)]
            total = sum(rolls)
            embed = discord.Embed(
                title=f'🎲 {dice_str}',
                description=f'Rolls: {", ".join(str(r) for r in rolls)}\n**Total: {total}**',
                color=discord.Color.blue()
            )
            await ctx.send(embed=embed)
        except:
            await ctx.send('❌ Format: `k!dice 2d6`')

    @commands.hybrid_command(name='coinflip', aliases=['cf', 'coin', 'flip'])
    async def coinflip(self, ctx):
        """🪙 Flip koin"""
        result = random.choice(['Heads', 'Tails'])
        emoji = '👑' if result == 'Heads' else '🔢'
        await ctx.send(f'{emoji} **{result}**!')

    @commands.hybrid_command(name='poll')
    async def poll(self, ctx, question: str, option1: str = None, option2: str = None, option3: str = None, option4: str = None, option5: str = None):
        """📊 Buat poll. k!poll "Mau main apa?" "ML" "Valorant" "GTA" """
        options = [o for o in [option1, option2, option3, option4, option5] if o]
        if len(options) < 2:
            return await ctx.send('❌ Butuh minimal 2 opsi! Contoh: `k!poll "Mau main?" "ML" "Valorant"`')
        if len(options) > 10:
            return await ctx.send('❌ Max 10 opsi!')

        emojis = ['1️⃣', '2️⃣', '3️⃣', '4️⃣', '5️⃣', '6️⃣', '7️⃣', '8️⃣', '9️⃣', '🔟']
        embed = discord.Embed(
            title=f'📊 Poll: {question}',
            color=discord.Color.blue(),
            timestamp=datetime.now(timezone.utc)
        )
        desc = ''
        for i, opt in enumerate(options):
            desc += f'{emojis[i]} {opt}\n'
        embed.description = desc
        embed.set_footer(text=f'Poll by {ctx.author.display_name}')
        msg = await ctx.send(embed=embed)
        for i in range(len(options)):
            await msg.add_reaction(emojis[i])

    @commands.hybrid_command(name='remind', aliases=['remindme', 'timer'])
    async def remind(self, ctx, duration: str, *, reminder: str):
        """⏰ Set reminder. k!remind 1h "Beli bitcoin" """
        seconds = self._parse_duration(duration)
        if not seconds:
            return await ctx.send('❌ Format durasi: `1h`, `30m`, `1d`')
        if seconds > 604800:
            return await ctx.send('❌ Max 1 minggu!')

        await ctx.send(f'⏰ Oke bro, aku ingetin dalam **{duration}**!')

        await asyncio.sleep(seconds)

        embed = discord.Embed(
            title='⏰ Reminder!',
            description=reminder,
            color=discord.Color.gold(),
            timestamp=datetime.now(timezone.utc)
        )
        try:
            await ctx.author.send(embed=embed)
        except:
            await ctx.send(f'{ctx.author.mention}', embed=embed)

    @commands.hybrid_command(name='meme')
    async def meme(self, ctx):
        """😂 Random meme"""
        await ctx.defer()
        try:
            url = 'https://meme-api.com/gimme'
            async with self.bot.session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as r:
                data = await r.json()
                embed = discord.Embed(
                    title=f'😂 {data.get("title", "Meme")}',
                    color=discord.Color.random(),
                    timestamp=datetime.now(timezone.utc)
                )
                embed.set_image(url=data.get('url', ''))
                embed.set_footer(text=f'👍 {data.get("ups", 0)} | r/{data.get("subreddit", "memes")}')
                await ctx.send(embed=embed)
        except:
            await ctx.send('❌ Gak bisa fetch meme, coba lagi nanti!')

    @commands.hybrid_command(name='joke')
    async def joke(self, ctx):
        """😄 Random joke"""
        jokes = [
            'Kenapa crypto turun? Karena gak punya kaki buat naik! 📉',
            'Apa bedanya trader sama gamer? Trader rugi uang beneran, gamer rugi waktu beneran! 😂',
            'Kenapa Bitcoin masuk rumah sakit? Karena kena serangan 51%! 🏥',
            'Apa bahasa pemrograman paling kaya? Rust, karena semua orang mau pinjam! 💰',
            'Kenapa ETH gas mahal? Karena orang pada mau cepat kayak motor di Jakarta! 🏍️',
            'Apa bedanya airdrop sama drop? Airdrop gratis, drop jatuh dari langit! 🪂',
            'Kenapa trader crypto gak bisa tidur? Karena market 24/7, tidurnya di chart! 📊',
            'Apa bedanya HODL sama HOLD? HODL = Hold On for Dear Life, HOLD = lupa password! 🔐',
            'Kenapa Solana sering down? Karena terlalu cepet, sampe gak sempat berdiri! ⚡',
            'Apa bedanya whale sama ikan? Whale beli Bitcoin, ikan dibeli orang! 🐋',
            'Kenapa NFT mahal? Karena unik, kayak mantan yang gak bisa diganti! 🖼️',
            'Apa bedanya bull market sama bear market? Bull naik, bear turun, trader stress! 🐂🐻',
        ]
        await ctx.send(f'😄 {random.choice(jokes)}')

    @commands.hybrid_command(name='quote')
    async def quote(self, ctx):
        """💬 Random quote"""
        quotes = [
            '"Buy the dip, but make sure it\'s not a cliff." - Crypto Wisdom 📉',
            '"Not your keys, not your coins." - Bitcoin Maximalist 🔑',
            '"Time in the market beats timing the market." - Warren Buffet (maybe) 📈',
            '"The best time to buy Bitcoin was yesterday." - Anonymous ⏰',
            '"DYOR: Do Your Own Research, not Your Own Hopium." - Crypto Guru 🔬',
            '"In crypto, the only guarantee is volatility." - Every Exchange Ever 📊',
            '"HODL: Hold On for Dear Life, or Hold On for Dearly Lost." - Trader 😅',
            '"The market can stay irrational longer than you can stay solvent." - Keynes 💸',
            '"Buy when there\'s blood in the streets." - Rothschild 🩸',
            '"Fear and greed are your worst enemies in trading." - Every Book Ever 😱',
        ]
        embed = discord.Embed(
            description=f'💬 {random.choice(quotes)}',
            color=discord.Color.gold()
        )
        await ctx.send(embed=embed)

    @commands.hybrid_command(name='rps')
    async def rps(self, ctx, choice: str):
        """✊ Gunting Batu Kertas. k!rps batu """
        choices = {'batu': '✊', 'gunting': '✌️', 'kertas': '✋'}
        choice = choice.lower()
        if choice not in choices:
            return await ctx.send('❌ Pilih: `batu`, `gunting`, atau `kertas`!')

        bot_choice = random.choice(list(choices.keys()))
        user_emoji = choices[choice]
        bot_emoji = choices[bot_choice]

        if choice == bot_choice:
            result = '🤝 Seri!'
        elif (choice == 'batu' and bot_choice == 'gunting') or \
             (choice == 'gunting' and bot_choice == 'kertas') or \
             (choice == 'kertas' and bot_choice == 'batu'):
            result = '🎉 Lu menang!'
        else:
            result = '💀 Lu kalah!'

        await ctx.send(f'{user_emoji} vs {bot_emoji}\n**{result}**')

    @commands.hybrid_command(name='rate')
    async def rate(self, ctx, *, thing: str):
        """⭐ Rate sesuatu. k!rate "Bitcoin" """
        rating = random.randint(1, 10)
        stars = '⭐' * rating + '☆' * (10 - rating)
        comments = {
            1: 'Jelek banget bro...',
            2: 'Yah...',
            3: 'Biasa aja',
            4: 'Lumayan',
            5: 'Oke lah',
            6: 'Bagus juga',
            7: 'Rekomended!',
            8: 'Mantap bro!',
            9: 'Gila sih ini!',
            10: 'LEGENDARY! 🔥',
        }
        embed = discord.Embed(
            title=f'⭐ Rate: {thing}',
            description=f'{stars}\n**{rating}/10** - {comments.get(rating, "")}',
            color=discord.Color.gold()
        )
        await ctx.send(embed=embed)

    @commands.hybrid_command(name='ship')
    async def ship(self, ctx, user1: discord.Member, user2: discord.Member = None):
        """💕 Ship dua orang. k!ship @user1 @user2 """
        user2 = user2 or ctx.author
        # Deterministic but random-looking
        seed = (user1.id + user2.id) % 101
        if seed < 10:
            comment = '💔 Yah... gak cocok bro'
        elif seed < 30:
            comment = '🤔 Mungkin bisa, mungkin gak'
        elif seed < 50:
            comment = '😊 Lumayan cocok!'
        elif seed < 70:
            comment = '💕 Cocok banget!'
        elif seed < 90:
            comment = '🔥 Perfect match!'
        else:
            comment = '💍 NIKAH! 💍'

        bar = '█' * (seed // 5) + '░' * (20 - seed // 5)
        embed = discord.Embed(
            title=f'💕 Ship: {user1.display_name} + {user2.display_name}',
            description=f'[{bar}] **{seed}%**\n{comment}',
            color=discord.Color.pink()
        )
        await ctx.send(embed=embed)

    @commands.hybrid_command(name='choose', aliases=['pick', 'decide'])
    async def choose(self, ctx, option1: str = None, option2: str = None, option3: str = None, option4: str = None, option5: str = None):
        """🤔 Pilih random. k!choose "ML" "Valorant" "GTA" """
        options = [o for o in [option1, option2, option3, option4, option5] if o]
        if len(options) < 2:
            return await ctx.send('❌ Butuh minimal 2 opsi!')
        choice = random.choice(options)
        await ctx.send(f'🤔 Aku pilih: **{choice}**')

    @commands.hybrid_command(name='say')
    async def say(self, ctx, *, message: str):
        """🗣️ Bot ngomong. k!say "Halo semua" """
        await ctx.message.delete()
        await ctx.send(message)

    def _parse_duration(self, s):
        units = {'s': 1, 'm': 60, 'h': 3600, 'd': 86400, 'w': 604800}
        try:
            num = int(s[:-1])
            unit = s[-1].lower()
            return num * units.get(unit, 0)
        except:
            return None

async def setup(bot):
    await bot.add_cog(Fun(bot))
