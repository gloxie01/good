
import logging
from datetime import datetime, timezone

import discord
from discord.ext import commands

from config import COMMAND_PREFIX
from utils.logging import (
    log_message_deletion, log_message_edit,
    log_bulk_delete, log_voice_state_update,
    log_member_join, log_member_leave,
    log_role_change
)

# Logging setup
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

intents = discord.Intents.default()
intents.members = True
intents.message_content = True
intents.voice_states = True

class ModerationBot(commands.Bot):
    def __init__(self):
        super().__init__(command_prefix="!", intents=intents, help_command=None)
        self._synced = False

    async def setup_hook(self):
        cogs = [
            "cogs.basic_commands",
            "cogs.moderation",
            "cogs.whitelist",
            "cogs.economy",
            "cogs.banking",
            "cogs.shop",
            "cogs.crypto_exchange",
            "cogs.admin_economy",
            "cogs.invites",
            "cogs.chat_rewards",
            "cogs.gambling",
            "cogs.lottery_system",
            "cogs.advanced_economy",
            "cogs.crime_system",
            "cogs.crime_extended",
            "cogs.social_economy",
            "cogs.minigames",
            "cogs.minigames_extended",
            "cogs.admin_commands",
            "cogs.error",
            "cogs.help",
        ]

        for cog in cogs:
            try:
                # Special handling for lottery_system to check for existing commands
                if cog == "cogs.lottery_system":
                    existing_commands = [cmd.name for cmd in self.commands]
                    if 'lottery' in existing_commands:
                        logger.warning(f"⚠️ Lottery commands already registered, skipping {cog}")
                        continue
                
                await self.load_extension(cog)
                logger.info(f"✅ Loaded {cog}")
            except commands.ExtensionAlreadyLoaded:
                logger.warning(f"⚠️ {cog} already loaded, skipping")
            except Exception as e:
                if "already registered" in str(e).lower():
                    logger.warning(f"⚠️ Command already registered in {cog}, skipping: {e}")
                else:
                    logger.error(f"❌ Failed to load {cog}: {e}")
                # Continue loading other cogs even if one fails

        # Sync slash commands globally (only once)
        try:
            synced = await self.tree.sync()
            logger.info(f"✅ Synced {len(synced)} slash commands globally")
            
            # FOR TESTING: Sync to specific guild for instant commands
            # Replace YOUR_GUILD_ID with your Discord server ID
            # guild = discord.Object(id=YOUR_GUILD_ID)  
            # guild_synced = await self.tree.sync(guild=guild)
            # logger.info(f"✅ Synced {len(guild_synced)} commands to test guild")
            
        except Exception as e:
            logger.error(f"❌ Failed to sync slash commands: {e}")
        
        # Prevent duplicate sync
        self._synced = True

    async def on_ready(self):
        logger.info(f"✅ Logged in as {self.user} (ID: {self.user.id})")
        logger.info(f"✅ Bot ready, serving {len(self.guilds)} guilds")

        try:
            invite_url = discord.utils.oauth_url(
                self.user.id,
                permissions=discord.Permissions(administrator=True),
                scopes=("bot", "applications.commands")
            )
            logger.info(f"🔗 Bot Invite Link: {invite_url}")
            print(f"\n🔗 Invite link:\n{invite_url}\n")
        except Exception as e:
            logger.error(f"❌ Failed to generate invite link: {e}")

        await self.change_presence(activity=discord.Activity(type=discord.ActivityType.watching, name="for rule violations"))

    async def on_command_error(self, ctx, error):
        if isinstance(error, commands.CommandNotFound):
            return
        logger.error(f"Command error in {getattr(ctx.command, 'qualified_name', 'unknown')}: {error}")
        embed = discord.Embed(title="❌ Command Error", description=str(error)[:1000], color=0xFF0000)
        try:
            await ctx.send(embed=embed)
        except Exception:
            pass

    async def on_app_command_error(self, interaction, error):
        # Handle unknown interaction errors
        if "unknown interaction" in str(error).lower():
            logger.warning(f"Unknown interaction error - commands may be syncing: {error}")
            return
            
        logger.error(f"App command error in {getattr(interaction.command, 'qualified_name', 'unknown')}: {error}")
        embed = discord.Embed(title="❌ Command Error", description=str(error)[:1000], color=0xFF0000)
        try:
            if interaction.response.is_done():
                await interaction.followup.send(embed=embed, ephemeral=True)
            else:
                await interaction.response.send_message(embed=embed, ephemeral=True)
        except Exception:
            pass

    # Message & audit events
    async def on_message_delete(self, message):
        if not message.guild or message.author.bot:
            return
        await log_message_deletion(self, message)

    async def on_message_edit(self, before, after):
        if not before.guild or before.author.bot:
            return
        await log_message_edit(self, before, after)

    async def on_bulk_message_delete(self, messages):
        if not messages or not messages[0].guild:
            return
        await log_bulk_delete(self, messages)

    async def on_voice_state_update(self, member, before, after):
        if not member.guild:
            return
        await log_voice_state_update(self, member, before, after)

    async def on_member_join(self, member):
        await log_member_join(self, member)

    async def on_member_remove(self, member):
        await log_member_leave(self, member)

    async def on_member_update(self, before, after):
        if not before.guild or before.roles == after.roles:
            return
        added_roles = set(after.roles) - set(before.roles)
        removed_roles = set(before.roles) - set(after.roles)
        moderator = None
        audit_reason = None
        try:
            async for entry in before.guild.audit_logs(limit=10, action=discord.AuditLogAction.member_role_update):
                if entry.target.id == before.id and (datetime.now(timezone.utc) - entry.created_at).total_seconds() < 10:
                    moderator = entry.user
                    audit_reason = entry.reason
                    break
        except discord.Forbidden:
            audit_reason = "No audit log permission"
        except Exception as e:
            audit_reason = f"Audit log error: {str(e)}"
        for role in added_roles:
            if role.name != "@everyone":
                await log_role_change(self, "Role Added", moderator, after, role, audit_reason)
        for role in removed_roles:
            if role.name != "@everyone":
                await log_role_change(self, "Role Removed", moderator, after, role, audit_reason)

    async def on_message(self, message):
        # Only process messages for chat rewards, no prefix commands
        pass


bot = ModerationBot()

if __name__ == "__main__":
    # Hardcoded test token
    token = ""
    try:
        bot.run(token)
    except discord.LoginFailure:
        logger.error("❌ Invalid bot token!")
    except Exception as e:
        logger.error(f"❌ Error starting bot: {e}")
