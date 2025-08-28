"""
Moderation commands cog for the Discord moderation bot
"""

import discord
from discord import app_commands
from discord.ext import commands
from datetime import datetime, timedelta
from config import COLORS, MAX_REASON_LENGTH
from utils.permissions import check_admin_permissions

class ModerationCog(commands.Cog):
    """Moderation commands for server management"""

    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="kick", description="Kick a member from the server")
    async def kick(self, interaction: discord.Interaction, member: discord.Member, reason: str = "No reason provided"):
        """Kick a member"""
        if not await check_admin_permissions(interaction):
            embed = discord.Embed(
                title="❌ Access Denied",
                description="You don't have permission to kick members!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        if len(reason) > MAX_REASON_LENGTH:
            await interaction.response.send_message(f"❌ Reason too long! Maximum {MAX_REASON_LENGTH} characters.", ephemeral=True)
            return

        if member.top_role >= interaction.user.top_role and interaction.user.id != interaction.guild.owner.id:
            embed = discord.Embed(
                title="❌ Insufficient Permissions",
                description="You cannot kick someone with equal or higher role!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        try:
            await member.kick(reason=f"Kicked by {interaction.user}: {reason}")

            embed = discord.Embed(
                title="👢 Member Kicked",
                description=f"**{member}** has been kicked from the server.",
                color=COLORS["moderation"]
            )
            embed.add_field(name="Reason", value=reason, inline=False)
            embed.add_field(name="Moderator", value=interaction.user.mention, inline=True)
            embed.timestamp = datetime.now()

            await interaction.response.send_message(embed=embed)

        except discord.Forbidden:
            embed = discord.Embed(
                title="❌ Permission Error",
                description="I don't have permission to kick this member!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
        except Exception as e:
            embed = discord.Embed(
                title="❌ Error",
                description=f"Failed to kick member: {str(e)}",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="ban", description="Ban a member from the server")
    async def ban(self, interaction: discord.Interaction, member: discord.Member, reason: str = "No reason provided"):
        """Ban a member"""
        if not await check_admin_permissions(interaction):
            embed = discord.Embed(
                title="❌ Access Denied",
                description="You don't have permission to ban members!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        if len(reason) > MAX_REASON_LENGTH:
            await interaction.response.send_message(f"❌ Reason too long! Maximum {MAX_REASON_LENGTH} characters.", ephemeral=True)
            return

        if member.top_role >= interaction.user.top_role and interaction.user.id != interaction.guild.owner.id:
            embed = discord.Embed(
                title="❌ Insufficient Permissions",
                description="You cannot ban someone with equal or higher role!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        try:
            await member.ban(reason=f"Banned by {interaction.user}: {reason}")

            embed = discord.Embed(
                title="🔨 Member Banned",
                description=f"**{member}** has been banned from the server.",
                color=COLORS["moderation"]
            )
            embed.add_field(name="Reason", value=reason, inline=False)
            embed.add_field(name="Moderator", value=interaction.user.mention, inline=True)
            embed.timestamp = datetime.now()

            await interaction.response.send_message(embed=embed)

        except discord.Forbidden:
            embed = discord.Embed(
                title="❌ Permission Error",
                description="I don't have permission to ban this member!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
        except Exception as e:
            embed = discord.Embed(
                title="❌ Error",
                description=f"Failed to ban member: {str(e)}",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="timeout", description="Timeout a member")
    async def timeout(self, interaction: discord.Interaction, member: discord.Member, duration: int, reason: str = "No reason provided"):
        """Timeout a member"""
        if not await check_admin_permissions(interaction):
            embed = discord.Embed(
                title="❌ Access Denied",
                description="You don't have permission to timeout members!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        if duration < 1 or duration > 10080:  # Max 7 days
            await interaction.response.send_message("❌ Duration must be between 1 and 10080 minutes (7 days)!", ephemeral=True)
            return

        if len(reason) > MAX_REASON_LENGTH:
            await interaction.response.send_message(f"❌ Reason too long! Maximum {MAX_REASON_LENGTH} characters.", ephemeral=True)
            return

        if member.top_role >= interaction.user.top_role and interaction.user.id != interaction.guild.owner.id:
            embed = discord.Embed(
                title="❌ Insufficient Permissions",
                description="You cannot timeout someone with equal or higher role!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        try:
            timeout_until = datetime.now() + timedelta(minutes=duration)
            await member.timeout(timeout_until, reason=f"Timed out by {interaction.user}: {reason}")

            embed = discord.Embed(
                title="⏰ Member Timed Out",
                description=f"**{member}** has been timed out for {duration} minutes.",
                color=COLORS["moderation"]
            )
            embed.add_field(name="Reason", value=reason, inline=False)
            embed.add_field(name="Duration", value=f"{duration} minutes", inline=True)
            embed.add_field(name="Moderator", value=interaction.user.mention, inline=True)
            embed.timestamp = datetime.now()

            await interaction.response.send_message(embed=embed)

        except discord.Forbidden:
            embed = discord.Embed(
                title="❌ Permission Error",
                description="I don't have permission to timeout this member!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
        except Exception as e:
            embed = discord.Embed(
                title="❌ Error",
                description=f"Failed to timeout member: {str(e)}",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="unban", description="Unban a user from the server")
    async def unban(self, interaction: discord.Interaction, user_id: str, reason: str = "No reason provided"):
        """Unban a user"""
        if not await check_admin_permissions(interaction):
            embed = discord.Embed(
                title="❌ Access Denied",
                description="You don't have permission to unban members!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        try:
            user_id = int(user_id)
            user = await self.bot.fetch_user(user_id)

            await interaction.guild.unban(user, reason=f"Unbanned by {interaction.user}: {reason}")

            embed = discord.Embed(
                title="✅ Member Unbanned",
                description=f"**{user}** has been unbanned from the server.",
                color=COLORS["success"]
            )
            embed.add_field(name="Reason", value=reason, inline=False)
            embed.add_field(name="Moderator", value=interaction.user.mention, inline=True)
            embed.timestamp = datetime.now()

            await interaction.response.send_message(embed=embed)

        except ValueError:
            await interaction.response.send_message("❌ Invalid user ID!", ephemeral=True)
        except discord.NotFound:
            await interaction.response.send_message("❌ User not found or not banned!", ephemeral=True)
        except discord.Forbidden:
            embed = discord.Embed(
                title="❌ Permission Error",
                description="I don't have permission to unban members!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
        except Exception as e:
            embed = discord.Embed(
                title="❌ Error",
                description=f"Failed to unban user: {str(e)}",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="clear", description="Clear messages from the channel")
    async def clear(self, interaction: discord.Interaction, amount: int):
        """Clear messages"""
        if not await check_admin_permissions(interaction):
            embed = discord.Embed(
                title="❌ Access Denied",
                description="You don't have permission to clear messages!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        if amount < 1 or amount > 100:
            await interaction.response.send_message("❌ Amount must be between 1 and 100!", ephemeral=True)
            return

        try:
            deleted = await interaction.channel.purge(limit=amount)

            embed = discord.Embed(
                title="🧹 Messages Cleared",
                description=f"Successfully deleted {len(deleted)} messages.",
                color=COLORS["success"]
            )
            embed.add_field(name="Moderator", value=interaction.user.mention, inline=True)
            embed.timestamp = datetime.now()

            await interaction.response.send_message(embed=embed, delete_after=5)

        except discord.Forbidden:
            embed = discord.Embed(
                title="❌ Permission Error",
                description="I don't have permission to delete messages!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
        except Exception as e:
            embed = discord.Embed(
                title="❌ Error",
                description=f"Failed to clear messages: {str(e)}",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)

async def setup(bot):
    """Load the Moderation cog"""
    await bot.add_cog(ModerationCog(bot))