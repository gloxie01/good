
"""
Advanced Cryptocurrency Trading System for Discord Bot
"""

import discord
from discord import app_commands
from discord.ext import commands
import random
from datetime import datetime, timedelta
from typing import Dict
from config import COLORS, CURRENCY_NAME
from utils.economy import get_user_data, update_user_data
from utils.cooldown_manager import cooldown
from utils.jail_system import prevent_jailed_action as jail_check

# Cryptocurrency data with realistic volatility
CRYPTOCURRENCIES = {
    "BTC": {
        "name": "Bitcoin",
        "symbol": "₿",
        "base_price": 45000,
        "volatility": 0.15,  # 15% max change
        "min_investment": 100,
        "max_investment": 50000
    },
    "ETH": {
        "name": "Ethereum", 
        "symbol": "Ξ",
        "base_price": 2800,
        "volatility": 0.20,  # 20% max change
        "min_investment": 50,
        "max_investment": 30000
    },
    "SOL": {
        "name": "Solana",
        "symbol": "◎",
        "base_price": 120,
        "volatility": 0.25,  # 25% max change
        "min_investment": 25,
        "max_investment": 10000
    },
    "DOGE": {
        "name": "Dogecoin",
        "symbol": "Ð",
        "base_price": 0.25,
        "volatility": 0.35,  # 35% max change (very volatile)
        "min_investment": 10,
        "max_investment": 5000
    },
    "ADA": {
        "name": "Cardano",
        "symbol": "₳", 
        "base_price": 1.20,
        "volatility": 0.22,
        "min_investment": 20,
        "max_investment": 8000
    },
    "AVAX": {
        "name": "Avalanche",
        "symbol": "🔺",
        "base_price": 35,
        "volatility": 0.30,
        "min_investment": 15,
        "max_investment": 6000
    },
    "MATIC": {
        "name": "Polygon",
        "symbol": "🟣",
        "base_price": 1.85,
        "volatility": 0.28,
        "min_investment": 10,
        "max_investment": 4000
    },
    "LINK": {
        "name": "Chainlink",
        "symbol": "🔗",
        "base_price": 15.50,
        "volatility": 0.24,
        "min_investment": 20,
        "max_investment": 7000
    }
}

