"""
Jail system for Discord bot
"""

import json
import os
from datetime import datetime, timedelta
from functools import wraps
import discord
from config import COLORS

JAIL_FILE = "jail_data.json"

def load_jail_data():
    """Load jail data from file"""
    if os.path.exists(JAIL_FILE):
        try:
            with open(JAIL_FILE, 'r') as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_jail_data(data):
    """Save jail data to file"""
    try:
        with open(JAIL_FILE, 'w') as f:
            json.dump(data, f, indent=2)
        return True
    except:
        return False

def is_jailed(user_id):
    """Check if user is currently jailed"""
    jail_data = load_jail_data()
    user_str = str(user_id)

    if user_str not in jail_data:
        return False

    # Check if jail time has expired
    release_time = datetime.fromisoformat(jail_data[user_str]["release_time"])
    if datetime.now() >= release_time:
        # Remove expired jail entry
        del jail_data[user_str]
        save_jail_data(jail_data)
        return False

    return True

def jail_user(user_id, duration_hours, reason="Crime"):
    """Jail a user for specified hours"""
    jail_data = load_jail_data()
    release_time = datetime.now() + timedelta(hours=duration_hours)

    jail_data[str(user_id)] = {
        "jailed_at": datetime.now().isoformat(),
        "release_time": release_time.isoformat(),
        "reason": reason,
        "duration_hours": duration_hours
    }

    return save_jail_data(jail_data)

def release_user(user_id):
    """Release a user from jail"""
    jail_data = load_jail_data()
    user_str = str(user_id)

    if user_str in jail_data:
        del jail_data[user_str]
        return save_jail_data(jail_data)

    return True

def get_jail_info(user_id):
    """Get jail information for a user"""
    jail_data = load_jail_data()
    user_str = str(user_id)

    if user_str not in jail_data:
        return None

    jail_info = jail_data[user_str]
    release_time = datetime.fromisoformat(jail_info["release_time"])

    if datetime.now() >= release_time:
        # Remove expired jail entry
        del jail_data[user_str]
        save_jail_data(jail_data)
        return None

    return {
        "reason": jail_info["reason"],
        "release_time": release_time,
        "time_remaining": release_time - datetime.now()
    }

def prevent_jailed_action(func):
    """Decorator to prevent jailed users from using commands"""
    @wraps(func)
    async def wrapper(self, interaction_or_ctx, *args, **kwargs):
        # Handle both interaction and context objects
        if hasattr(interaction_or_ctx, 'user'):
            # This is an Interaction object
            user = interaction_or_ctx.user
            user_id = user.id

            if is_jailed(user_id):
                jail_info = get_jail_info(user_id)
                if jail_info:
                    embed = discord.Embed(
                        title="🚫 You are in jail!",
                        description=f"**Reason:** {jail_info['reason']}\n**Release:** {jail_info['release_time'].strftime('%Y-%m-%d %H:%M:%S')}",
                        color=COLORS["error"]
                    )
                    embed.add_field(
                        name="Time Remaining",
                        value=f"{jail_info['time_remaining'].total_seconds() / 3600:.1f} hours",
                        inline=False
                    )

                    if interaction_or_ctx.response.is_done():
                        await interaction_or_ctx.followup.send(embed=embed, ephemeral=True)
                    else:
                        await interaction_or_ctx.response.send_message(embed=embed, ephemeral=True)
                    return

        elif hasattr(interaction_or_ctx, 'author'):
            # This is a Context object
            user = interaction_or_ctx.author
            user_id = user.id

            if is_jailed(user_id):
                jail_info = get_jail_info(user_id)
                if jail_info:
                    embed = discord.Embed(
                        title="🚫 You are in jail!",
                        description=f"**Reason:** {jail_info['reason']}\n**Release:** {jail_info['release_time'].strftime('%Y-%m-%d %H:%M:%S')}",
                        color=COLORS["error"]
                    )
                    embed.add_field(
                        name="Time Remaining",
                        value=f"{jail_info['time_remaining'].total_seconds() / 3600:.1f} hours",
                        inline=False
                    )

                    await interaction_or_ctx.send(embed=embed)
                    return

        return await func(self, interaction_or_ctx, *args, **kwargs)

    return wrapper

# Aliases for backward compatibility
jail_check = prevent_jailed_action
jail_system = prevent_jailed_action

def get_all_jailed_users():
    """Get all currently jailed users"""
    jail_data = load_jail_data()
    current_time = datetime.now()
    active_jails = {}

    # Clean up expired jails and return active ones
    for user_id, jail_info in list(jail_data.items()):
        release_time = datetime.fromisoformat(jail_info["release_time"])

        if current_time >= release_time:
            # Remove expired jail entry
            del jail_data[user_id]
        else:
            active_jails[user_id] = jail_info

    # Save cleaned data
    save_jail_data(jail_data)
    return active_jails