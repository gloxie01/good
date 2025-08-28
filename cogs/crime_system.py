import discord
from discord import app_commands
from discord.ext import commands
import random
from datetime import datetime, timedelta
from config import COLORS, CURRENCY_NAME
from utils.economy import get_user_data, update_user_data

class Crime(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.jail = {}  # {user_id: release_time}
        self.safe_users = {}  # {user_id: expire_time}
        self.wanted = {}  # {user_id: bounty}

    # === UTILS ===
    def is_in_jail(self, user_id: int):
        if user_id in self.jail and datetime.now() < self.jail[user_id]:
            return True
        return False

    def has_safebet(self, user_id: int):
        return user_id in self.safe_users and datetime.now() < self.safe_users[user_id]

    # === ROB COMMAND ===
    async def _rob(self, ctx, target: discord.Member):
        if target.bot or target.id == ctx.author.id:
            embed = discord.Embed(
                title="❌ Invalid Target",
                description="You can't rob bots or yourself!",
                color=COLORS["error"]
            )
            return await ctx.send(embed=embed)

        if self.is_in_jail(ctx.author.id):
            embed = discord.Embed(
                title="🚔 In Jail",
                description="You're in jail and cannot commit crimes!",
                color=COLORS["error"]
            )
            return await ctx.send(embed=embed)

        if self.has_safebet(target.id):
            embed = discord.Embed(
                title="🛡️ Protected User",
                description="That user is under protection!",
                color=COLORS["warning"]
            )
            return await ctx.send(embed=embed)

        # Get user data
        robber_data = get_user_data(ctx.author.id)
        target_data = get_user_data(target.id)
        target_wallet = target_data.get("wallet", 0)

        if target_wallet < 50:
            embed = discord.Embed(
                title="💸 Poor Target",
                description=f"{target.mention} doesn't have enough money to rob!",
                color=COLORS["warning"]
            )
            return await ctx.send(embed=embed)

        # Calculate success rate based on user's balance and target's balance
        robber_balance = robber_data.get("wallet", 0)
        
        # Base success rate: 40%
        base_success_rate = 0.4
        
        # Adjust based on robber's wealth (less money = more desperate = slightly higher success)
        if robber_balance < 100:
            base_success_rate += 0.1
        elif robber_balance > 5000:
            base_success_rate -= 0.1
            
        # Adjust based on target's wealth (richer targets are harder to rob)
        if target_wallet > 10000:
            base_success_rate -= 0.1
        elif target_wallet < 1000:
            base_success_rate += 0.05
            
        # Check recent crimes (more crimes = lower success rate due to heat)
        recent_crimes = robber_data.get("stats", {}).get("crimes_committed", 0)
        if recent_crimes > 10:
            base_success_rate -= 0.1
        elif recent_crimes > 5:
            base_success_rate -= 0.05
            
        # Ensure success rate is between 10% and 70%
        success_rate = max(0.1, min(0.7, base_success_rate))
        success = random.random() < success_rate
        
        if success:
            stolen = random.randint(50, min(target_wallet, 1000))
            
            # Update balances
            robber_data["wallet"] = robber_data.get("wallet", 0) + stolen
            target_data["wallet"] = target_wallet - stolen
            
            # Update stats
            if "stats" not in robber_data:
                robber_data["stats"] = {}
            if "stats" not in target_data:
                target_data["stats"] = {}
                
            robber_data["stats"]["crimes_committed"] = robber_data["stats"].get("crimes_committed", 0) + 1
            robber_data["stats"]["successful_crimes"] = robber_data["stats"].get("successful_crimes", 0) + 1
            target_data["stats"]["times_robbed"] = target_data["stats"].get("times_robbed", 0) + 1
            
            update_user_data(ctx.author.id, robber_data)
            update_user_data(target.id, target_data)
            
            # Add to wanted list
            self.wanted[ctx.author.id] = random.randint(500, 2000)
            
            embed = discord.Embed(
                title="💸 Robbery Success!",
                description=f"{ctx.author.mention} robbed {target.mention} and stole {stolen:,} {CURRENCY_NAME}!",
                color=COLORS["success"]
            )
            await ctx.send(embed=embed)
        else:
            # Failed robbery penalties
            jail_time = datetime.now() + timedelta(minutes=random.randint(3, 8))  # 3-8 minute jail
            self.jail[ctx.author.id] = jail_time
            
            # Fine for failed robbery (5-15% of wallet, min 50)
            fine_percentage = random.uniform(0.05, 0.15)
            fine = max(50, int(robber_data.get("wallet", 0) * fine_percentage))
            fine = min(fine, robber_data.get("wallet", 0))  # Can't fine more than they have
            
            robber_data["wallet"] = robber_data.get("wallet", 0) - fine
            
            # Update stats
            if "stats" not in robber_data:
                robber_data["stats"] = {}
            robber_data["stats"]["crimes_committed"] = robber_data["stats"].get("crimes_committed", 0) + 1
            robber_data["stats"]["times_jailed"] = robber_data["stats"].get("times_jailed", 0) + 1
            robber_data["stats"]["total_fines_paid"] = robber_data["stats"].get("total_fines_paid", 0) + fine
            update_user_data(ctx.author.id, robber_data)
            
            jail_minutes = int((jail_time - datetime.now()).total_seconds() / 60)
            
            embed = discord.Embed(
                title="🚔 Caught Red-Handed!",
                description=f"{ctx.author.mention} got caught trying to rob {target.mention}!",
                color=COLORS["error"]
            )
            embed.add_field(
                name="⚖️ Penalties",
                value=f"• Jailed for {jail_minutes} minutes\n• Fined {fine:,} {CURRENCY_NAME}",
                inline=False
            )
            embed.add_field(
                name="💰 New Balance",
                value=f"{robber_data['wallet']:,} {CURRENCY_NAME}",
                inline=True
            )
            
            await ctx.send(embed=embed)

    # Rob commands removed to avoid conflict with advanced_economy cog
    # @commands.command(name="rob")
    # async def rob_prefix(self, ctx, target: discord.Member):
    #     await self._rob(ctx, target)

    # @app_commands.command(name="rob", description="Attempt to rob another user")
    # async def rob_slash(self, interaction: discord.Interaction, target: discord.Member):
    #     await self._rob(interaction, target)

    # === SAFEBET ===
    async def _safebet(self, ctx):
        cost = 500
        duration = timedelta(hours=2)

        user_id = ctx.user.id if hasattr(ctx, 'user') else ctx.author.id
        if self.has_safebet(user_id):
            embed = discord.Embed(
                title="🛡️ Already Protected",
                description="You already have an active safebet!",
                color=COLORS["warning"]
            )
            return await ctx.send(embed=embed)

        user_id = ctx.user.id if hasattr(ctx, 'user') else ctx.author.id
        user_data = get_user_data(user_id)
        wallet = user_data.get("wallet", 0)

        if wallet < cost:
            embed = discord.Embed(
                title="💰 Insufficient Funds",
                description=f"You need {cost:,} {CURRENCY_NAME} to buy protection!",
                color=COLORS["error"]
            )
            return await ctx.send(embed=embed)

        # Deduct cost and activate protection
        user_data["wallet"] = wallet - cost
        update_user_data(ctx.author.id, user_data)
        self.safe_users[ctx.author.id] = datetime.now() + duration
        
        embed = discord.Embed(
            title="🛡️ Protection Activated",
            description=f"{ctx.author.mention} is now protected from robberies for 2 hours!\nCost: {cost:,} {CURRENCY_NAME}",
            color=COLORS["success"]
        )
        await ctx.send(embed=embed)

    @commands.command(name="safebet")
    async def safebet_prefix(self, ctx):
        await self._safebet(ctx)

    @app_commands.command(name="safebet", description="Buy protection from robberies for 2h")
    async def safebet_slash(self, interaction: discord.Interaction):
        await self._safebet(interaction)

    # === WANTED LIST ===
    async def _wanted(self, ctx):
        if not self.wanted:
            embed = discord.Embed(
                title="📜 Wanted List",
                description="No one is wanted right now!",
                color=COLORS["info"]
            )
            return await ctx.send(embed=embed)

        embed = discord.Embed(
            title="📜 Most Wanted Criminals",
            description="Current bounties:",
            color=COLORS["error"]
        )
        
        # Sort by bounty (highest first) and limit to top 10
        sorted_wanted = sorted(self.wanted.items(), key=lambda x: x[1], reverse=True)[:10]
        
        for uid, bounty in sorted_wanted:
            try:
                user = self.bot.get_user(uid) or await self.bot.fetch_user(uid)
                username = user.display_name if hasattr(user, 'display_name') else user.name
            except:
                username = f"User {uid}"
            
            embed.add_field(
                name=f"🎯 {username}",
                value=f"Bounty: {bounty:,} {CURRENCY_NAME}",
                inline=True
            )

        await ctx.send(embed=embed)

    @commands.command(name="wanted")
    async def wanted_prefix(self, ctx):
        await self._wanted(ctx)

    @app_commands.command(name="wanted", description="View wanted criminals")
    async def wanted_slash(self, interaction: discord.Interaction):
        await self._wanted(interaction)


async def setup(bot: commands.Bot):
    await bot.add_cog(Crime(bot))

    # Sync slash commands automatically
    try:
        synced = await bot.tree.sync()
        print(f"✅ Synced {len(synced)} slash commands")
    except Exception as e:
        print(f"❌ Failed to sync slash commands: {e}")
