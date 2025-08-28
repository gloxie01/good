"""
Lottery system cog for Discord moderation bot
"""

import discord
from discord import app_commands
from discord.ext import commands, tasks
import random
import string
import json
import aiohttp
from datetime import datetime, timedelta
import asyncio

from config import COLORS, CURRENCY_NAME
from utils.economy import get_user_data, update_user_data

LOTTERY_WEBHOOK_URL = "https://discord.com/api/webhooks/1410503454232678460/cMtpgpiw1VsnTnL-D-MIogA-FKA-A0U3Lk0PsaaJwpJkNGHUBk6OwLQNFKIdjTGkeCeA"
LOTTERY_FILE = "lottery.json"
TICKET_PRICE = 100

class LotterySystemCog(commands.Cog):
    """Weekly lottery system with unique codes"""

    def __init__(self, bot):
        self.bot = bot

        # Check if lottery commands already exist before registering
        existing_commands = [cmd.name for cmd in bot.commands]
        if 'lottery' in existing_commands:
            print("⚠️ Lottery commands already registered, skipping duplicate registration")
            return

        self.lottery_data = self.load_lottery_data()
        self.weekly_lottery_draw.start()

    def cog_unload(self):
        self.weekly_lottery_draw.cancel()

    def load_lottery_data(self) -> dict:
        """Load lottery data from file"""
        try:
            with open(LOTTERY_FILE, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            return {"tickets": {}, "next_draw": None}

    def save_lottery_data(self):
        """Save lottery data to file"""
        with open(LOTTERY_FILE, 'w') as f:
            json.dump(self.lottery_data, f, indent=2)

    def generate_unique_code(self) -> str:
        """Generate a unique 10-character lottery code"""
        while True:
            code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=10))
            if code not in self.lottery_data["tickets"]:
                return code

    def calculate_next_draw_time(self) -> datetime:
        """Calculate next weekly draw time (every Sunday at 8 PM UTC)"""
        now = datetime.now()
        days_ahead = 6 - now.weekday()  # Sunday is 6
        if days_ahead <= 0:  # Target day already happened this week
            days_ahead += 7
        next_draw = now + timedelta(days=days_ahead)
        next_draw = next_draw.replace(hour=20, minute=0, second=0, microsecond=0)
        return next_draw

    @tasks.loop(hours=24)  # Check daily for lottery draw
    async def weekly_lottery_draw(self):
        """Automated weekly lottery draw"""
        try:
            now = datetime.now()
            next_draw_str = self.lottery_data.get("next_draw")

            if not next_draw_str:
                # Set initial draw time
                self.lottery_data["next_draw"] = self.calculate_next_draw_time().isoformat()
                self.save_lottery_data()
                return

            next_draw = datetime.fromisoformat(next_draw_str)

            if now >= next_draw:
                await self.conduct_lottery_draw()

        except Exception as e:
            print(f"Error in weekly_lottery_draw: {e}")

    @weekly_lottery_draw.before_loop
    async def before_weekly_lottery_draw(self):
        await self.bot.wait_until_ready()

    async def conduct_lottery_draw(self):
        """Conduct the weekly lottery draw"""
        tickets = self.lottery_data.get("tickets", {})

        if not tickets:
            # No tickets sold, skip this week
            self.lottery_data["next_draw"] = self.calculate_next_draw_time().isoformat()
            self.save_lottery_data()
            return

        # Pick a random winning code
        winning_code = random.choice(list(tickets.keys()))
        winner_id = tickets[winning_code]

        # Calculate prize pool (70% of ticket sales)
        prize_pool = len(tickets) * TICKET_PRICE * 0.7

        # Award the prize to the winner
        winner_data = get_user_data(winner_id)
        winner_data["wallet"] = winner_data.get("wallet", 0) + int(prize_pool)
        update_user_data(winner_id, winner_data)

        # Send winner announcement to webhook
        await self.announce_winner(winning_code, winner_id, int(prize_pool), len(tickets))

        # Clear lottery data and set next draw
        self.lottery_data = {
            "tickets": {},
            "next_draw": self.calculate_next_draw_time().isoformat()
        }
        self.save_lottery_data()

    async def announce_winner(self, winning_code: str, winner_id: int, prize: int, total_tickets: int):
        """Announce the lottery winner via webhook"""
        try:
            # Get winner info
            try:
                winner = self.bot.get_user(winner_id) or await self.bot.fetch_user(winner_id)
                winner_name = winner.display_name if hasattr(winner, 'display_name') else winner.name
            except:
                winner_name = f"User {winner_id}"

            # Create announcement embed
            embed = {
                "title": "🎟️ WEEKLY LOTTERY WINNER! 🎟️",
                "description": f"**Congratulations to {winner_name}!**",
                "color": 0x00ff00,
                "fields": [
                    {
                        "name": "🏆 Winner",
                        "value": winner_name,
                        "inline": True
                    },
                    {
                        "name": "🎫 Winning Code",
                        "value": f"`{winning_code}`",
                        "inline": True
                    },
                    {
                        "name": "💰 Prize Won",
                        "value": f"{prize:,} {CURRENCY_NAME}",
                        "inline": True
                    },
                    {
                        "name": "📊 Total Tickets",
                        "value": str(total_tickets),
                        "inline": True
                    },
                    {
                        "name": "💵 Total Sales",
                        "value": f"{total_tickets * TICKET_PRICE:,} {CURRENCY_NAME}",
                        "inline": True
                    }
                ],
                "timestamp": datetime.now().isoformat(),
                "footer": {
                    "text": "Next lottery draw in 7 days!"
                }
            }

            webhook_data = {
                "embeds": [embed]
            }

            async with aiohttp.ClientSession() as session:
                async with session.post(LOTTERY_WEBHOOK_URL, json=webhook_data) as resp:
                    if resp.status != 200:
                        print(f"Failed to send lottery announcement: {resp.status}")

        except Exception as e:
            print(f"Error announcing lottery winner: {e}")

    @app_commands.command(name="buyticket", description=f"Buy lottery tickets for {TICKET_PRICE} {CURRENCY_NAME} each")
    @app_commands.describe(amount="Number of tickets to buy (1-10)")
    async def buy_lottery_ticket(self, interaction: discord.Interaction, amount: int = 1):
        """Buy lottery tickets"""
        if amount < 1 or amount > 10:
            embed = discord.Embed(
                title="❌ Invalid Amount",
                description="You can buy 1-10 tickets at a time!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        user_data = get_user_data(interaction.user.id)
        wallet = user_data.get("wallet", 0)
        total_cost = amount * TICKET_PRICE

        if wallet < total_cost:
            embed = discord.Embed(
                title="💰 Insufficient Funds",
                description=f"You need {total_cost:,} {CURRENCY_NAME} to buy {amount} ticket(s)!\nYou have: {wallet:,} {CURRENCY_NAME}",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        await interaction.response.defer(thinking=True)

        # Generate unique codes for each ticket
        codes = []
        for _ in range(amount):
            code = self.generate_unique_code()
            codes.append(code)
            self.lottery_data["tickets"][code] = interaction.user.id

        # Deduct money
        user_data["wallet"] = wallet - total_cost
        update_user_data(interaction.user.id, user_data)

        # Save lottery data
        self.save_lottery_data()

        # Send codes via DM
        try:
            dm_embed = discord.Embed(
                title="🎟️ Lottery Ticket(s) Purchased!",
                description=f"You bought {amount} lottery ticket(s)!",
                color=COLORS["success"]
            )

            code_list = "\n".join([f"`{code}`" for code in codes])
            dm_embed.add_field(
                name="🎫 Your Lottery Codes",
                value=code_list,
                inline=False
            )

            # Calculate next draw time
            next_draw_str = self.lottery_data.get("next_draw")
            if next_draw_str:
                next_draw = datetime.fromisoformat(next_draw_str)
                dm_embed.add_field(
                    name="📅 Next Draw",
                    value=f"<t:{int(next_draw.timestamp())}:F>",
                    inline=False
                )

            dm_embed.set_footer(text="Keep these codes safe! Good luck!")

            await interaction.user.send(embed=dm_embed)

            # Confirm purchase in channel
            embed = discord.Embed(
                title="✅ Tickets Purchased!",
                description=f"{interaction.user.mention} bought {amount} lottery ticket(s) for {total_cost:,} {CURRENCY_NAME}!\n\n🔐 Your lottery codes have been sent to your DMs.",
                color=COLORS["success"]
            )

            total_tickets = len(self.lottery_data["tickets"])
            current_pot = int(total_tickets * TICKET_PRICE * 0.7)
            embed.add_field(
                name="💰 Current Prize Pool",
                value=f"{current_pot:,} {CURRENCY_NAME}",
                inline=True
            )
            embed.add_field(
                name="🎫 Total Tickets Sold",
                value=str(total_tickets),
                inline=True
            )

            await interaction.followup.send(embed=embed)

        except discord.Forbidden:
            # User has DMs disabled
            embed = discord.Embed(
                title="⚠️ DM Failed",
                description=f"Tickets purchased but I couldn't send your codes via DM!\n**Your codes:** {', '.join([f'`{code}`' for code in codes])}\n\nPlease enable DMs for future purchases!",
                color=COLORS["warning"]
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

    @app_commands.command(name="lottery", description="Check lottery information and current prize pool")
    async def lottery_info(self, interaction: discord.Interaction):
        """Display lottery information"""
        tickets = self.lottery_data.get("tickets", {})
        total_tickets = len(tickets)
        current_pot = int(total_tickets * TICKET_PRICE * 0.7)

        # Count user's tickets
        user_tickets = sum(1 for user_id in tickets.values() if user_id == interaction.user.id)

        embed = discord.Embed(
            title="🎟️ Weekly Lottery Information",
            description="Buy tickets for a chance to win big!",
            color=COLORS["purple"]
        )

        embed.add_field(
            name="💰 Current Prize Pool",
            value=f"{current_pot:,} {CURRENCY_NAME}",
            inline=True
        )

        embed.add_field(
            name="🎫 Ticket Price",
            value=f"{TICKET_PRICE:,} {CURRENCY_NAME}",
            inline=True
        )

        embed.add_field(
            name="📊 Total Tickets Sold",
            value=str(total_tickets),
            inline=True
        )

        embed.add_field(
            name="🎫 Your Tickets",
            value=str(user_tickets),
            inline=True
        )

        if user_tickets > 0:
            win_chance = (user_tickets / max(total_tickets, 1)) * 100
            embed.add_field(
                name="🎯 Your Win Chance",
                value=f"{win_chance:.2f}%",
                inline=True
            )

        # Next draw time
        next_draw_str = self.lottery_data.get("next_draw")
        if next_draw_str:
            try:
                next_draw = datetime.fromisoformat(next_draw_str)
                embed.add_field(
                    name="📅 Next Draw",
                    value=f"<t:{int(next_draw.timestamp())}:R>",
                    inline=True
                )
            except:
                pass

        embed.add_field(
            name="ℹ️ How it Works",
            value="• Buy tickets with `/buyticket`\n• Get unique codes via DM\n• 70% of sales go to winner\n• Draw every Sunday 8 PM UTC",
            inline=False
        )

        await interaction.response.send_message(embed=embed)

    @commands.command(name="forcedraw")
    async def force_lottery_draw(self, ctx):
        """Force a lottery draw (owner only)"""
        if ctx.author.id != 959083770886111254:  # Bot owner ID from config
            return

        await self.conduct_lottery_draw()
        await ctx.send("🎟️ Lottery draw conducted!")

async def setup(bot):
    """Load the LotterySystem cog"""
    # Check if lottery commands already exist before adding
    existing_commands = [cmd.name for cmd in bot.tree.get_commands()]
    if 'lottery' not in existing_commands and 'buyticket' not in existing_commands:
        await bot.add_cog(LotterySystemCog(bot))
    else:
        print("⚠️ Lottery commands already registered, skipping cogs.lottery_system")