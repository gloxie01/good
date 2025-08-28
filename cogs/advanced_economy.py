"""
Advanced economy commands including debt system, gambling, and more
"""

import discord
from discord import app_commands
from discord.ext import commands
import random
from datetime import datetime, timedelta
import json
import math
import aiohttp
import asyncio

from config import COLORS, CURRENCY_NAME
from utils.economy import (
    get_user_data, update_user_data, can_afford, deduct_money
)
from utils.cooldowns import (
    check_cooldown, get_cooldown_remaining, format_time
)

# Lottery configuration
LOTTERY_FILE = "lottery.json"
LOTTERY_CODE_LENGTH = 10



# Lottery functionality moved to dedicated lottery_system.py cog

ROB_COOLDOWN = 3600 # 1 hour cooldown for rob command
ROB_SUCCESS_CHANCE_BASE = 0.7 # Base success chance

DEBT_LOAN_MAX_MULTIPLIER = 5 # Max loan is 5x user's current balance
DEBT_LOAN_DURATION_DAYS = 7
DEBT_INTEREST_RATE = 0.05 # 5% daily interest
DEBT_PENALTY_MULTIPLIER = 1.5 # Penalty for not repaying on time

CHAT_REWARD_ENABLED = True
INVITE_REWARD_ENABLED = True

