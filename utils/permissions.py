
"""
Permission utilities for Discord bot
"""

import discord
from discord.ext import commands
from functools import wraps
from config import ADMIN_ROLE_ID, BOT_OWNER_ID, COLORS

def is_admin():
    """Check if user has admin permissions (for prefix commands)"""
    async def predicate(ctx):
        if ctx.author.id == BOT_OWNER_ID:
            return True

        if hasattr(ctx.author, 'roles'):
            admin_role = discord.utils.get(ctx.author.roles, id=ADMIN_ROLE_ID)
            if admin_role:
                return True

        return ctx.author.guild_permissions.administrator

    return commands.check(predicate)

def require_admin_role(func):
    """Decorator for slash commands requiring admin role"""
    @wraps(func)
    async def wrapper(self, interaction: discord.Interaction, *args, **kwargs):
        # Check if user is bot owner
        if interaction.user.id == BOT_OWNER_ID:
            return await func(self, interaction, *args, **kwargs)

        # Check if user has admin role
        if hasattr(interaction.user, 'roles'):
            admin_role = discord.utils.get(interaction.user.roles, id=ADMIN_ROLE_ID)
            if admin_role:
                return await func(self, interaction, *args, **kwargs)

        # Check if user has administrator permission
        if interaction.user.guild_permissions.administrator:
            return await func(self, interaction, *args, **kwargs)

        # User doesn't have permission
        embed = discord.Embed(
            title="❌ Permission Denied",
            description="You need administrator permissions to use this command.",
            color=COLORS["error"]
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)
        return None

    return wrapper

def is_admin_or_owner(user_id: int, user_roles: list = None, user_permissions = None) -> bool:
    """Check if user is admin or bot owner"""
    if user_id == BOT_OWNER_ID:
        return True

    if user_roles:
        admin_role_ids = [role.id for role in user_roles]
        if ADMIN_ROLE_ID in admin_role_ids:
            return True

    if user_permissions and hasattr(user_permissions, 'administrator'):
        return user_permissions.administrator

    return False

async def check_admin_permissions(interaction: discord.Interaction) -> bool:
    """Check if user has admin permissions (for interaction objects)"""
    if interaction.user.id == BOT_OWNER_ID:
        return True

    if hasattr(interaction.user, 'roles'):
        admin_role = discord.utils.get(interaction.user.roles, id=ADMIN_ROLE_ID)
        if admin_role:
            return True

    return interaction.user.guild_permissions.administrator

def require_permissions(*perms):
    """Decorator for commands requiring specific permissions"""
    def decorator(func):
        @wraps(func)
        async def wrapper(self, interaction: discord.Interaction, *args, **kwargs):
            # Check if user is bot owner
            if interaction.user.id == BOT_OWNER_ID:
                return await func(self, interaction, *args, **kwargs)

            # Check permissions
            user_perms = interaction.user.guild_permissions
            missing_perms = []

            for perm in perms:
                if not getattr(user_perms, perm, False):
                    missing_perms.append(perm)

            if missing_perms:
                pretty_missing = ", ".join(missing_perms).replace("_", " ").title()
                embed = discord.Embed(
                    title="❌ Permission Denied",
                    description=f"You are missing the following permission(s): **{pretty_missing}**",
                    color=COLORS["error"]
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return None

            return await func(self, interaction, *args, **kwargs)
        return wrapper
    return decorator

def is_bot_higher_role(bot_member: discord.Member, target: discord.Member) -> bool:
    """Check if bot's highest role is higher than target's highest role"""
    if not bot_member.top_role or not target.top_role:
        return False
    return bot_member.top_role > target.top_role

def is_user_higher_role(user: discord.Member, target: discord.Member) -> bool:
    """Check if user's highest role is higher than target's highest role"""
    if user.id == target.guild.owner_id:
        return True
    if not user.top_role or not target.top_role:
        return False
    return user.top_role > target.top_role
