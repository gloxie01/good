
"""
Admin commands cog for Discord moderation bot
"""

import discord
from discord import app_commands
from discord.ext import commands
from datetime import datetime, timedelta
import os
import sys

from config import COLORS, BOT_OWNER_ID

class AdminCommandsCog(commands.Cog):
    """Admin-only commands"""

    def __init__(self, bot):
        self.bot = bot
        self.reload_cooldowns = {}  # {user_id: last_reload_time}
        self.RELOAD_COOLDOWN_HOURS = 10

    def _check_reload_cooldown(self, user_id: int) -> tuple[bool, int]:
        """Check if user can use reload command"""
        if user_id not in self.reload_cooldowns:
            return True, 0
            
        last_reload = self.reload_cooldowns[user_id]
        time_since = datetime.now() - last_reload
        cooldown_remaining = timedelta(hours=self.RELOAD_COOLDOWN_HOURS) - time_since
        
        if cooldown_remaining.total_seconds() <= 0:
            return True, 0
        else:
            return False, int(cooldown_remaining.total_seconds())

    @commands.command(name="reload")
    async def reload_bot_prefix(self, ctx, target: str = None):
        """Reload the entire bot (prefix command)"""
        if ctx.author.id != BOT_OWNER_ID:
            embed = discord.Embed(
                title="❌ Permission Denied",
                description="Only the bot owner can use this command!",
                color=COLORS["error"]
            )
            await ctx.send(embed=embed)
            return

        if target != "bot":
            embed = discord.Embed(
                title="❓ Usage",
                description="Use `!reload bot` to reload the entire bot.",
                color=COLORS["info"]
            )
            await ctx.send(embed=embed)
            return

        # Check cooldown
        can_reload, cooldown_remaining = self._check_reload_cooldown(ctx.author.id)
        if not can_reload:
            hours_remaining = cooldown_remaining // 3600
            minutes_remaining = (cooldown_remaining % 3600) // 60
            embed = discord.Embed(
                title="⏳ Reload Cooldown",
                description=f"You can reload the bot again in {hours_remaining}h {minutes_remaining}m",
                color=COLORS["warning"]
            )
            await ctx.send(embed=embed)
            return

        # Start reload process
        embed = discord.Embed(
            title="🔄 Reloading Bot",
            description="Starting bot reload process...",
            color=COLORS["info"]
        )
        msg = await ctx.send(embed=embed)

        try:
            # Record reload time
            self.reload_cooldowns[ctx.author.id] = datetime.now()
            
            # Reload all cogs
            cogs_to_reload = [
                "cogs.basic_commands",
                "cogs.moderation",
                "cogs.whitelist",
                "cogs.economy",
                "cogs.banking",
                "cogs.shop",
                "cogs.admin_economy",
                "cogs.advanced_economy",
                "cogs.invites",
                "cogs.chat_rewards",
                "cogs.gambling",
                "cogs.crime_system",
                "cogs.crime_extended",
                "cogs.social_economy",
                "cogs.minigames",
                "cogs.minigames_extended",
                "cogs.debt_system",
                "cogs.admin_commands",
                "cogs.lottery_system",
                "cogs.error",
                "cogs.help",
            ]

            reloaded_cogs = []
            failed_cogs = []

            for cog in cogs_to_reload:
                try:
                    await self.bot.reload_extension(cog)
                    reloaded_cogs.append(cog.split('.')[-1])
                except Exception as e:
                    failed_cogs.append(f"{cog.split('.')[-1]}: {str(e)[:50]}")

            # Sync slash commands
            try:
                synced = await self.bot.tree.sync()
                sync_status = f"✅ Synced {len(synced)} slash commands"
            except Exception as e:
                sync_status = f"❌ Failed to sync slash commands: {str(e)[:50]}"

            # Update the message with results
            embed = discord.Embed(
                title="🔄 Bot Reload Complete",
                color=COLORS["success"] if not failed_cogs else COLORS["warning"]
            )

            if reloaded_cogs:
                embed.add_field(
                    name="✅ Successfully Reloaded",
                    value="\n".join(reloaded_cogs[:10]) + ("..." if len(reloaded_cogs) > 10 else ""),
                    inline=False
                )

            if failed_cogs:
                embed.add_field(
                    name="❌ Failed to Reload",
                    value="\n".join(failed_cogs[:5]) + ("..." if len(failed_cogs) > 5 else ""),
                    inline=False
                )

            embed.add_field(
                name="🔄 Slash Commands",
                value=sync_status,
                inline=False
            )

            embed.set_footer(text=f"Next reload available in {self.RELOAD_COOLDOWN_HOURS} hours")
            await msg.edit(embed=embed)

        except Exception as e:
            embed = discord.Embed(
                title="❌ Reload Failed",
                description=f"An error occurred during reload: {str(e)[:500]}",
                color=COLORS["error"]
            )
            await msg.edit(embed=embed)

    @app_commands.command(name="reload", description="Reload the entire bot (admin only)")
    @app_commands.describe(target="What to reload (use 'bot')")
    async def reload_bot_slash(self, interaction: discord.Interaction, target: str):
        """Reload the entire bot (slash command)"""
        if interaction.user.id != BOT_OWNER_ID:
            embed = discord.Embed(
                title="❌ Permission Denied",
                description="Only the bot owner can use this command!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        if target != "bot":
            embed = discord.Embed(
                title="❓ Usage",
                description="Use `/reload bot` to reload the entire bot.",
                color=COLORS["info"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        # Check cooldown
        can_reload, cooldown_remaining = self._check_reload_cooldown(interaction.user.id)
        if not can_reload:
            hours_remaining = cooldown_remaining // 3600
            minutes_remaining = (cooldown_remaining % 3600) // 60
            embed = discord.Embed(
                title="⏳ Reload Cooldown",
                description=f"You can reload the bot again in {hours_remaining}h {minutes_remaining}m",
                color=COLORS["warning"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        await interaction.response.defer(thinking=True)

        try:
            # Record reload time
            self.reload_cooldowns[interaction.user.id] = datetime.now()
            
            # Reload all cogs
            cogs_to_reload = [
                "cogs.basic_commands",
                "cogs.moderation",
                "cogs.whitelist",
                "cogs.economy",
                "cogs.banking",
                "cogs.shop",
                "cogs.admin_economy",
                "cogs.advanced_economy",
                "cogs.invites",
                "cogs.chat_rewards",
                "cogs.gambling",
                "cogs.crime_system",
                "cogs.crime_extended",
                "cogs.social_economy",
                "cogs.minigames",
                "cogs.minigames_extended",
                "cogs.debt_system",
                "cogs.admin_commands",
                "cogs.lottery_system",
                "cogs.error",
                "cogs.help",
            ]

            reloaded_cogs = []
            failed_cogs = []

            for cog in cogs_to_reload:
                try:
                    await self.bot.reload_extension(cog)
                    reloaded_cogs.append(cog.split('.')[-1])
                except Exception as e:
                    failed_cogs.append(f"{cog.split('.')[-1]}: {str(e)[:50]}")

            # Sync slash commands
            try:
                synced = await self.bot.tree.sync()
                sync_status = f"✅ Synced {len(synced)} slash commands"
            except Exception as e:
                sync_status = f"❌ Failed to sync slash commands: {str(e)[:50]}"

            # Create result embed
            embed = discord.Embed(
                title="🔄 Bot Reload Complete",
                color=COLORS["success"] if not failed_cogs else COLORS["warning"]
            )

            if reloaded_cogs:
                embed.add_field(
                    name="✅ Successfully Reloaded",
                    value="\n".join(reloaded_cogs[:10]) + ("..." if len(reloaded_cogs) > 10 else ""),
                    inline=False
                )

            if failed_cogs:
                embed.add_field(
                    name="❌ Failed to Reload",
                    value="\n".join(failed_cogs[:5]) + ("..." if len(failed_cogs) > 5 else ""),
                    inline=False
                )

            embed.add_field(
                name="🔄 Slash Commands",
                value=sync_status,
                inline=False
            )

            embed.set_footer(text=f"Next reload available in {self.RELOAD_COOLDOWN_HOURS} hours")
            await interaction.followup.send(embed=embed)

        except Exception as e:
            embed = discord.Embed(
                title="❌ Reload Failed",
                description=f"An error occurred during reload: {str(e)[:500]}",
                color=COLORS["error"]
            )
            await interaction.followup.send(embed=embed)

async def setup(bot):
    """Load the AdminCommands cog"""
    await bot.add_cog(AdminCommandsCog(bot))
