
"""
Centralized cooldown management system for Discord bot
"""

import discord
from discord.ext import commands
from datetime import datetime, timedelta
from functools import wraps
from typing import Dict, Optional, Callable, Any
from config import COLORS

class CooldownManager:
    def __init__(self):
        self.user_cooldowns: Dict[str, Dict[str, datetime]] = {}
        
        # Default cooldowns by category (in seconds)
        self.default_cooldowns = {
            'default': 5,
            'economy': 300,    # 5 minutes for work, beg, etc.
            'daily': 86400,    # 24 hours
            'gambling': 10,    # 10 seconds
            'crime': 1800,     # 30 minutes
            'banking': 30,     # 30 seconds
            'shop': 5,         # 5 seconds
            'admin': 0         # No cooldown for admin commands
        }

    def get_cooldown_key(self, user_id: int, command: str) -> str:
        """Generate unique key for user-command combination"""
        return f"{user_id}:{command}"

    def is_on_cooldown(self, user_id: int, command: str, category: str = 'default') -> bool:
        """Check if user is on cooldown for specific command"""
        key = self.get_cooldown_key(user_id, command)
        
        if key not in self.user_cooldowns.get(str(user_id), {}):
            return False
            
        last_used = self.user_cooldowns[str(user_id)][command]
        cooldown_time = self.default_cooldowns.get(category, self.default_cooldowns['default'])
        
        return datetime.now() < last_used + timedelta(seconds=cooldown_time)

    def get_remaining_cooldown(self, user_id: int, command: str, category: str = 'default') -> int:
        """Get remaining cooldown time in seconds"""
        key = self.get_cooldown_key(user_id, command)
        
        if key not in self.user_cooldowns.get(str(user_id), {}):
            return 0
            
        last_used = self.user_cooldowns[str(user_id)][command]
        cooldown_time = self.default_cooldowns.get(category, self.default_cooldowns['default'])
        remaining = (last_used + timedelta(seconds=cooldown_time)) - datetime.now()
        
        return max(0, int(remaining.total_seconds()))

    def set_cooldown(self, user_id: int, command: str):
        """Set cooldown for user-command combination"""
        user_id_str = str(user_id)
        
        if user_id_str not in self.user_cooldowns:
            self.user_cooldowns[user_id_str] = {}
            
        self.user_cooldowns[user_id_str][command] = datetime.now()

    def format_time(self, seconds: int) -> str:
        """Format seconds into readable time string"""
        if seconds <= 0:
            return "0 seconds"
            
        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        secs = seconds % 60
        
        parts = []
        if hours > 0:
            parts.append(f"{hours}h")
        if minutes > 0:
            parts.append(f"{minutes}m")
        if secs > 0 and hours == 0:
            parts.append(f"{secs}s")
            
        return " ".join(parts) if parts else "0 seconds"

# Global cooldown manager instance
cooldown_manager = CooldownManager()

def cooldown(category: str = 'default'):
    """Decorator for slash commands with cooldown management"""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(self, interaction: discord.Interaction, *args, **kwargs):
            user_id = interaction.user.id
            command = interaction.command.name
            
            # Check if user is on cooldown
            if cooldown_manager.is_on_cooldown(user_id, command, category):
                remaining = cooldown_manager.get_remaining_cooldown(user_id, command, category)
                
                embed = discord.Embed(
                    title="⏳ Cooldown Active",
                    description=f"You can use `/{command}` again in **{cooldown_manager.format_time(remaining)}**",
                    color=COLORS["warning"]
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return
                
            # Set cooldown and execute command
            cooldown_manager.set_cooldown(user_id, command)
            return await func(self, interaction, *args, **kwargs)
            
        return wrapper
    return decorator

def prefix_cooldown(category: str = 'default'):
    """Decorator for prefix commands with cooldown management"""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(self, ctx, *args, **kwargs):
            user_id = ctx.author.id
            command = ctx.command.name
            
            # Check if user is on cooldown
            if cooldown_manager.is_on_cooldown(user_id, command, category):
                remaining = cooldown_manager.get_remaining_cooldown(user_id, command, category)
                
                embed = discord.Embed(
                    title="⏳ Cooldown Active",
                    description=f"You can use `{ctx.prefix}{command}` again in **{cooldown_manager.format_time(remaining)}**",
                    color=COLORS["warning"]
                )
                await ctx.send(embed=embed, delete_after=remaining if remaining < 60 else 60)
                return
                
            # Set cooldown and execute command
            cooldown_manager.set_cooldown(user_id, command)
            return await func(self, ctx, *args, **kwargs)
            
        return wrapper
    return decorator
