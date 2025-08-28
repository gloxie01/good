
import discord
from discord import app_commands
from discord.ext import commands
import random
from typing import Dict
from config import COLORS, CURRENCY_NAME, MAX_INVENTORY_SLOTS
from utils.economy import get_user_data, update_user_data
from utils.cooldown_manager import cooldown
from utils.jail_system import prevent_jailed_action as jail_check

# Expanded shop categories
SHOP_CATEGORIES = {
    "Electronics": {
        "Laptop": {"price": 1000, "effect": "work_bonus", "value": 0.15, "description": "💻 +15% work earnings"},
        "Gaming PC": {"price": 2500, "effect": "work_bonus", "value": 0.25, "description": "🖥️ +25% work earnings"},
        "Smartphone": {"price": 800, "effect": "daily_messages", "value": 10, "description": "📱 +10 daily message count"},
        "Tablet": {"price": 1200, "effect": "daily_messages", "value": 5, "description": "📱 +5 daily message count"},
        "VR Headset": {"price": 1800, "effect": "random_item", "value": 1, "description": "🥽 Get random virtual item"},
        "Drone": {"price": 3500, "effect": "work_bonus", "value": 0.30, "description": "🛸 +30% work earnings (rare)"},
        "Smart Watch": {"price": 600, "effect": "gamble_luck", "value": 0.05, "description": "⌚ +5% gambling luck"},
    },
    "Vehicles": {
        "Bicycle": {"price": 250, "effect": "work_bonus_flat", "value": 25, "description": "🚲 +25 coins work bonus"},
        "Motorcycle": {"price": 3000, "effect": "crime_success", "value": 0.10, "description": "🏍️ +10% crime success rate"},
        "Car": {"price": 5000, "effect": "daily_bonus", "value": 150, "description": "🚗 +150 daily bonus"},
        "Sports Car": {"price": 15000, "effect": "daily_bonus", "value": 300, "description": "🏎️ +300 daily bonus"},
        "Boat": {"price": 12000, "effect": "fishing_bonus", "value": 0.25, "description": "⛵ +25% fishing rewards"},
        "Private Jet": {"price": 100000, "effect": "daily_bonus", "value": 1000, "description": "✈️ +1000 daily bonus"},
    },
    "Real Estate": {
        "Apartment": {"price": 8000, "effect": "daily_bonus", "value": 100, "description": "🏠 +100 daily bonus"},
        "House": {"price": 20000, "effect": "daily_bonus", "value": 250, "description": "🏡 +250 daily bonus"},
        "Mansion": {"price": 50000, "effect": "daily_bonus", "value": 500, "description": "🏰 +500 daily bonus"},
        "Skyscraper": {"price": 500000, "effect": "daily_bonus", "value": 2000, "description": "🏢 +2000 daily bonus"},
        "Private Island": {"price": 1000000, "effect": "daily_bonus", "value": 5000, "description": "🏝️ +5000 daily bonus"},
    },
    "Luxury Items": {
        "Gold Watch": {"price": 2500, "effect": "gamble_luck", "value": 0.08, "description": "⌚ +8% gambling luck"},
        "Diamond Ring": {"price": 7000, "effect": "beg_bonus", "value": 0.20, "description": "💍 +20% begging rewards"},
        "Crown": {"price": 25000, "effect": "all_bonus", "value": 0.05, "description": "👑 +5% all earnings"},
        "Golden Toilet": {"price": 15000, "effect": "daily_bonus", "value": 200, "description": "🚽 +200 daily bonus (luxury)"},
    },
    "Tools & Equipment": {
        "Fishing Rod": {"price": 500, "effect": "fishing_bonus", "value": 0.15, "description": "🎣 +15% fishing rewards"},
        "Pickaxe": {"price": 750, "effect": "mining_bonus", "value": 0.20, "description": "⛏️ +20% mining rewards"},
        "Hunting Rifle": {"price": 1200, "effect": "hunting_bonus", "value": 0.25, "description": "🔫 +25% hunting rewards"},
        "Lockpick Set": {"price": 2000, "effect": "crime_success", "value": 0.15, "description": "🔓 +15% crime success"},
        "Hacking Tools": {"price": 5000, "effect": "crime_success", "value": 0.20, "description": "💻 +20% crime success"},
    },
    "Entertainment": {
        "Guitar": {"price": 800, "effect": "work_bonus_flat", "value": 50, "description": "🎸 +50 coins work bonus"},
        "Piano": {"price": 3000, "effect": "work_bonus_flat", "value": 100, "description": "🎹 +100 coins work bonus"},
        "Gaming Chair": {"price": 750, "effect": "work_bonus_flat", "value": 75, "description": "🪑 +75 coins work bonus"},
        "Pool Table": {"price": 2500, "effect": "gamble_luck", "value": 0.03, "description": "🎱 +3% gambling luck"},
    },
    "Protection": {
        "Security System": {"price": 8000, "effect": "rob_protection", "value": 0.50, "description": "🛡️ 50% rob protection"},
        "Bodyguard": {"price": 15000, "effect": "rob_protection", "value": 0.75, "description": "👤 75% rob protection"},
        "Insurance Policy": {"price": 5000, "effect": "loss_protection", "value": 0.25, "description": "📄 25% loss protection"},
        "Safe": {"price": 3000, "effect": "bank_protection", "value": 10000, "description": "🔐 Protects 10k in bank"},
    },
    "Collectibles": {
        "Rare Coin": {"price": 1500, "effect": "collectible", "value": 1, "description": "🪙 Valuable collectible"},
        "Ancient Artifact": {"price": 10000, "effect": "collectible", "value": 5, "description": "🏺 Very valuable collectible"},
        "Meteorite": {"price": 25000, "effect": "collectible", "value": 10, "description": "☄️ Extremely rare collectible"},
        "Dragon Egg": {"price": 100000, "effect": "collectible", "value": 50, "description": "🥚 Legendary collectible"},
    }
}