class AdvancedEconomyCog(commands.Cog):
    """Advanced economy features including debt system"""

    def __init__(self, bot):
        self.bot = bot
        self.load_lottery_codes()
        self.check_debt_loop_task = None # Initialize task attribute

    def load_lottery_codes(self):
        """Loads lottery codes from lottery.json"""
        try:
            with open(LOTTERY_FILE, 'r') as f:
                self.lottery_codes = json.load(f)
        except FileNotFoundError:
            self.lottery_codes = {"codes": [], "winning_code": None}
        except json.JSONDecodeError:
            print(f"Error decoding {LOTTERY_FILE}. Starting with empty lottery.")
            self.lottery_codes = {"codes": [], "winning_code": None}

    def save_lottery_codes(self):
        """Saves lottery codes to lottery.json"""
        with open(LOTTERY_FILE, 'w') as f:
            json.dump(self.lottery_codes, f, indent=4)

    def generate_unique_code(self):
        """Generates a unique 10-character alphanumeric code"""
        characters = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
        code = "".join(random.choice(characters) for _ in range(LOTTERY_CODE_LENGTH))
        # Ensure code is unique among existing codes
        while code in self.lottery_codes["codes"]:
            code = "".join(random.choice(characters) for _ in range(LOTTERY_CODE_LENGTH))
        return code

    async def announce_lottery_winner(self):
        """Picks a winning code and announces it via webhook"""
        if not self.lottery_codes["codes"]:
            print("No lottery tickets bought, no winner to announce.")
            return

        self.lottery_codes["winning_code"] = random.choice(self.lottery_codes["codes"])
        self.save_lottery_codes()

        webhook_url = "https://discord.com/api/webhooks/1410503454232678460/cMtpgpiw1VsnTnL-D-MIogA-FKA-A0U3Lk0PsaaJwpJkNGHUBk6OwLQNFKIdjTGkeCeA"
        async with aiohttp.ClientSession() as session:
            payload = {
                "content": f"@everyone The winning lottery code is: **`{self.lottery_codes['winning_code']}`**"
            }
            try:
                async with session.post(webhook_url, json=payload) as resp:
                    if resp.status != 204: # Discord webhooks return 204 on success
                        print(f"Failed to send lottery announcement to webhook. Status: {resp.status}")
            except aiohttp.ClientConnectorError as e:
                print(f"Connection error when sending lottery announcement: {e}")
            except Exception as e:
                print(f"An unexpected error occurred during webhook post: {e}")


        print(f"Announced lottery winner: {self.lottery_codes['winning_code']}")

        # Clear lottery codes after announcement
        self.lottery_codes = {"codes": [], "winning_code": None}
        self.save_lottery_codes()

    async def check_and_process_debts(self):
        """Periodically checks for overdue debts and processes them."""
        import os
        import json

        try:
            # Load economy data to check all users with debt
            if os.path.exists("economy_data.json"):
                with open("economy_data.json", "r") as f:
                    all_data = json.load(f)

                processed_count = 0
                for user_id_str, user_data in all_data.items():
                    # Ensure user_data is a dictionary
                    if not isinstance(user_data, dict):
                        continue

                    debt_info = user_data.get("debt", {})
                    # Ensure debt_info is a dictionary
                    if not isinstance(debt_info, dict):
                        continue

                    current_debt = debt_info.get("amount", 0)
                    repayment_due_str = debt_info.get("repayment_due")

                    if current_debt > 0 and repayment_due_str:
                        try:
                            repayment_deadline = datetime.fromisoformat(repayment_due_str)
                            if datetime.now() > repayment_deadline:
                                penalty_multiplier = debt_info.get("penalty_multiplier", DEBT_PENALTY_MULTIPLIER)
                                penalty = current_debt * (penalty_multiplier - 1)
                                total_owed = current_debt + penalty

                                current_balance = user_data.get("wallet", 0)
                                if current_balance >= total_owed:
                                    # Can fully repay
                                    user_data["wallet"] = current_balance - total_owed
                                    user_data["debt"] = {}
                                    print(f"Auto-repaid debt for user {user_id_str}: {total_owed} {CURRENCY_NAME}")
                                else:
                                    # Partial payment or go negative
                                    user_data["wallet"] = current_balance - total_owed
                                    if user_data["wallet"] < 0:
                                        print(f"User {user_id_str} went into negative balance: {user_data['wallet']} {CURRENCY_NAME}")
                                    user_data["debt"] = {}

                                user_data["last_debt_action"] = datetime.now().isoformat()
                                update_user_data(int(user_id_str), user_data)
                                processed_count += 1
                        except ValueError:
                            # Invalid date format, skip
                            continue

                if processed_count > 0:
                    print(f"Processed {processed_count} overdue debts")
                else:
                    print("No overdue debts found")
            else:
                print("No economy data file found")
        except Exception as e:
            print(f"Error checking debts: {e}")


    async def debt_checker_loop(self):
        """Background task to check debts every hour"""
        import asyncio
        await self.bot.wait_until_ready()
        while not self.bot.is_closed():
            try:
                await self.check_and_process_debts()
                await asyncio.sleep(3600)  # Check every hour
            except Exception as e:
                print(f"Error in debt checker loop: {e}")
                await asyncio.sleep(3600)  # Continue checking even if error occurs

    @commands.Cog.listener()
    async def on_ready(self):
        """Bot is ready, start periodic tasks."""
        if not self.check_debt_loop_task or self.check_debt_loop_task.done():
            self.check_debt_loop_task = self.bot.loop.create_task(self.debt_checker_loop())
            print("✅ Debt checking task started - checking every hour")

    



    @app_commands.command(name="repay", description="Repay your loan")
    @app_commands.describe(amount="Amount to repay")
    async def repay_loan(self, interaction: discord.Interaction, amount: int):
        """Repay a loan"""
        user_id = interaction.user.id
        user_data = get_user_data(user_id)

        debt_info = user_data.get("debt", {})
        current_debt = debt_info.get("amount", 0)
        repayment_due_str = debt_info.get("repayment_due")

        if current_debt <= 0 or not repayment_due_str:
            embed = discord.Embed(
                title="❌ No Debt",
                description="You currently have no outstanding loans.",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        repayment_deadline = datetime.fromisoformat(repayment_due_str)
        time_left = repayment_deadline - datetime.now()

        # Calculate amount owed, including potential penalties if overdue
        owed_amount = current_debt
        penalty_message = ""
        embed_title = "💸 Loan Repayment"
        embed_color = COLORS["success"]

        if time_left.total_seconds() < 0: # Debt is overdue
            penalty = current_debt * debt_info.get("penalty_multiplier", 1.0) - current_debt
            owed_amount += penalty
            embed_title = "❌ Overdue Repayment!"
            embed_color = COLORS["error"]
            penalty_message = f"\n\nYour loan is overdue! A penalty of {penalty:,.0f} {CURRENCY_NAME} has been added."

        if amount < 0:
            embed = discord.Embed(
                title="❌ Invalid Amount",
                description="Repayment amount must be positive.",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        if amount > user_data.get("wallet", 0):
            embed = discord.Embed(
                title="💰 Insufficient Funds",
                description=f"You don't have enough {CURRENCY_NAME} in your wallet to repay.",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        if amount > owed_amount:
            embed = discord.Embed(
                title="❌ Overpayment",
                description=f"You are trying to repay more than you owe ({owed_amount:,.0f} {CURRENCY_NAME}). Please repay exactly {owed_amount:,.0f} {CURRENCY_NAME}.",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        # Process repayment
        user_data["wallet"] -= amount
        user_data["debt"]["amount"] -= amount

        if user_data["debt"]["amount"] <= 0: # Full repayment
            embed = discord.Embed(
                title="✅ Loan Fully Repaid!",
                description=f"You have successfully repaid your loan.{penalty_message}",
                color=embed_color
            )
            user_data["debt"] = {} # Clear debt
        else: # Partial repayment
            embed = discord.Embed(
                title=embed_title,
                description=f"You have repaid {amount:,.0f} {CURRENCY_NAME}. Remaining debt: {user_data['debt']['amount']:,.0f} {CURRENCY_NAME}.{penalty_message}",
                color=embed_color
            )

        user_data["last_debt_action"] = datetime.now().isoformat() # Log last action
        update_user_data(user_id, user_data)

        await interaction.response.send_message(embed=embed)


    @app_commands.command(name="debt", description="Check your debt status")
    async def debt_status(self, interaction: discord.Interaction):
        """Check loan status"""
        user_id = interaction.user.id
        user_data = get_user_data(user_id)
        debt_info = user_data.get("debt", {})

        # Handle both dict and int debt formats
        if isinstance(debt_info, dict):
            current_debt = debt_info.get("amount", 0)
        else:
            current_debt = debt_info if isinstance(debt_info, (int, float)) else 0

        repayment_due_str = debt_info.get("repayment_due") if isinstance(debt_info, dict) else None

        if current_debt <= 0 or not repayment_due_str:
            embed = discord.Embed(
                title="😌 No Outstanding Debt",
                description="You have no active loans.",
                color=COLORS["info"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        repayment_deadline = datetime.fromisoformat(repayment_due_str)
        time_left = repayment_deadline - datetime.now()

        embed = discord.Embed(
            title="💳 Your Loan Status",
            color=COLORS["info"]
        )

        embed.add_field(name="Current Debt", value=f"{current_debt:,.0f} {CURRENCY_NAME}", inline=True)
        embed.add_field(name="Repayment Due", value=f"{repayment_deadline.strftime('%Y-%m-%d %H:%M')}", inline=True)

        if time_left.total_seconds() < 0:
            # Calculate penalty if overdue
            penalty_amount = current_debt * debt_info.get("penalty_multiplier", 1.0) - current_debt
            total_owed = current_debt + penalty_amount
            embed.add_field(name="Status", value="**OVERDUE!**", inline=False)
            embed.add_field(name="Penalty Added", value=f"{penalty_amount:,.0f} {CURRENCY_NAME}", inline=True)
            embed.add_field(name="Total Owed", value=f"{total_owed:,.0f} {CURRENCY_NAME}", inline=True)
        else:
            days_left = math.ceil(time_left.total_seconds() / (24 * 3600))
            hours_left = math.ceil(time_left.total_seconds() / 3600)
            minutes_left = math.ceil(time_left.total_seconds() / 60)

            time_remaining_str = ""
            if days_left > 0:
                time_remaining_str = f"{days_left} days"
            elif hours_left > 0:
                time_remaining_str = f"{hours_left} hours"
            elif minutes_left > 0:
                time_remaining_str = f"{minutes_left} minutes"
            else:
                time_remaining_str = "Due very soon!"

            embed.add_field(name="Time Remaining", value=time_remaining_str, inline=False)
            embed.add_field(name="Total Owed", value=f"{current_debt:,.0f} {CURRENCY_NAME}", inline=True)


        embed.set_footer(text="Use `/repay` to make a payment.")
        await interaction.response.send_message(embed=embed, ephemeral=True)










    @commands.Cog.listener()
    async def on_message(self, message):
        """Handles chat rewards"""
        if not CHAT_REWARD_ENABLED or message.author.bot or message.guild is None:
            return

        user_id = message.author.id
        user_data = get_user_data(user_id)

        # Basic chat reward logic (can be expanded)
        reward_amount = random.randint(1, 5) # Small random reward
        user_data["wallet"] = user_data.get("wallet", 0) + reward_amount
        update_user_data(user_id, user_data)

        # Log chat activity (optional, could be in a separate logging system)
        print(f"User {message.author.name} chatted and earned {reward_amount} {CURRENCY_NAME}.")

    # Placeholder for invite tracking and rewards. This requires listening to guild join events
    # and potentially using Discord's vanity URL or invite tracker features if available via API.
    # A full implementation would involve storing invite codes, tracking who invited whom, etc.

async def setup(bot):
    """Load the AdvancedEconomy cog"""
    await bot.add_cog(AdvancedEconomyCog(bot))