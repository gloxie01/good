"""
Improved centralized error handling for Discord bot
"""

import discord
from discord.ext import commands
import traceback
import logging
from config import COLORS, BOT_OWNER_ID

logger = logging.getLogger(__name__)

class ImprovedErrorHandler(commands.Cog):
    """Centralized error handling system"""

    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_command_error(self, ctx, error):
        """Handle prefix command errors"""
        # Ignore if already handled
        if hasattr(error, 'handled'):
            return

        # Handle different error types
        if isinstance(error, commands.CommandNotFound):
            return  # Ignore unknown commands

        elif isinstance(error, commands.CommandOnCooldown):
            embed = discord.Embed(
                title="⏳ Cooldown Active",
                description=f"Try again in {error.retry_after:.1f} seconds",
                color=COLORS["warning"]
            )
            try:
                await ctx.send(embed=embed, delete_after=int(error.retry_after))
            except discord.HTTPException:
                pass

        elif isinstance(error, commands.MissingRequiredArgument):
            embed = discord.Embed(
                title="❌ Missing Argument",
                description=f"Missing required argument: `{error.param.name}`\nUse `{ctx.prefix}help {ctx.command}` for usage info.",
                color=COLORS["error"]
            )
            try:
                await ctx.send(embed=embed, delete_after=10)
            except discord.HTTPException:
                pass

        elif isinstance(error, commands.BadArgument):
            embed = discord.Embed(
                title="❌ Invalid Argument",
                description="Please check your input and try again.",
                color=COLORS["error"]
            )
            try:
                await ctx.send(embed=embed, delete_after=10)
            except discord.HTTPException:
                pass

        elif isinstance(error, commands.MissingPermissions):
            perms = ", ".join(error.missing_permissions)
            embed = discord.Embed(
                title="🚫 Missing Permissions",
                description=f"You need: {perms}",
                color=COLORS["error"]
            )
            try:
                await ctx.send(embed=embed, delete_after=10)
            except discord.HTTPException:
                pass

        elif isinstance(error, commands.BotMissingPermissions):
            perms = ", ".join(error.missing_permissions)
            embed = discord.Embed(
                title="🤖 Bot Missing Permissions",
                description=f"I need: {perms}",
                color=COLORS["error"]
            )
            try:
                await ctx.send(embed=embed, delete_after=10)
            except discord.HTTPException:
                pass

        else:
            # Log unexpected errors
            logger.error(f"Unhandled command error: {error}", exc_info=error)

            embed = discord.Embed(
                title="❌ Unexpected Error",
                description="An error occurred while processing your command.",
                color=COLORS["error"]
            )

            # Show details to bot owner
            if ctx.author.id == BOT_OWNER_ID:
                error_msg = str(error)[:1000]
                embed.add_field(name="Error Details", value=f"```{error_msg}```", inline=False)

            try:
                await ctx.send(embed=embed, delete_after=15)
            except discord.HTTPException:
                pass

        error.handled = True

    @commands.Cog.listener()
    async def on_app_command_error(self, interaction: discord.Interaction, error):
        """Handle slash command errors"""
        # Ignore if already handled
        if hasattr(error, 'handled'):
            return

        # Handle different error types
        if isinstance(error, discord.app_commands.CommandOnCooldown):
            embed = discord.Embed(
                title="⏳ Cooldown Active",
                description=f"Try again in {error.retry_after:.1f} seconds",
                color=COLORS["warning"]
            )

        elif isinstance(error, discord.app_commands.MissingPermissions):
            perms = ", ".join(error.missing_permissions)
            embed = discord.Embed(
                title="🚫 Missing Permissions",
                description=f"You need: {perms}",
                color=COLORS["error"]
            )

        elif isinstance(error, discord.app_commands.BotMissingPermissions):
            perms = ", ".join(error.missing_permissions)
            embed = discord.Embed(
                title="🤖 Bot Missing Permissions", 
                description=f"I need: {perms}",
                color=COLORS["error"]
            )

        else:
            # Log unexpected errors
            logger.error(f"Unhandled app command error: {error}", exc_info=error)

            embed = discord.Embed(
                title="❌ Unexpected Error",
                description="An error occurred while processing your command.",
                color=COLORS["error"]
            )

            # Show details to bot owner
            if interaction.user.id == BOT_OWNER_ID:
                error_msg = str(error)[:1000]
                embed.add_field(name="Error Details", value=f"```{error_msg}```", inline=False)

        # Send error message
        try:
            if interaction.response.is_done():
                await interaction.followup.send(embed=embed, ephemeral=True)
            else:
                await interaction.response.send_message(embed=embed, ephemeral=True)
        except discord.HTTPException:
            pass

        error.handled = True

async def setup(bot):
    await bot.add_cog(ImprovedErrorHandler(bot))