class ShopCog(commands.Cog):
    """Enhanced shop system with categories and functional items"""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="shop", description="Browse the shop by category")
    @app_commands.describe(category="Shop category to browse")
    @app_commands.choices(category=[
        app_commands.Choice(name="Electronics", value="Electronics"),
        app_commands.Choice(name="Vehicles", value="Vehicles"), 
        app_commands.Choice(name="Real Estate", value="Real Estate"),
        app_commands.Choice(name="Luxury Items", value="Luxury Items"),
        app_commands.Choice(name="Tools & Equipment", value="Tools & Equipment"),
        app_commands.Choice(name="Entertainment", value="Entertainment"),
        app_commands.Choice(name="Protection", value="Protection"),
        app_commands.Choice(name="Collectibles", value="Collectibles"),
    ])
    @cooldown('shop')
    @jail_check()
    async def shop(self, interaction: discord.Interaction, category: str = None):
        """Browse shop categories"""
        if not category:
            # Show all categories
            embed = discord.Embed(
                title="🏪 Shop Categories",
                description="Choose a category to browse:",
                color=COLORS["info"]
            )
            
            for cat_name, items in SHOP_CATEGORIES.items():
                item_count = len(items)
                price_range = f"{min(item['price'] for item in items.values()):,} - {max(item['price'] for item in items.values()):,}"
                embed.add_field(
                    name=f"📦 {cat_name}",
                    value=f"{item_count} items\nPrice range: {price_range} {CURRENCY_NAME}",
                    inline=True
                )
                
            embed.set_footer(text="Use /shop <category> to browse a specific category")
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        # Show specific category
        if category not in SHOP_CATEGORIES:
            await interaction.response.send_message("❌ Invalid category!", ephemeral=True)
            return
            
        items = SHOP_CATEGORIES[category]
        embed = discord.Embed(
            title=f"🏪 {category} Shop",
            description=f"Browse {category.lower()} items:",
            color=COLORS["info"]
        )
        
        for item_name, item_data in items.items():
            embed.add_field(
                name=f"🛍️ {item_name}",
                value=f"**{item_data['price']:,}** {CURRENCY_NAME}\n{item_data['description']}",
                inline=True
            )
            
        embed.set_footer(text="Use /buy <item_name> to purchase an item")
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="buy", description="Buy an item from the shop")
    @app_commands.describe(item="Name of the item", quantity="Quantity to buy")
    @cooldown('shop')
    @jail_check()
    async def buy(self, interaction: discord.Interaction, item: str, quantity: int = 1):
        """Buy items from the shop"""
        if quantity < 1:
            await interaction.response.send_message("❌ Quantity must be at least 1!", ephemeral=True)
            return

        # Find item in all categories
        item_data = None
        item_name = None
        
        for category, items in SHOP_CATEGORIES.items():
            for shop_item, data in items.items():
                if shop_item.lower() == item.lower():
                    item_data = data
                    item_name = shop_item
                    break
            if item_data:
                break
                
        if not item_data:
            await interaction.response.send_message(f"❌ Item '{item}' not found in shop!", ephemeral=True)
            return

        user_data = get_user_data(interaction.user.id)
        total_cost = item_data["price"] * quantity
        current_items = sum(user_data.get("inventory", {}).values())
        
        # Check inventory space
        if current_items + quantity > MAX_INVENTORY_SLOTS:
            await interaction.response.send_message(f"❌ Not enough inventory space! You have {MAX_INVENTORY_SLOTS - current_items} slots left.", ephemeral=True)
            return

        # Check funds
        if user_data.get("wallet", 0) < total_cost:
            await interaction.response.send_message(f"❌ You need {total_cost:,} {CURRENCY_NAME}! You have {user_data.get('wallet', 0):,}.", ephemeral=True)
            return

        # Process purchase
        user_data["wallet"] = user_data.get("wallet", 0) - total_cost
        if "inventory" not in user_data:
            user_data["inventory"] = {}
        user_data["inventory"][item_name] = user_data["inventory"].get(item_name, 0) + quantity

        update_user_data(interaction.user.id, user_data)

        embed = discord.Embed(
            title="🛍️ Purchase Successful!",
            description=f"Bought **{quantity}x {item_name}** for **{total_cost:,}** {CURRENCY_NAME}",
            color=COLORS["success"]
        )
        embed.add_field(name="💰 Remaining Balance", value=f"{user_data['wallet']:,} {CURRENCY_NAME}", inline=True)
        embed.add_field(name="📦 Effect", value=item_data['description'], inline=False)
        
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="inventory", description="View your inventory")
    @cooldown('shop')
    @jail_check()
    async def inventory(self, interaction: discord.Interaction):
        """Show user's inventory"""
        user_data = get_user_data(interaction.user.id)
        inventory = user_data.get("inventory", {})
        
        if not inventory:
            await interaction.response.send_message("📦 Your inventory is empty!", ephemeral=True)
            return
            
        # Group items by category
        categorized_items = {}
        for item_name, quantity in inventory.items():
            found_category = None
            for category, items in SHOP_CATEGORIES.items():
                if item_name in items:
                    found_category = category
                    break
            
            if not found_category:
                found_category = "Other"
                
            if found_category not in categorized_items:
                categorized_items[found_category] = {}
            categorized_items[found_category][item_name] = quantity

        embed = discord.Embed(
            title="📦 Your Inventory",
            description=f"Items: {sum(inventory.values())}/{MAX_INVENTORY_SLOTS}",
            color=COLORS["info"]
        )
        
        for category, items in categorized_items.items():
            item_list = "\n".join([f"• {name}: {qty}" for name, qty in items.items()])
            embed.add_field(name=f"📦 {category}", value=item_list, inline=True)
            
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="sell", description="Sell items from your inventory")
    @app_commands.describe(item="Name of the item", quantity="Quantity to sell")
    @cooldown('shop')
    @jail_check()
    async def sell(self, interaction: discord.Interaction, item: str, quantity: int = 1):
        """Sell items from inventory"""
        user_data = get_user_data(interaction.user.id)
        inventory = user_data.get("inventory", {})
        
        # Find item in inventory
        item_name = None
        for inv_item in inventory.keys():
            if inv_item.lower() == item.lower():
                item_name = inv_item
                break
                
        if not item_name or inventory.get(item_name, 0) < quantity:
            await interaction.response.send_message(f"❌ You don't have {quantity}x {item}!", ephemeral=True)
            return

        # Find original price
        sell_price = 0
        for category, items in SHOP_CATEGORIES.items():
            if item_name in items:
                sell_price = items[item_name]["price"] // 2  # Sell for half price
                break
                
        if sell_price == 0:
            sell_price = 10  # Default sell price for unknown items
            
        total_value = sell_price * quantity
        
        # Process sale
        user_data["wallet"] = user_data.get("wallet", 0) + total_value
        user_data["inventory"][item_name] -= quantity
        
        if user_data["inventory"][item_name] <= 0:
            del user_data["inventory"][item_name]
            
        update_user_data(interaction.user.id, user_data)

        embed = discord.Embed(
            title="💰 Item Sold!",
            description=f"Sold **{quantity}x {item_name}** for **{total_value:,}** {CURRENCY_NAME}",
            color=COLORS["success"]
        )
        embed.add_field(name="💰 New Balance", value=f"{user_data['wallet']:,} {CURRENCY_NAME}", inline=True)
        
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="use", description="Use an item from your inventory")
    @app_commands.describe(item="Name of the item to use")
    @cooldown('shop')
    @jail_check()
    async def use_item(self, interaction: discord.Interaction, item: str):
        """Use an item from inventory"""
        user_data = get_user_data(interaction.user.id)
        inventory = user_data.get("inventory", {})
        
        # Find item in inventory
        item_name = None
        for inv_item in inventory.keys():
            if inv_item.lower() == item.lower():
                item_name = inv_item
                break
                
        if not item_name or inventory.get(item_name, 0) <= 0:
            await interaction.response.send_message(f"❌ You don't have {item}!", ephemeral=True)
            return

        # Find item effects
        item_data = None
        for category, items in SHOP_CATEGORIES.items():
            if item_name in items:
                item_data = items[item_name]
                break
                
        if not item_data:
            await interaction.response.send_message("❌ This item cannot be used!", ephemeral=True)
            return

        # Apply effects based on item type
        effect_applied = False
        embed = discord.Embed(
            title=f"🔧 Used {item_name}!",
            color=COLORS["success"]
        )
        
        effect = item_data.get("effect", "none")
        value = item_data.get("value", 0)
        
        if effect == "work_bonus":
            user_data["active_effects"] = user_data.get("active_effects", {})
            user_data["active_effects"]["work_bonus"] = user_data["active_effects"].get("work_bonus", 1.0) + value
            embed.description = f"💼 Work earnings increased by {int(value*100)}%!"
            effect_applied = True
            
        elif effect == "daily_bonus":
            user_data["active_effects"] = user_data.get("active_effects", {})
            user_data["active_effects"]["daily_bonus"] = user_data["active_effects"].get("daily_bonus", 0) + value
            embed.description = f"🎁 Daily bonus increased by {value:,} {CURRENCY_NAME}!"
            effect_applied = True
            
        elif effect == "gamble_luck":
            user_data["active_effects"] = user_data.get("active_effects", {})
            user_data["active_effects"]["gamble_luck"] = user_data["active_effects"].get("gamble_luck", 0) + value
            embed.description = f"🍀 Gambling luck increased by {int(value*100)}%!"
            effect_applied = True
            
        elif effect == "random_item":
            # Give random collectible
            collectibles = ["Virtual Trophy", "Digital Art", "NFT Monkey", "Crypto Token"]
            random_item = random.choice(collectibles)
            user_data["inventory"][random_item] = user_data["inventory"].get(random_item, 0) + 1
            embed.description = f"🎁 You received a {random_item}!"
            effect_applied = True
            
        elif effect == "collectible":
            embed.description = f"✨ {item_name} is a valuable collectible! It increases your prestige."
            # Don't consume collectibles
            
        else:
            embed.description = item_data['description']
            
        # Consume item if effect was applied (except collectibles)
        if effect_applied and effect != "collectible":
            inventory[item_name] -= 1
            if inventory[item_name] <= 0:
                del inventory[item_name]
            update_user_data(interaction.user.id, user_data)
            
        await interaction.response.send_message(embed=embed)

async def setup(bot: commands.Bot):
    await bot.add_cog(ShopCog(bot))
