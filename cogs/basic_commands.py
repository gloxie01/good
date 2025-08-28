"""
Basic commands cog for the Discord moderation bot
"""

import discord
from discord import app_commands
from discord.ext import commands
import random
from config import COLORS, EIGHTBALL_RESPONSES, INSULT_RESPONSES, COMPLIMENT_RESPONSES


class BasicCommandsCog(commands.Cog):
    """Basic fun and utility commands"""

    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ping", description="Check bot latency")
    async def ping(self, interaction: discord.Interaction):
        """Check bot latency"""
        latency = round(self.bot.latency * 1000)
        embed = discord.Embed(
            title="🏓 Pong!",
            description=f"Bot latency: {latency}ms",
            color=COLORS["info"]
        )
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="8ball", description="Ask the magic 8-ball a question")
    async def eightball(self, interaction: discord.Interaction, question: str):
        """Magic 8-ball command"""
        if not question.strip():
            embed = discord.Embed(
                title="❌ Invalid Question",
                description="Please ask a proper question!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        response = random.choice(EIGHTBALL_RESPONSES)
        embed = discord.Embed(
            title="🎱 Magic 8-Ball",
            description=f"**Question:** {question}\n**Answer:** {response}",
            color=COLORS["info"]
        )
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="insult", description="Get a random insult")
    async def insult(self, interaction: discord.Interaction, target: discord.Member = None):
        """Send a random insult"""
        insult = random.choice(INSULT_RESPONSES)

        if target:
            if target.id == interaction.user.id:
                embed = discord.Embed(
                    title="🤔 Self-Insult",
                    description="Why would you insult yourself? Here's a compliment instead!",
                    color=COLORS["warning"]
                )
                embed.add_field(
                    name="💝 Compliment",
                    value=random.choice(COMPLIMENT_RESPONSES),
                    inline=False
                )
            else:
                embed = discord.Embed(
                    title="😈 Insult Delivered",
                    description=f"{target.mention}, {insult}",
                    color=COLORS["error"]
                )
        else:
            embed = discord.Embed(
                title="😈 Random Insult",
                description=insult,
                color=COLORS["error"]
            )

        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="compliment", description="Get a random compliment")
    async def compliment(self, interaction: discord.Interaction, target: discord.Member = None):
        """Send a random compliment"""
        compliment = random.choice(COMPLIMENT_RESPONSES)

        if target:
            embed = discord.Embed(
                title="💝 Compliment Delivered",
                description=f"{target.mention}, {compliment}",
                color=COLORS["success"]
            )
        else:
            embed = discord.Embed(
                title="💝 Random Compliment",
                description=f"{interaction.user.mention}, {compliment}",
                color=COLORS["success"]
            )

        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="userinfo", description="Get information about a user")
    async def userinfo(self, interaction: discord.Interaction, user: discord.Member = None):
        """Get user information"""
        if user is None:
            user = interaction.user

        embed = discord.Embed(
            title=f"👤 User Info: {user.display_name}",
            color=COLORS["info"]
        )

        embed.set_thumbnail(url=user.display_avatar.url)
        embed.add_field(name="Username", value=f"{user.name}#{user.discriminator}", inline=True)
        embed.add_field(name="ID", value=user.id, inline=True)
        embed.add_field(name="Bot", value="Yes" if user.bot else "No", inline=True)
        embed.add_field(name="Account Created", value=f"<t:{int(user.created_at.timestamp())}:F>", inline=False)

        if isinstance(user, discord.Member):
            embed.add_field(name="Joined Server", value=f"<t:{int(user.joined_at.timestamp())}:F>", inline=False)
            embed.add_field(name="Roles", value=f"{len(user.roles)-1} roles", inline=True)
            embed.add_field(name="Top Role", value=user.top_role.mention if user.top_role.name != "@everyone" else "None", inline=True)

        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="serverinfo", description="Get information about the server")
    async def serverinfo(self, interaction: discord.Interaction):
        """Get server information"""
        guild = interaction.guild

        embed = discord.Embed(
            title=f"🏠 Server Info: {guild.name}",
            color=COLORS["info"]
        )

        if guild.icon:
            embed.set_thumbnail(url=guild.icon.url)

        embed.add_field(name="Server ID", value=guild.id, inline=True)
        embed.add_field(name="Owner", value=guild.owner.mention if guild.owner else "Unknown", inline=True)
        embed.add_field(name="Created", value=f"<t:{int(guild.created_at.timestamp())}:F>", inline=False)
        embed.add_field(name="Members", value=guild.member_count, inline=True)
        embed.add_field(name="Channels", value=len(guild.channels), inline=True)
        embed.add_field(name="Roles", value=len(guild.roles), inline=True)

        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="botinfo", description="Get information about the bot")
    async def botinfo(self, interaction: discord.Interaction):
        """Get bot information"""
        embed = discord.Embed(
            title="🤖 Bot Information",
            color=COLORS["info"]
        )

        embed.set_thumbnail(url=self.bot.user.display_avatar.url)
        embed.add_field(name="Bot Name", value=self.bot.user.name, inline=True)
        embed.add_field(name="Bot ID", value=self.bot.user.id, inline=True)
        embed.add_field(name="Servers", value=len(self.bot.guilds), inline=True)
        embed.add_field(name="Commands", value=len(self.bot.tree.get_commands()), inline=True)
        embed.add_field(name="Created", value=f"<t:{int(self.bot.user.created_at.timestamp())}:F>", inline=False)

        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="secret", description="Hidden fun command")
    async def secret(self, interaction: discord.Interaction):
        """Secret command"""
        secrets = [
            "🎉 You found the secret command!",
            "✨ The real treasure was the friends we made along the way!",
            "🌟 You're awesome for finding this!",
            "🎁 Here's a virtual cookie: 🍪",
            "💫 The secret to happiness is pizza!",
            "🦄 Unicorns are real, they're just invisible!",
            "🌈 Follow the rainbow to find more secrets!"
        ]
        
        embed = discord.Embed(
            title="🤫 Secret Command",
            description=random.choice(secrets),
            color=COLORS["success"]
        )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)

async def setup(bot):
    """Load the BasicCommands cog"""
    await bot.add_cog(BasicCommandsCog(bot))