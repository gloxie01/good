
import discord
from discord import app_commands
from discord.ext import commands
import json
import os
from config import COLORS
from utils.permissions import is_admin_or_owner

WHITELIST_FILE = "whitelist.json"

class WhitelistCog(commands.Cog):
    """Whitelist management system"""

    def __init__(self, bot):
        self.bot = bot
        self.whitelist = self.load_whitelist()

    def load_whitelist(self):
        """Load whitelist from file"""
        if os.path.exists(WHITELIST_FILE):
            try:
                with open(WHITELIST_FILE, 'r') as f:
                    return json.load(f)
            except:
                return {"users": [], "roles": []}
        return {"users": [], "roles": []}

    def save_whitelist(self):
        """Save whitelist to file"""
        try:
            with open(WHITELIST_FILE, 'w') as f:
                json.dump(self.whitelist, f, indent=2)
            return True
        except:
            return False

    def is_whitelisted(self, user: discord.Member):
        """Check if user is whitelisted"""
        # Check if user ID is in whitelist
        if user.id in self.whitelist.get("users", []):
            return True
        
        # Check if user has whitelisted role
        user_role_ids = [role.id for role in user.roles]
        for role_id in self.whitelist.get("roles", []):
            if role_id in user_role_ids:
                return True
        
        return False

    @app_commands.command(name="whitelist_add_user", description="Add a user to the whitelist")
    async def whitelist_add_user(self, interaction: discord.Interaction, user: discord.Member):
        """Add user to whitelist"""
        if not await is_admin_or_owner(interaction):
            embed = discord.Embed(
                title="❌ Access Denied",
                description="You don't have permission to use this command!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        if user.id in self.whitelist.get("users", []):
            embed = discord.Embed(
                title="⚠️ Already Whitelisted",
                description=f"{user.mention} is already in the whitelist!",
                color=COLORS["warning"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        self.whitelist.setdefault("users", []).append(user.id)
        
        if self.save_whitelist():
            embed = discord.Embed(
                title="✅ User Added",
                description=f"{user.mention} has been added to the whitelist!",
                color=COLORS["success"]
            )
        else:
            embed = discord.Embed(
                title="❌ Error",
                description="Failed to save whitelist!",
                color=COLORS["error"]
            )
        
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="whitelist_remove_user", description="Remove a user from the whitelist")
    async def whitelist_remove_user(self, interaction: discord.Interaction, user: discord.Member):
        """Remove user from whitelist"""
        if not await is_admin_or_owner(interaction):
            embed = discord.Embed(
                title="❌ Access Denied",
                description="You don't have permission to use this command!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        if user.id not in self.whitelist.get("users", []):
            embed = discord.Embed(
                title="⚠️ Not Whitelisted",
                description=f"{user.mention} is not in the whitelist!",
                color=COLORS["warning"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        self.whitelist["users"].remove(user.id)
        
        if self.save_whitelist():
            embed = discord.Embed(
                title="✅ User Removed",
                description=f"{user.mention} has been removed from the whitelist!",
                color=COLORS["success"]
            )
        else:
            embed = discord.Embed(
                title="❌ Error",
                description="Failed to save whitelist!",
                color=COLORS["error"]
            )
        
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="whitelist_add_role", description="Add a role to the whitelist")
    async def whitelist_add_role(self, interaction: discord.Interaction, role: discord.Role):
        """Add role to whitelist"""
        if not await is_admin_or_owner(interaction):
            embed = discord.Embed(
                title="❌ Access Denied",
                description="You don't have permission to use this command!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        if role.id in self.whitelist.get("roles", []):
            embed = discord.Embed(
                title="⚠️ Already Whitelisted",
                description=f"{role.mention} is already in the whitelist!",
                color=COLORS["warning"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        self.whitelist.setdefault("roles", []).append(role.id)
        
        if self.save_whitelist():
            embed = discord.Embed(
                title="✅ Role Added",
                description=f"{role.mention} has been added to the whitelist!",
                color=COLORS["success"]
            )
        else:
            embed = discord.Embed(
                title="❌ Error",
                description="Failed to save whitelist!",
                color=COLORS["error"]
            )
        
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="whitelist_remove_role", description="Remove a role from the whitelist")
    async def whitelist_remove_role(self, interaction: discord.Interaction, role: discord.Role):
        """Remove role from whitelist"""
        if not await is_admin_or_owner(interaction):
            embed = discord.Embed(
                title="❌ Access Denied",
                description="You don't have permission to use this command!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        if role.id not in self.whitelist.get("roles", []):
            embed = discord.Embed(
                title="⚠️ Not Whitelisted",
                description=f"{role.mention} is not in the whitelist!",
                color=COLORS["warning"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        self.whitelist["roles"].remove(role.id)
        
        if self.save_whitelist():
            embed = discord.Embed(
                title="✅ Role Removed",
                description=f"{role.mention} has been removed from the whitelist!",
                color=COLORS["success"]
            )
        else:
            embed = discord.Embed(
                title="❌ Error",
                description="Failed to save whitelist!",
                color=COLORS["error"]
            )
        
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="whitelist_view", description="View the current whitelist")
    async def whitelist_view(self, interaction: discord.Interaction):
        """View current whitelist"""
        if not await is_admin_or_owner(interaction):
            embed = discord.Embed(
                title="❌ Access Denied",
                description="You don't have permission to use this command!",
                color=COLORS["error"]
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        embed = discord.Embed(
            title="📋 Whitelist",
            description="Current whitelisted users and roles:",
            color=COLORS["info"]
        )

        # Show whitelisted users
        user_list = ""
        for user_id in self.whitelist.get("users", []):
            try:
                user = self.bot.get_user(user_id) or await self.bot.fetch_user(user_id)
                user_list += f"• {user.mention} ({user.name})\n"
            except:
                user_list += f"• Unknown User ({user_id})\n"
        
        if user_list:
            embed.add_field(name="👥 Users", value=user_list, inline=False)
        else:
            embed.add_field(name="👥 Users", value="None", inline=False)

        # Show whitelisted roles
        role_list = ""
        for role_id in self.whitelist.get("roles", []):
            role = interaction.guild.get_role(role_id)
            if role:
                role_list += f"• {role.mention}\n"
            else:
                role_list += f"• Unknown Role ({role_id})\n"
        
        if role_list:
            embed.add_field(name="🏷️ Roles", value=role_list, inline=False)
        else:
            embed.add_field(name="🏷️ Roles", value="None", inline=False)

        await interaction.response.send_message(embed=embed)

async def setup(bot):
    """Load the Whitelist cog"""
    await bot.add_cog(WhitelistCog(bot))
