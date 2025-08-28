"""
Invite rewards system for Discord bot
"""

import discord
from discord import app_commands
from discord.ext import commands
from datetime import datetime
from config import COLORS, CURRENCY_NAME, INVITE_REWARDS, INVITE_REWARDS_CHANNEL_ID
from utils.economy import get_user_data, update_user_data

class InvitesCog(commands.Cog):
    """Invite tracking and rewards system"""

    def __init__(self, bot):
        self.bot = bot
        self.invites = {}  # Store invite data per guild

    async def update_invites(self, guild):
        """Update stored invites for a guild"""
        try:
            invites = await guild.invites()
            self.invites[guild.id] = {invite.code: invite.uses for invite in invites}
        except discord.Forbidden:
            pass

    @commands.Cog.listener()
    async def on_ready(self):
        """Update invites when bot is ready"""
        for guild in self.bot.guilds:
            await self.update_invites(guild)

    @commands.Cog.listener()
    async def on_member_join(self, member):
        """Track who invited a member"""
        guild = member.guild

        try:
            # Get current invites
            current_invites = await guild.invites()
            current_invite_dict = {invite.code: invite.uses for invite in current_invites}

            # Compare with stored invites
            old_invites = self.invites.get(guild.id, {})

            # Find which invite was used
            used_invite = None
            inviter = None

            for code, uses in current_invite_dict.items():
                old_uses = old_invites.get(code, 0)
                if uses > old_uses:
                    # Find the invite object
                    for invite in current_invites:
                        if invite.code == code:
                            used_invite = invite
                            inviter = invite.inviter
                            break
                    break

            # Update stored invites
            self.invites[guild.id] = current_invite_dict

            if inviter and not inviter.bot:
                # Update inviter's data
                user_data = get_user_data(inviter.id)
                user_data["invites"] = user_data.get("invites", 0) + 1

                # Check for rewards
                invite_count = user_data["invites"]
                if invite_count in INVITE_REWARDS:
                    reward = INVITE_REWARDS[invite_count]
                    user_data["wallet"] = user_data.get("wallet", 0) + reward

                    # Send reward notification
                    channel = self.bot.get_channel(INVITE_REWARDS_CHANNEL_ID)
                    if channel:
                        embed = discord.Embed(
                            title="🎉 Invite Milestone Reached!",
                            description=f"{inviter.mention} reached {invite_count} invites and earned {reward:,} {CURRENCY_NAME}!",
                            color=COLORS["success"]
                        )
                        await channel.send(embed=embed)

                update_user_data(inviter.id, user_data)

        except discord.Forbidden:
            pass
        except Exception as e:
            print(f"Error tracking invite: {e}")

    @app_commands.command(name="invites", description="Check your invite count and rewards")
    async def invites(self, interaction: discord.Interaction, user: discord.Member = None):
        """Check invite statistics"""
        target = user or interaction.user
        user_data = get_user_data(target.id)
        invite_count = user_data.get("invites", 0)

        embed = discord.Embed(
            title=f"📨 {target.display_name}'s Invites",
            description=f"Total invites: **{invite_count}**",
            color=COLORS["info"]
        )

        # Show next milestone
        next_milestone = None
        next_reward = None
        for milestone, reward in INVITE_REWARDS.items():
            if milestone > invite_count:
                next_milestone = milestone
                next_reward = reward
                break

        if next_milestone:
            remaining = next_milestone - invite_count
            embed.add_field(
                name="Next Reward",
                value=f"{remaining} more invites for {next_reward:,} {CURRENCY_NAME}",
                inline=False
            )
        else:
            embed.add_field(
                name="Status",
                value="All milestones completed! 🎉",
                inline=False
            )

        # Show all milestones
        milestones_text = ""
        for milestone, reward in sorted(INVITE_REWARDS.items()):
            status = "✅" if invite_count >= milestone else "❌"
            milestones_text += f"{status} {milestone} invites: {reward:,} {CURRENCY_NAME}\n"

        embed.add_field(
            name="Invite Milestones",
            value=milestones_text,
            inline=False
        )

        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="leaderboard", description="View invite leaderboard")
    async def invite_leaderboard(self, interaction: discord.Interaction):
        """Show invite leaderboard"""
        await interaction.response.defer()

        # Get all users with invites
        from utils.economy import load_economy_data
        data = load_economy_data()

        # Filter and sort users by invite count
        invite_data = []
        for user_id, user_data in data.items():
            invite_count = user_data.get("invites", 0)
            if invite_count > 0:
                try:
                    user = self.bot.get_user(int(user_id)) or await self.bot.fetch_user(int(user_id))
                    username = user.display_name if hasattr(user, 'display_name') else user.name
                    invite_data.append((username, invite_count))
                except:
                    invite_data.append((f"User {user_id}", invite_count))

        # Sort by invite count
        invite_data.sort(key=lambda x: x[1], reverse=True)

        if not invite_data:
            embed = discord.Embed(
                title="📨 Invite Leaderboard",
                description="No one has any invites yet!",
                color=COLORS["info"]
            )
            await interaction.followup.send(embed=embed)
            return

        embed = discord.Embed(
            title="📨 Invite Leaderboard",
            description="Top inviters in the server:",
            color=COLORS["info"]
        )

        # Show top 10
        for i, (username, count) in enumerate(invite_data[:10], 1):
            medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else f"{i}."
            embed.add_field(
                name=f"{medal} {username}",
                value=f"{count} invites",
                inline=True
            )

        await interaction.followup.send(embed=embed)

async def setup(bot):
    """Load the Invites cog"""
    await bot.add_cog(InvitesCog(bot))