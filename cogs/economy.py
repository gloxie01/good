
import discord
from discord import app_commands
from discord.ext import commands
import random
from datetime import datetime, timedelta
from config import COLORS, CURRENCY_NAME, DAILY_REWARD, WORK_MIN, WORK_MAX, BEG_MIN, BEG_MAX, GAMBLE_MIN, GAMBLE_MAX
from utils.economy import get_user_data, update_user_data, get_leaderboard
from utils.cooldown_manager import cooldown, prefix_cooldown
from utils.jail_system import prevent_jailed_action as jail_check
from typing import Dict

class EconomyCog(commands.Cog):
    """Economy: Basic earning commands with debt management"""

    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="balance", description=f"Economy: Check your {CURRENCY_NAME} balance")
    @cooldown('default')
    @jail_check()
    async def balance(self, interaction: discord.Interaction, user: discord.Member = None):
        """Check balance"""
        target = user or interaction.user
        user_data = get_user_data(target.id)

        wallet = user_data.get("wallet", 0)
        bank = user_data.get("bank", 0)
        debt = user_data.get("debt", 0)
        total = wallet + bank - debt

        embed = discord.Embed(
            title=f"💰 {target.display_name}'s Balance",
            color=COLORS["info"]
        )
        embed.add_field(name="Wallet", value=f"{wallet:,} {CURRENCY_NAME}", inline=True)
        embed.add_field(name="Bank", value=f"{bank:,} {CURRENCY_NAME}", inline=True)
        if debt > 0:
            embed.add_field(name="Debt", value=f"{debt:,} {CURRENCY_NAME}", inline=True)
        embed.add_field(name="Net Worth", value=f"{total:,} {CURRENCY_NAME}", inline=False)

        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="daily", description=f"Economy: Claim your daily {CURRENCY_NAME} reward")
    @cooldown('daily')
    @jail_check()
    async def daily(self, interaction: discord.Interaction):
        """Claim daily reward"""
        user_data = get_user_data(interaction.user.id)

        earnings = DAILY_REWARD
        debt = user_data.get("debt", 0)
        debt_payment = min(earnings, debt)
        remaining_earnings = earnings - debt_payment

        user_data["wallet"] = user_data.get("wallet", 0) + remaining_earnings
        user_data["debt"] = debt - debt_payment
        user_data["last_daily"] = datetime.now().isoformat()
        update_user_data(interaction.user.id, user_data)

        embed = discord.Embed(
            title="🎁 Daily Reward Claimed!",
            description=f"You received {earnings:,} {CURRENCY_NAME}!",
            color=COLORS["success"]
        )

        if debt_payment > 0:
            embed.add_field(
                name="💳 Debt Payment",
                value=f"{debt_payment:,} {CURRENCY_NAME} applied to debt",
                inline=True
            )
            embed.add_field(
                name="💰 Cash Received",
                value=f"{remaining_earnings:,} {CURRENCY_NAME}",
                inline=True
            )
            embed.add_field(
                name="💳 Remaining Debt",
                value=f"{user_data.get('debt', 0):,} {CURRENCY_NAME}",
                inline=True
            )

        embed.add_field(name="💰 New Wallet Balance", value=f"{user_data['wallet']:,} {CURRENCY_NAME}", inline=False)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="work", description=f"Economy: Work to earn {CURRENCY_NAME}")
    @cooldown('economy')
    @jail_check()
    async def work(self, interaction: discord.Interaction):
        """Work for money"""
        user_data = get_user_data(interaction.user.id)

        await interaction.response.defer(thinking=True)

        base_earnings = random.randint(WORK_MIN, WORK_MAX)
        debt = user_data.get("debt", 0)
        debt_payment = min(base_earnings, debt)
        remaining_earnings = base_earnings - debt_payment

        user_data["wallet"] = user_data.get("wallet", 0) + remaining_earnings
        user_data["debt"] = debt - debt_payment
        user_data["last_work"] = datetime.now().isoformat()
        update_user_data(interaction.user.id, user_data)

        work_messages = [
            f"You worked as a programmer and earned {base_earnings:,} {CURRENCY_NAME}!",
            f"You delivered food and earned {base_earnings:,} {CURRENCY_NAME}!",
            f"You worked at a store and earned {base_earnings:,} {CURRENCY_NAME}!",
            f"You did freelance work and earned {base_earnings:,} {CURRENCY_NAME}!",
            f"You walked dogs and earned {base_earnings:,} {CURRENCY_NAME}!"
        ]

        embed = discord.Embed(
            title="💼 Work Complete!",
            description=random.choice(work_messages),
            color=COLORS["success"]
        )

        if debt_payment > 0:
            embed.add_field(
                name="💳 Debt Payment",
                value=f"{debt_payment:,} {CURRENCY_NAME} applied to debt",
                inline=True
            )
            embed.add_field(
                name="💰 Cash Received",
                value=f"{remaining_earnings:,} {CURRENCY_NAME}",
                inline=True
            )
            embed.add_field(
                name="💳 Remaining Debt",
                value=f"{user_data.get('debt', 0):,} {CURRENCY_NAME}",
                inline=True
            )

        embed.add_field(name="💰 New Wallet Balance", value=f"{user_data['wallet']:,} {CURRENCY_NAME}", inline=False)
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="beg", description=f"Economy: Beg for {CURRENCY_NAME}")
    @cooldown('economy')
    @jail_check()
    async def beg(self, interaction: discord.Interaction):
        """Beg for money"""
        user_data = get_user_data(interaction.user.id)

        earnings = random.randint(BEG_MIN, BEG_MAX)
        debt = user_data.get("debt", 0)
        debt_payment = min(earnings, debt)
        remaining_earnings = earnings - debt_payment

        user_data["wallet"] = user_data.get("wallet", 0) + remaining_earnings
        user_data["debt"] = debt - debt_payment
        user_data["last_beg"] = datetime.now().isoformat()
        update_user_data(interaction.user.id, user_data)

        beg_messages = [
            f"A kind stranger gave you {earnings:,} {CURRENCY_NAME}!",
            f"You found {earnings:,} {CURRENCY_NAME} on the ground!",
            f"Someone felt sorry for you and gave {earnings:,} {CURRENCY_NAME}!",
            f"You received {earnings:,} {CURRENCY_NAME} from a generous person!"
        ]

        embed = discord.Embed(
            title="🙏 Begging Success!",
            description=random.choice(beg_messages),
            color=COLORS["success"]
        )

        if debt_payment > 0:
            embed.add_field(
                name="💳 Debt Payment",
                value=f"{debt_payment:,} {CURRENCY_NAME} applied to debt",
                inline=True
            )
            embed.add_field(
                name="💰 Cash Received",
                value=f"{remaining_earnings:,} {CURRENCY_NAME}",
                inline=True
            )
            embed.add_field(
                name="💳 Remaining Debt",
                value=f"{user_data.get('debt', 0):,} {CURRENCY_NAME}",
                inline=True
            )

        embed.add_field(name="💰 New Wallet Balance", value=f"{user_data['wallet']:,} {CURRENCY_NAME}", inline=False)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="give", description=f"Economy: Give {CURRENCY_NAME} to another user")
    @cooldown('default')
    @jail_check()
    async def give(self, interaction: discord.Interaction, user: discord.Member, amount: int):
        """Give money to another user"""
        if user.bot or user.id == interaction.user.id:
            await interaction.response.send_message("❌ You can't give money to bots or yourself!", ephemeral=True)
            return

        if amount <= 0:
            await interaction.response.send_message("❌ Amount must be positive!", ephemeral=True)
            return

        giver_data = get_user_data(interaction.user.id)
        receiver_data = get_user_data(user.id)

        if giver_data.get("wallet", 0) < amount:
            embed = discord.Embed(
                title="💰 Insufficient Funds",
                description=f"You don't have {amount:,} {CURRENCY_NAME} in your wallet!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        # Transfer money
        giver_data["wallet"] = giver_data.get("wallet", 0) - amount
        receiver_data["wallet"] = receiver_data.get("wallet", 0) + amount

        update_user_data(interaction.user.id, giver_data)
        update_user_data(user.id, receiver_data)

        embed = discord.Embed(
            title="💸 Money Transfer",
            description=f"{interaction.user.mention} gave {amount:,} {CURRENCY_NAME} to {user.mention}!",
            color=COLORS["success"]
        )
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="gamble", description=f"Economy: Gamble {CURRENCY_NAME}")
    @app_commands.describe(amount=f"Amount of {CURRENCY_NAME} to gamble")
    @cooldown('gambling')
    @jail_check()
    async def gamble(self, interaction: discord.Interaction, amount: int):
        """Gamble money with 45% win chance"""
        if amount < GAMBLE_MIN:
            await interaction.response.send_message(f"❌ Minimum gamble: {GAMBLE_MIN:,} {CURRENCY_NAME}!", ephemeral=True)
            return

        if amount > GAMBLE_MAX:
            await interaction.response.send_message(f"❌ Maximum gamble: {GAMBLE_MAX:,} {CURRENCY_NAME}!", ephemeral=True)
            return

        user_data = get_user_data(interaction.user.id)

        if user_data.get("wallet", 0) < amount:
            await interaction.response.send_message(f"❌ You need {amount:,} {CURRENCY_NAME}!", ephemeral=True)
            return

        # 45% win chance
        if random.random() < 0.45:
            # Win - double money
            winnings = amount * 2
            user_data["wallet"] = user_data.get("wallet", 0) + amount
            
            embed = discord.Embed(
                title="🎉 Gambling Win!",
                description=f"You won {winnings:,} {CURRENCY_NAME}!",
                color=COLORS["success"]
            )
        else:
            # Lose
            user_data["wallet"] = user_data.get("wallet", 0) - amount
            
            embed = discord.Embed(
                title="💸 Gambling Loss!",
                description=f"You lost {amount:,} {CURRENCY_NAME}!",
                color=COLORS["error"]
            )

        update_user_data(interaction.user.id, user_data)
        embed.add_field(name="💰 New Balance", value=f"{user_data['wallet']:,} {CURRENCY_NAME}", inline=True)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="leaderboard", description="View the richest users")
    @cooldown('default')
    async def leaderboard(self, interaction: discord.Interaction):
        """Show economy leaderboard"""
        leaderboard_data = get_leaderboard()
        
        embed = discord.Embed(
            title="💰 Economy Leaderboard",
            description="Top 10 richest users:",
            color=COLORS["info"]
        )
        
        for i, (user_id, total_money) in enumerate(leaderboard_data[:10], 1):
            try:
                user = self.bot.get_user(int(user_id))
                if user:
                    name = user.display_name
                else:
                    name = f"User {user_id}"
            except:
                name = f"User {user_id}"
                
            medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else f"{i}."
            embed.add_field(
                name=f"{medal} {name}",
                value=f"{total_money:,} {CURRENCY_NAME}",
                inline=False
            )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="cooldowns", description="Check your command cooldowns")
    @cooldown('default')
    async def cooldowns(self, interaction: discord.Interaction):
        """Check user cooldowns"""
        user_data = get_user_data(interaction.user.id)
        
        embed = discord.Embed(
            title="⏰ Your Cooldowns",
            color=COLORS["info"]
        )
        
        # Check various cooldowns
        cooldown_info = []
        
        # Daily cooldown
        last_daily = user_data.get("last_daily")
        if last_daily:
            try:
                last_time = datetime.fromisoformat(last_daily)
                next_time = last_time + timedelta(hours=24)
                if datetime.now() < next_time:
                    remaining = next_time - datetime.now()
                    hours, remainder = divmod(int(remaining.total_seconds()), 3600)
                    minutes, _ = divmod(remainder, 60)
                    cooldown_info.append(f"💰 Daily: {hours}h {minutes}m")
                else:
                    cooldown_info.append("💰 Daily: Ready!")
            except:
                cooldown_info.append("💰 Daily: Ready!")
        else:
            cooldown_info.append("💰 Daily: Ready!")
        
        # Work cooldown
        last_work = user_data.get("last_work")
        if last_work:
            try:
                last_time = datetime.fromisoformat(last_work)
                next_time = last_time + timedelta(hours=1)
                if datetime.now() < next_time:
                    remaining = next_time - datetime.now()
                    minutes = int(remaining.total_seconds() // 60)
                    cooldown_info.append(f"💼 Work: {minutes}m")
                else:
                    cooldown_info.append("💼 Work: Ready!")
            except:
                cooldown_info.append("💼 Work: Ready!")
        else:
            cooldown_info.append("💼 Work: Ready!")
        
        # Beg cooldown
        last_beg = user_data.get("last_beg")
        if last_beg:
            try:
                last_time = datetime.fromisoformat(last_beg)
                next_time = last_time + timedelta(minutes=5)
                if datetime.now() < next_time:
                    remaining = next_time - datetime.now()
                    minutes = int(remaining.total_seconds() // 60)
                    cooldown_info.append(f"🙏 Beg: {minutes}m")
                else:
                    cooldown_info.append("🙏 Beg: Ready!")
            except:
                cooldown_info.append("🙏 Beg: Ready!")
        else:
            cooldown_info.append("🙏 Beg: Ready!")
        
        embed.description = "\n".join(cooldown_info)
        await interaction.response.send_message(embed=embed, ephemeral=True)

async def setup(bot):
    """Load the Economy cog"""
    await bot.add_cog(EconomyCog(bot))
