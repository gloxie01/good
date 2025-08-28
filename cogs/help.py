"""
Help command cog for Discord moderation bot
"""

import discord
from discord import app_commands
from discord.ext import commands
from config import COLORS, CURRENCY_NAME

class HelpCog(commands.Cog):
    """Help command system"""

    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="help", description="Show all available commands")
    async def help_command(self, interaction: discord.Interaction):
        """Display help information"""
        embed = discord.Embed(
            title="🤖 Bot Commands Help",
            description="Here are all available commands organized by category:",
            color=COLORS["info"]
        )

        # Basic Economy Commands
        economy_commands = [
            "`/balance [user]` - Check balance",
            "`/daily` - Claim daily 500 Roux", 
            "`/work` - Work to earn 100-500 Roux",
            "`/beg` - Beg for 10-100 Roux",
            "`/give <user> <amount>` - Give Roux",
            "`/gamble <amount>` - 45% win chance",
            "`/leaderboard` - View richest users",
            "`/cooldowns` - Check cooldowns"
        ]
        embed.add_field(
            name="💰 **Basic Economy**",
            value="\n".join(economy_commands),
            inline=False
        )

        # Banking & Finance Commands
        banking_commands = [
            "`/deposit <amount>` - Deposit into bank",
            "`/withdraw <amount>` - Withdraw from bank", 
            "`/loan <amount>` - Take a loan with interest",
            "`/bankrepay <amount>` - Repay loan",
            "`/interest` - Earn daily interest",
            "`/bankupgrade` - Upgrade bank storage",
            "`/stocks <amount>` - Invest in stocks",
            "`/crypto <amount>` - Crypto gamble",
            "`/insurance` - Buy protection"
        ]
        embed.add_field(
            name="🏦 **Banking & Finance**",
            value="\n".join(banking_commands),
            inline=False
        )

        # Gambling Commands
        gambling_commands = [
            "`/slots <amount>` - Play slots",
            "`/roulette <amount> <bet>` - Roulette game",
            "`/blackjack <amount>` - Blackjack",
            "`/coinflip <amount> <choice>` - Heads/Tails",
            "`/dice <amount> [target]` - Dice game",
            "`/lottery [tickets]` - Buy tickets (10 Roux)"
        ]
        embed.add_field(
            name="🎰 **Gambling**",
            value="\n".join(gambling_commands),
            inline=False
        )

        # Crime System Commands  
        crime_commands = [
            "`/rob <target>` - Rob another user",
            "`/crime` - Commit a crime",
            "`/jail` - See jailed users",
            "`/bail <target> <amount>` - Pay bail",
            "`/appeal` - Try to escape jail early",
            "`/wanted` - Wanted list",
            "`/blackmarket` - Illegal items",
            "`/safebet` - Reduce robbery risk"
        ]
        embed.add_field(
            name="🔫 **Crime System**",
            value="\n".join(crime_commands),
            inline=False
        )

        # Minigames
        minigame_commands = [
            "`/fishing` - Fish for items/money",
            "`/hunting` - Hunt animals", 
            "`/mining` - Mine for resources",
            "`/farming` - Grow crops",
            "`/dungeon [difficulty]` - Dungeon loot",
            "`/treasure` - Dig for treasure",
            "`/race <bet>` - Racing events",
            "`/casino` - Mini-games in casino"
        ]
        embed.add_field(
            name="🎮 **Minigames**",
            value="\n".join(minigame_commands),
            inline=False
        )

        # Shop & Inventory
        shop_commands = [
            "`/shop` - Browse shop",
            "`/buy <item> [amount]` - Buy item",
            "`/inventory` - Check inventory", 
            "`/sell <item> [amount]` - Sell items",
            "`/use <item>` - Use an item"
        ]
        embed.add_field(
            name="🏪 **Shop & Inventory**",
            value="\n".join(shop_commands),
            inline=False
        )

        # Debt System
        debt_commands = [
            "`/debt` - Check debt",
            "`/debtpay <amount>` - Repay debt",
            "`/bankruptcy` - Declare bankruptcy", 
            "`/debtors` - Debt leaderboard"
        ]
        embed.add_field(
            name="💳 **Debt System**",
            value="\n".join(debt_commands),
            inline=False
        )

        # Social Economy
        social_commands = [
            "`/profile [user]` - View profile",
            "`/rank` - Economy rank",
            "`/achievements` - View achievements",
            "`/trade <user> <offer> <request>` - Trade items",
            "`/gift <user> [amount] [item]` - Gift money/items"
        ]
        embed.add_field(
            name="👥 **Social Economy**",
            value="\n".join(social_commands),
            inline=False
        )

        # Utility Commands
        utility_commands = [
            "`/ping` - Bot latency",
            "`/eightball <question>` - Magic 8-ball",
            "`/insult [target]` - Funny insult",
            "`/compliment [target]` - Compliment",
            "`/botinfo` - Bot info"
        ]
        embed.add_field(
            name="🔧 **Utility**",
            value="\n".join(utility_commands),
            inline=False
        )

        # Admin Commands (if user is admin/owner)
        if interaction.user.guild_permissions.administrator or interaction.user.id == 959083770886111254:
            admin_commands = [
                "`/reload bot` - Reload entire bot (10hr cooldown)",
                "`/adminpay <user> <amount>` - Give money",
                "`/admintake <user> <amount>` - Take money",
                "`/adminreset <user>` - Reset economy",
                "`/kick <member> [reason]` - Kick member",
                "`/ban <member> [reason]` - Ban member",
                "`/clear <amount>` - Delete messages"
            ]
            embed.add_field(
                name="⚙️ **Admin Commands**",
                value="\n".join(admin_commands),
                inline=False
            )

        embed.add_field(
            name="ℹ️ **Important Info**",
            value=f"• Currency: {CURRENCY_NAME}\n• Work income goes to debt first\n• Lottery draws every Sunday 8 PM UTC\n• Debt accumulates 5% daily interest\n• Failed crimes have penalties",
            inline=False
        )

        embed.set_footer(text="Use /help to see this menu anytime!")
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @commands.command(name="help")
    async def help_prefix(self, ctx):
        """Help command for prefix usage"""
        embed = discord.Embed(
            title="🤖 Bot Commands Help",
            description="Most commands are available as slash commands (/command) for better functionality!",
            color=COLORS["info"]
        )
        embed.add_field(
            name="💡 **Tip**",
            value="Use `/help` (slash command) to see the complete command list with all categories!",
            inline=False
        )
        embed.set_footer(text="Use /help to see the full command menu!")
        await ctx.send(embed=embed)

async def setup(bot):
    """Load the Help cog"""
    await bot.add_cog(HelpCog(bot))