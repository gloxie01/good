
"""
Cooldown utilities for Discord bot commands
"""

from datetime import datetime, timedelta

def check_cooldown(last_used_str: str, cooldown_seconds: int) -> bool:
    """Check if cooldown has expired"""
    if not last_used_str:
        return True
    
    try:
        last_used = datetime.fromisoformat(last_used_str)
        time_since = datetime.now() - last_used
        return time_since.total_seconds() >= cooldown_seconds
    except (ValueError, TypeError):
        return True

def get_cooldown_remaining(last_used_str: str, cooldown_seconds: int) -> int:
    """Get remaining cooldown time in seconds"""
    if not last_used_str:
        return 0
    
    try:
        last_used = datetime.fromisoformat(last_used_str)
        time_since = datetime.now() - last_used
        remaining = cooldown_seconds - time_since.total_seconds()
        return max(0, int(remaining))
    except (ValueError, TypeError):
        return 0

def format_time(seconds: int) -> str:
    """Format seconds into human readable time"""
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
    if secs > 0 and hours == 0:  # Only show seconds if less than an hour
        parts.append(f"{secs}s")
    
    return " ".join(parts) if parts else "0 seconds"
