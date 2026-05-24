"""
Airdrop Module - Airdrop alerts, tracker, info
"""
import discord
from discord.ext import commands
from datetime import datetime, timezone
import aiohttp

class Airdrop(commands.Cog):
    """🪙 Airdrop commands - alerts, tracker, info"""

    def __init__(self, bot):
        self.bot = bot
        self.tracked_airdrops = {}  # guild_id -> list of airdrops
        self.airdrop_sources = {
            'coinmarketcap': 'https://coinmarketcap.com/airdrop/',
            'coingecko': 'https://www.coingecko.com/en/airdrops',
            'airdropalert': 'https://airdropalert.com/',
        }

    async def cog_check(self, ctx):
        """Role check for all airdrop commands"""
        user_roles = [r.name for r in ctx.author.roles]
        if any(r in user_roles for r in ['👑 Owner', '🛡️ Admin', '🔨 Moderator']):
            return True
        if any(r in user_roles for r in ['🪙 Airdrop Hunter', '💰 Crypto Whale', '💎 VIP']):
            return True
        embed = discord.Embed(
            title='🔒 Akses Ditolak',
            description='Lu perlu punya role **🪙 Airdrop Hunter**, **💰 Crypto Whale**, atau **💎 VIP** buat akses kategori Airdrop.\n\nDapatkan role di **#🎫-roles**',
            color=discord.Color.red()
        )
        await ctx.send(embed=embed)
        return False

    @commands.hybrid_command(name='airdrop', aliases=['ad', 'air'])
    async def airdrop(self, ctx, action: str = 'list', *, name: str = None):
        """🪙 Info airdrop. k!airdrop list / k!airdrop add "ProjectX" / k!airdrop search "solana" """
        gid = str(ctx.guild.id)

        if action == 'list':
            if gid not in self.tracked_airdrops or not self.tracked_airdrops[gid]:
                embed = discord.Embed(
                    title='🪙 Airdrop Tracker',
                    description='Belum ada airdrop yang di-track!\nTambah pakai `k!airdrop add <nama>`',
                    color=discord.Color.gold()
                )
                embed.add_field(
                    name='📋 Cara Pakai',
                    value=(
                        '`k!airdrop add <nama>` - Tambah airdrop\n'
                        '`k!airdrop remove <nama>` - Hapus airdrop\n'
                        '`k!airdrop search <keyword>` - Cari info\n'
                        '`k!airdrop legit` - Cek legit check'
                    ),
                    inline=False
                )
                return await ctx.send(embed=embed)

            embed = discord.Embed(
                title='🪙 Tracked Airdrops',
                color=discord.Color.gold(),
                timestamp=datetime.now(timezone.utc)
            )
            for ad in self.tracked_airdrops[gid]:
                embed.add_field(
                    name=f'🪙 {ad["name"]}',
                    value=f'Status: {ad.get("status", "Active")}\nAdded: {ad.get("added", "Unknown")}',
                    inline=True
                )
            await ctx.send(embed=embed)

        elif action == 'add':
            if not name:
                return await ctx.send('❌ Format: `k!airdrop add <nama_project>`')
            if gid not in self.tracked_airdrops:
                self.tracked_airdrops[gid] = []
            self.tracked_airdrops[gid].append({
                'name': name,
                'status': 'Active',
                'added': datetime.now(timezone.utc).strftime('%Y-%m-%d'),
                'added_by': str(ctx.author.id)
            })
            await ctx.send(f'✅ Airdrop **{name}** ditambahkan ke tracker!')

        elif action == 'remove':
            if not name:
                return await ctx.send('❌ Format: `k!airdrop remove <nama>`')
            if gid in self.tracked_airdrops:
                self.tracked_airdrops[gid] = [a for a in self.tracked_airdrops[gid] if a['name'].lower() != name.lower()]
                await ctx.send(f'✅ Airdrop **{name}** dihapus dari tracker!')

        elif action == 'search':
            if not name:
                return await ctx.send('❌ Format: `k!airdrop search <keyword>`')
            embed = discord.Embed(
                title=f'🔍 Airdrop Search: {name}',
                description=f'Cek link berikut untuk info airdrop **{name}**:',
                color=discord.Color.gold()
            )
            embed.add_field(name='📊 CoinMarketCap', value=f'[Buka](https://coinmarketcap.com/airdrop/)', inline=True)
            embed.add_field(name='📊 CoinGecko', value=f'[Buka](https://www.coingecko.com/en/airdrops)', inline=True)
            embed.add_field(name='📊 AirdropAlert', value=f'[Buka](https://airdropalert.com/)', inline=True)
            embed.add_field(name='📊 Airdrops.io', value=f'[Buka](https://airdrops.io/)', inline=True)
            embed.add_field(name='📊 AirdropKing', value=f'[Buka](https://airdropking.io/)', inline=True)
            await ctx.send(embed=embed)

        elif action == 'legit':
            embed = discord.Embed(
                title='✅ Airdrop Legit Check',
                description='Ciri-ciri airdrop legit vs scam:',
                color=discord.Color.green()
            )
            embed.add_field(
                name='✅ Legit',
                value=(
                    '• Team teridentifikasi (doxxed)\n'
                    '• Whitepaper jelas\n'
                    '• Tidak minta private key\n'
                    '• Tidak minta transfer crypto\n'
                    '• Social media aktif\n'
                    '• Audit dari firm terkenal\n'
                    '• Testnet/beta sudah jalan'
                ),
                inline=False
            )
            embed.add_field(
                name='❌ Scam',
                value=(
                    '• Minta private key/seed phrase\n'
                    '• Minta transfer crypto dulu\n'
                    '• Team anonymous tanpa track record\n'
                    '• Return terlalu bagus (unrealistic)\n'
                    '• Website baru, copy-paste\n'
                    '• DM random di social media\n'
                    '• "Send 0.1 ETH get 1 ETH back"'
                ),
                inline=False
            )
            await ctx.send(embed=embed)

    @commands.hybrid_command(name='airdropalert', aliases=['aa'])
    async def airdropalert(self, ctx):
        """🔔 Set alert untuk airdrop baru (mention role)"""
        embed = discord.Embed(
            title='🔔 Airdrop Alert Setup',
            description=(
                'Mau di-notif kalau ada airdrop baru?\n'
                'React ✅ untuk di-mention saat ada airdrop alert!\n\n'
                '**Cara kerja:**\n'
                '1. React ✅\n'
                '2. Kalau ada airdrop baru, bakal di-mention\n'
                '3. React ❌ untuk unsubscribe'
            ),
            color=discord.Color.gold()
        )
        msg = await ctx.send(embed=embed)
        await msg.add_reaction('✅')
        await msg.add_reaction('❌')

    @commands.hybrid_command(name='airdropchecklist', aliases=['adcheck'])
    async def airdropchecklist(self, ctx):
        """📋 Checklist sebelum ikut airdrop"""
        embed = discord.Embed(
            title='📋 Airdrop Checklist',
            description='Sebelum ikut airdrop, pastikan lu udah cek semua ini:',
            color=discord.Color.blue()
        )
        checklist = [
            '☐ Team teridentifikasi / doxxed',
            '☐ Whitepaper / docs jelas',
            '☐ Smart contract sudah di-audit',
            '☐ Social media aktif (Twitter, Discord, Telegram)',
            '☐ Website profesional, bukan copy-paste',
            '☐ Tidak minta private key / seed phrase',
            '☐ Tidak minta transfer crypto dulu',
            '☐ Tokenomics masuk akal',
            '☐ Roadmap jelas',
            '☐ Testnet / beta sudah jalan',
            '☐ Community aktif & organik',
            '☐ Tidak ada "guaranteed returns"',
        ]
        embed.description += '\n' + '\n'.join(checklist)
        embed.set_footer(text='Kalau ada 3+ yang gak dicentang, hati-ati bro!')
        await ctx.send(embed=embed)

    @commands.hybrid_command(name='airdropwallet', aliases=['adw'])
    async def airdropwallet(self, ctx):
        """👛 Tips wallet untuk airdrop farming"""
        embed = discord.Embed(
            title='👛 Airdrop Wallet Setup',
            description='Tips setup wallet untuk airdrop farming:',
            color=discord.Color.purple()
        )
        embed.add_field(
            name='🔧 Wallet yang Direkomendasikan',
            value=(
                '• **MetaMask** - EVM chains (ETH, BSC, Polygon, Arb, Op)\n'
                '• **Phantom** - Solana\n'
                '• **Keplr** - Cosmos ecosystem\n'
                '• **Xverse** - Bitcoin/Stacks'
            ),
            inline=False
        )
        embed.add_field(
            name='📋 Best Practices',
            value=(
                '1. **Pisahkan wallet** - 1 wallet utama, 1-2 wallet khusus airdrop\n'
                '2. **Jangan pernah** share private key / seed phrase\n'
                '3. **Simpan seed phrase** offline (kertas, bukan screenshot)\n'
                '4. **Gunakan hardware wallet** untuk jumlah besar\n'
                '5. **Cek approval** secara berkala revoke.cash\n'
                '6. **Jangan connect** wallet ke website mencurigakan'
            ),
            inline=False
        )
        embed.add_field(
            name='🔗 Useful Links',
            value=(
                '• [Revoke.cash](https://revoke.cash) - Revoke token approvals\n'
                '• [DeBank](https://debank.com) - Portfolio tracker\n'
                '• [Zapper](https://zapper.fi) - DeFi dashboard\n'
                '• [Zerion](https://zerion.io) - Wallet tracker'
            ),
            inline=False
        )
        await ctx.send(embed=embed)

async def setup(bot):
    await bot.add_cog(Airdrop(bot))
