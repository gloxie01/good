"""
Social economy features for Discord moderation bot
"""

import discord
from discord import app_commands
from discord.ext import commands
import random
from datetime import datetime, timedelta

from config import COLORS, CURRENCY_NAME
from utils.economy import get_user_data, update_user_data

class SocialEconomyCog(commands.Cog):
    """Social economy features like sharing, gifting, and social rewards"""

    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="profile", description="View user profile")
    @app_commands.describe(user="User to view profile of")
    async def profile(self, interaction: discord.Interaction, user: discord.Member = None):
        """View user profile"""
        target = user or interaction.user
        user_data = get_user_data(target.id)
        
        wallet = user_data.get("wallet", 0)
        bank = user_data.get("bank", 0)
        total = wallet + bank
        debt = user_data.get("debt", 0)
        
        embed = discord.Embed(
            title=f"👤 {target.display_name}'s Profile",
            color=COLORS["info"]
        )
        embed.set_thumbnail(url=target.display_avatar.url)
        embed.add_field(name="💰 Wallet", value=f"{wallet:,} {CURRENCY_NAME}", inline=True)
        embed.add_field(name="🏦 Bank", value=f"{bank:,} {CURRENCY_NAME}", inline=True)
        embed.add_field(name="💎 Net Worth", value=f"{total-debt:,} {CURRENCY_NAME}", inline=True)
        
        if debt > 0:
            embed.add_field(name="💳 Debt", value=f"{debt:,} {CURRENCY_NAME}", inline=True)
        
        # Add some stats
        embed.add_field(name="📊 Join Date", value=f"<t:{int(target.created_at.timestamp())}:D>", inline=True)
        
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="rank", description="View your economy rank")
    async def rank(self, interaction: discord.Interaction):
        """View economy rank"""
        from utils.economy import get_leaderboard
        
        leaderboard_data = get_leaderboard()
        user_id = str(interaction.user.id)
        
        # Find user's rank
        rank = None
        user_total = 0
        for i, (uid, total) in enumerate(leaderboard_data, 1):
            if uid == user_id:
                rank = i
                user_total = total
                break
        
        if rank is None:
            rank = "Unranked"
            user_data = get_user_data(interaction.user.id)
            user_total = user_data.get("wallet", 0) + user_data.get("bank", 0)
        
        embed = discord.Embed(
            title="📈 Your Economy Rank",
            color=COLORS["info"]
        )
        embed.add_field(name="🏆 Rank", value=f"#{rank}", inline=True)
        embed.add_field(name="💰 Total Worth", value=f"{user_total:,} {CURRENCY_NAME}", inline=True)
        embed.add_field(name="👥 Total Users", value=f"{len(leaderboard_data)}", inline=True)
        
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="gift", description=f"Gift {CURRENCY_NAME} to another user")
    @app_commands.describe(user="User to gift money to", amount=f"Amount of {CURRENCY_NAME} to gift")
    async def gift_money(self, interaction: discord.Interaction, user: discord.Member, amount: int):
        """Gift money to another user"""
        if amount <= 0:
            embed = discord.Embed(
                title="❌ Invalid Amount",
                description="Gift amount must be greater than 0!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        if user.id == interaction.user.id:
            embed = discord.Embed(
                title="❌ Invalid Target",
                description="You cannot gift money to yourself!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        if user.bot:
            embed = discord.Embed(
                title="❌ Invalid Target",
                description="You cannot gift money to bots!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        sender_data = get_user_data(interaction.user.id)
        sender_wallet = sender_data.get("wallet", 0)

        if sender_wallet < amount:
            embed = discord.Embed(
                title="❌ Insufficient Funds",
                description=f"You don't have enough {CURRENCY_NAME}! You have {sender_wallet:,} {CURRENCY_NAME}.",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        # Process the gift
        sender_data["wallet"] = sender_wallet - amount
        update_user_data(interaction.user.id, sender_data)

        receiver_data = get_user_data(user.id)
        receiver_data["wallet"] = receiver_data.get("wallet", 0) + amount
        update_user_data(user.id, receiver_data)

        # Update gift statistics
        if "stats" not in sender_data:
            sender_data["stats"] = {}
        if "stats" not in receiver_data:
            receiver_data["stats"] = {}

        sender_data["stats"]["total_gifted"] = sender_data["stats"].get("total_gifted", 0) + amount
        receiver_data["stats"]["total_received"] = receiver_data["stats"].get("total_received", 0) + amount

        update_user_data(interaction.user.id, sender_data)
        update_user_data(user.id, receiver_data)

        embed = discord.Embed(
            title="🎁 Gift Sent!",
            description=f"{interaction.user.mention} gifted {amount:,} {CURRENCY_NAME} to {user.mention}!",
            color=COLORS["success"]
        )
        embed.add_field(
            name="💝 Generosity",
            value=f"What a kind gesture!",
            inline=False
        )

        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="socialstats", description="View your social economy statistics")
    async def social_stats(self, interaction: discord.Interaction, user: discord.Member = None):
        """View social economy statistics"""
        target = user or interaction.user
        user_data = get_user_data(target.id)
        stats = user_data.get("stats", {})

        embed = discord.Embed(
            title=f"📊 {target.display_name}'s Social Stats",
            color=COLORS["info"]
        )

        # Social economy stats
        total_gifted = stats.get("total_gifted", 0)
        total_received = stats.get("total_received", 0)
        times_robbed = stats.get("times_robbed", 0)
        successful_crimes = stats.get("successful_crimes", 0)

        embed.add_field(
            name="🎁 Gifts Given",
            value=f"{total_gifted:,} {CURRENCY_NAME}",
            inline=True
        )
        embed.add_field(
            name="💝 Gifts Received", 
            value=f"{total_received:,} {CURRENCY_NAME}",
            inline=True
        )
        embed.add_field(
            name="😇 Generosity Score",
            value=f"{total_gifted - total_received:,}",
            inline=True
        )

        # Crime stats
        embed.add_field(
            name="🏴‍☠️ Successful Crimes",
            value=str(successful_crimes),
            inline=True
        )
        embed.add_field(
            name="😢 Times Robbed",
            value=str(times_robbed),
            inline=True
        )

        # Investment stats
        total_invested = stats.get("total_invested", 0)
        total_crypto_traded = stats.get("total_crypto_traded", 0)

        embed.add_field(
            name="📈 Total Stocks Invested",
            value=f"{total_invested:,} {CURRENCY_NAME}",
            inline=True
        )
        embed.add_field(
            name="💎 Total Crypto Traded",
            value=f"{total_crypto_traded:,} {CURRENCY_NAME}",
            inline=True
        )

        await interaction.response.send_message(embed=embed)

async def setup(bot):
    """Load the SocialEconomy cog"""
    await bot.add_cog(SocialEconomyCog(bot))