class CryptoExchange(commands.Cog):
    """Advanced cryptocurrency trading system"""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.price_history = {}
        self.last_update = datetime.now()
        self.update_prices()

    def update_prices(self):
        """Update cryptocurrency prices with realistic volatility"""
        current_time = datetime.now()
        
        # Update prices every 5 minutes
        if (current_time - self.last_update).total_seconds() < 300:
            return
            
        self.last_update = current_time
        
        for crypto, data in CRYPTOCURRENCIES.items():
            # Generate price change based on volatility
            max_change = data["base_price"] * data["volatility"]
            price_change = random.uniform(-max_change, max_change)
            
            # Get current price or use base price
            current_price = self.price_history.get(crypto, {}).get("current", data["base_price"])
            new_price = max(current_price + price_change, data["base_price"] * 0.1)  # Don't go below 10% of base
            
            # Store price history
            if crypto not in self.price_history:
                self.price_history[crypto] = {"history": [], "current": data["base_price"]}
                
            self.price_history[crypto]["history"].append({
                "price": new_price,
                "timestamp": current_time.isoformat(),
                "change": price_change
            })
            
            # Keep only last 24 price points
            if len(self.price_history[crypto]["history"]) > 24:
                self.price_history[crypto]["history"] = self.price_history[crypto]["history"][-24:]
                
            self.price_history[crypto]["current"] = new_price

    def get_current_price(self, crypto: str) -> float:
        """Get current price of cryptocurrency"""
        self.update_prices()
        if crypto in self.price_history:
            return self.price_history[crypto]["current"]
        return CRYPTOCURRENCIES[crypto]["base_price"]

    def get_price_change_24h(self, crypto: str) -> tuple:
        """Get 24h price change percentage and absolute change"""
        if crypto not in self.price_history or len(self.price_history[crypto]["history"]) < 2:
            return 0.0, 0.0
            
        current = self.price_history[crypto]["current"]
        oldest = self.price_history[crypto]["history"][0]["price"]
        
        absolute_change = current - oldest
        percentage_change = (absolute_change / oldest) * 100 if oldest > 0 else 0
        
        return percentage_change, absolute_change

    @app_commands.command(name="crypto_prices", description="View current cryptocurrency prices")
    @cooldown('default')
    @jail_check()
    async def crypto_prices(self, interaction: discord.Interaction):
        """Display current crypto prices"""
        self.update_prices()
        
        embed = discord.Embed(
            title="📈 Cryptocurrency Exchange",
            description="Current market prices:",
            color=COLORS["info"]
        )
        
        for crypto, data in CRYPTOCURRENCIES.items():
            current_price = self.get_current_price(crypto)
            change_pct, change_abs = self.get_price_change_24h(crypto)
            
            # Format price based on value
            if current_price >= 1:
                price_str = f"${current_price:.2f}"
            else:
                price_str = f"${current_price:.6f}"
                
            # Trend indicator
            trend = "📈" if change_pct > 0 else "📉" if change_pct < 0 else "➡️"
            change_str = f"{trend} {change_pct:+.2f}%"
            
            embed.add_field(
                name=f"{data['symbol']} {data['name']} ({crypto})",
                value=f"**{price_str}**\n{change_str}",
                inline=True
            )
            
        embed.set_footer(text="Prices update every 5 minutes • Use /crypto_buy to invest")
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="crypto_buy", description="Buy cryptocurrency")
    @app_commands.describe(
        crypto="Cryptocurrency to buy",
        amount=f"Amount of {CURRENCY_NAME} to invest"
    )
    @app_commands.choices(crypto=[
        app_commands.Choice(name=f"{data['symbol']} {data['name']} ({symbol})", value=symbol)
        for symbol, data in CRYPTOCURRENCIES.items()
    ])
    @cooldown('gambling')
    @jail_check()
    async def crypto_buy(self, interaction: discord.Interaction, crypto: str, amount: int):
        """Buy cryptocurrency"""
        if crypto not in CRYPTOCURRENCIES:
            await interaction.response.send_message("❌ Invalid cryptocurrency!", ephemeral=True)
            return
            
        crypto_data = CRYPTOCURRENCIES[crypto]
        
        if amount < crypto_data["min_investment"]:
            await interaction.response.send_message(f"❌ Minimum investment: {crypto_data['min_investment']:,} {CURRENCY_NAME}!", ephemeral=True)
            return
            
        if amount > crypto_data["max_investment"]:
            await interaction.response.send_message(f"❌ Maximum investment: {crypto_data['max_investment']:,} {CURRENCY_NAME}!", ephemeral=True)
            return

        user_data = get_user_data(interaction.user.id)
        
        if user_data.get("wallet", 0) < amount:
            await interaction.response.send_message(f"❌ You need {amount:,} {CURRENCY_NAME}!", ephemeral=True)
            return

        # Calculate crypto amount based on current price
        current_price = self.get_current_price(crypto)
        crypto_amount = amount / current_price
        
        # Store purchase
        if "crypto_portfolio" not in user_data:
            user_data["crypto_portfolio"] = {}
        if crypto not in user_data["crypto_portfolio"]:
            user_data["crypto_portfolio"][crypto] = {"amount": 0, "invested": 0}
            
        user_data["crypto_portfolio"][crypto]["amount"] += crypto_amount
        user_data["crypto_portfolio"][crypto]["invested"] += amount
        user_data["wallet"] = user_data.get("wallet", 0) - amount
        
        update_user_data(interaction.user.id, user_data)
        
        embed = discord.Embed(
            title="💰 Crypto Purchase Successful!",
            description=f"Bought **{crypto_amount:.6f} {crypto}** for **{amount:,}** {CURRENCY_NAME}",
            color=COLORS["success"]
        )
        embed.add_field(name="Current Price", value=f"${current_price:.6f}" if current_price < 1 else f"${current_price:.2f}", inline=True)
        embed.add_field(name="💰 Remaining Balance", value=f"{user_data['wallet']:,} {CURRENCY_NAME}", inline=True)
        
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="crypto_sell", description="Sell cryptocurrency")
    @app_commands.describe(
        crypto="Cryptocurrency to sell",
        percentage="Percentage of holdings to sell (1-100)"
    )
    @app_commands.choices(crypto=[
        app_commands.Choice(name=f"{data['symbol']} {data['name']} ({symbol})", value=symbol)
        for symbol, data in CRYPTOCURRENCIES.items()
    ])
    @cooldown('gambling')
    @jail_check()
    async def crypto_sell(self, interaction: discord.Interaction, crypto: str, percentage: int = 100):
        """Sell cryptocurrency"""
        if crypto not in CRYPTOCURRENCIES:
            await interaction.response.send_message("❌ Invalid cryptocurrency!", ephemeral=True)
            return
            
        if percentage < 1 or percentage > 100:
            await interaction.response.send_message("❌ Percentage must be between 1-100!", ephemeral=True)
            return

        user_data = get_user_data(interaction.user.id)
        portfolio = user_data.get("crypto_portfolio", {})
        
        if crypto not in portfolio or portfolio[crypto]["amount"] <= 0:
            await interaction.response.send_message(f"❌ You don't own any {crypto}!", ephemeral=True)
            return

        # Calculate sale
        crypto_to_sell = portfolio[crypto]["amount"] * (percentage / 100)
        current_price = self.get_current_price(crypto)
        sale_value = int(crypto_to_sell * current_price)
        
        # Calculate profit/loss
        invested_per_unit = portfolio[crypto]["invested"] / portfolio[crypto]["amount"]
        cost_basis = crypto_to_sell * invested_per_unit
        profit_loss = sale_value - cost_basis
        
        # Update portfolio
        portfolio[crypto]["amount"] -= crypto_to_sell
        portfolio[crypto]["invested"] -= cost_basis
        
        if portfolio[crypto]["amount"] <= 0.000001:  # Remove if essentially zero
            del portfolio[crypto]
            
        user_data["wallet"] = user_data.get("wallet", 0) + sale_value
        update_user_data(interaction.user.id, user_data)
        
        embed = discord.Embed(
            title="💸 Crypto Sale Complete!",
            description=f"Sold **{crypto_to_sell:.6f} {crypto}** for **{sale_value:,}** {CURRENCY_NAME}",
            color=COLORS["success"] if profit_loss >= 0 else COLORS["error"]
        )
        embed.add_field(name="Sale Price", value=f"${current_price:.6f}" if current_price < 1 else f"${current_price:.2f}", inline=True)
        embed.add_field(name="Profit/Loss", value=f"{profit_loss:+,.0f} {CURRENCY_NAME}", inline=True)
        embed.add_field(name="💰 New Balance", value=f"{user_data['wallet']:,} {CURRENCY_NAME}", inline=True)
        
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="crypto_portfolio", description="View your crypto portfolio")
    @cooldown('default')
    @jail_check()
    async def crypto_portfolio(self, interaction: discord.Interaction):
        """Display user's crypto portfolio"""
        user_data = get_user_data(interaction.user.id)
        portfolio = user_data.get("crypto_portfolio", {})
        
        if not portfolio:
            await interaction.response.send_message("📊 Your crypto portfolio is empty!", ephemeral=True)
            return
            
        embed = discord.Embed(
            title="📊 Your Crypto Portfolio",
            color=COLORS["info"]
        )
        
        total_value = 0
        total_invested = 0
        
        for crypto, holdings in portfolio.items():
            if holdings["amount"] <= 0:
                continue
                
            current_price = self.get_current_price(crypto)
            current_value = holdings["amount"] * current_price
            invested = holdings["invested"]
            profit_loss = current_value - invested
            profit_pct = (profit_loss / invested * 100) if invested > 0 else 0
            
            total_value += current_value
            total_invested += invested
            
            crypto_data = CRYPTOCURRENCIES[crypto]
            trend = "📈" if profit_loss >= 0 else "📉"
            
            embed.add_field(
                name=f"{crypto_data['symbol']} {crypto}",
                value=f"**{holdings['amount']:.6f}** {crypto}\n"
                      f"Value: {current_value:,.0f} {CURRENCY_NAME}\n"
                      f"{trend} {profit_loss:+.0f} ({profit_pct:+.1f}%)",
                inline=True
            )
            
        total_profit_loss = total_value - total_invested
        total_profit_pct = (total_profit_loss / total_invested * 100) if total_invested > 0 else 0
        
        embed.add_field(
            name="📊 Portfolio Summary",
            value=f"**Total Value:** {total_value:,.0f} {CURRENCY_NAME}\n"
                  f"**Total Invested:** {total_invested:,.0f} {CURRENCY_NAME}\n"
                  f"**Profit/Loss:** {total_profit_loss:+,.0f} {CURRENCY_NAME} ({total_profit_pct:+.1f}%)",
            inline=False
        )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)

async def setup(bot: commands.Bot):
    await bot.add_cog(CryptoExchange(bot))
