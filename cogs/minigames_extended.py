
import discord
from discord import app_commands
from discord.ext import commands
import random
import asyncio
from datetime import datetime, timedelta
from config import COLORS, CURRENCY_NAME
from utils.economy import get_user_data, update_user_data

class MinigamesExtendedCog(commands.Cog):
    """Extended minigames with more complex gameplay"""

    def __init__(self, bot):
        self.bot = bot
        self.active_games = {}  # Track ongoing games

    @app_commands.command(name="trivia", description="Play a trivia game for rewards")
    async def trivia(self, interaction: discord.Interaction):
        """Trivia minigame"""
        if interaction.user.id in self.active_games:
            await interaction.response.send_message("❌ You're already in a game!", ephemeral=True)
            return

        # Simple trivia questions
        questions = [
            {"question": "What is the capital of France?", "answer": "paris", "options": ["London", "Berlin", "Paris", "Madrid"]},
            {"question": "What is 2 + 2?", "answer": "4", "options": ["3", "4", "5", "6"]},
            {"question": "What color do you get when you mix red and blue?", "answer": "purple", "options": ["Green", "Purple", "Orange", "Yellow"]},
            {"question": "How many days are in a week?", "answer": "7", "options": ["5", "6", "7", "8"]},
            {"question": "What is the largest planet in our solar system?", "answer": "jupiter", "options": ["Earth", "Mars", "Jupiter", "Saturn"]}
        ]

        question_data = random.choice(questions)
        self.active_games[interaction.user.id] = {"type": "trivia", "answer": question_data["answer"]}

        embed = discord.Embed(
            title="🧠 Trivia Time!",
            description=question_data["question"],
            color=COLORS["info"]
        )

        options_text = ""
        for i, option in enumerate(question_data["options"], 1):
            options_text += f"{i}. {option}\n"

        embed.add_field(name="Options:", value=options_text, inline=False)
        embed.set_footer(text="Type your answer in chat! You have 30 seconds.")

        await interaction.response.send_message(embed=embed)

        # Wait for answer
        def check(message):
            return (message.author.id == interaction.user.id and 
                   message.channel.id == interaction.channel.id)

        try:
            message = await self.bot.wait_for('message', check=check, timeout=30.0)
            user_answer = message.content.lower().strip()

            if user_answer == question_data["answer"] or user_answer in [str(i) for i, opt in enumerate(question_data["options"], 1) if opt.lower() == question_data["answer"]]:
                # Correct answer
                reward = random.randint(100, 300)
                user_data = get_user_data(interaction.user.id)
                user_data["wallet"] = user_data.get("wallet", 0) + reward
                update_user_data(interaction.user.id, user_data)

                embed = discord.Embed(
                    title="🎉 Correct!",
                    description=f"You earned {reward:,} {CURRENCY_NAME}!",
                    color=COLORS["success"]
                )
            else:
                embed = discord.Embed(
                    title="❌ Wrong!",
                    description=f"The correct answer was: **{question_data['answer'].title()}**",
                    color=COLORS["error"]
                )

            await message.reply(embed=embed)

        except asyncio.TimeoutError:
            embed = discord.Embed(
                title="⏰ Time's Up!",
                description=f"The correct answer was: **{question_data['answer'].title()}**",
                color=COLORS["warning"]
            )
            await interaction.followup.send(embed=embed)

        finally:
            if interaction.user.id in self.active_games:
                del self.active_games[interaction.user.id]

    @app_commands.command(name="memory", description="Test your memory for rewards")
    async def memory(self, interaction: discord.Interaction):
        """Memory game"""
        if interaction.user.id in self.active_games:
            await interaction.response.send_message("❌ You're already in a game!", ephemeral=True)
            return

        # Generate sequence
        emojis = ["🔴", "🔵", "🟢", "🟡", "🟣", "🟠"]
        sequence_length = random.randint(3, 6)
        sequence = [random.choice(emojis) for _ in range(sequence_length)]

        self.active_games[interaction.user.id] = {"type": "memory", "sequence": sequence}

        embed = discord.Embed(
            title="🧠 Memory Game!",
            description="Memorize this sequence:",
            color=COLORS["info"]
        )
        embed.add_field(name="Sequence:", value=" ".join(sequence), inline=False)
        embed.set_footer(text="You have 10 seconds to memorize!")

        await interaction.response.send_message(embed=embed)
        await asyncio.sleep(10)

        # Ask for sequence
        embed = discord.Embed(
            title="🤔 What was the sequence?",
            description="Type the sequence using the emojis (spaces between them):",
            color=COLORS["warning"]
        )
        await interaction.followup.send(embed=embed)

        def check(message):
            return (message.author.id == interaction.user.id and 
                   message.channel.id == interaction.channel.id)

        try:
            message = await self.bot.wait_for('message', check=check, timeout=30.0)
            user_sequence = message.content.strip().split()

            if user_sequence == sequence:
                # Correct!
                reward = sequence_length * 50
                user_data = get_user_data(interaction.user.id)
                user_data["wallet"] = user_data.get("wallet", 0) + reward
                update_user_data(interaction.user.id, user_data)

                embed = discord.Embed(
                    title="🎉 Perfect Memory!",
                    description=f"You earned {reward:,} {CURRENCY_NAME}!",
                    color=COLORS["success"]
                )
            else:
                embed = discord.Embed(
                    title="❌ Wrong!",
                    description=f"The correct sequence was: {' '.join(sequence)}",
                    color=COLORS["error"]
                )

            await message.reply(embed=embed)

        except asyncio.TimeoutError:
            embed = discord.Embed(
                title="⏰ Time's Up!",
                description=f"The correct sequence was: {' '.join(sequence)}",
                color=COLORS["warning"]
            )
            await interaction.followup.send(embed=embed)

        finally:
            if interaction.user.id in self.active_games:
                del self.active_games[interaction.user.id]

    @app_commands.command(name="reaction", description="Test your reaction time")
    async def reaction(self, interaction: discord.Interaction):
        """Reaction time game"""
        if interaction.user.id in self.active_games:
            await interaction.response.send_message("❌ You're already in a game!", ephemeral=True)
            return

        self.active_games[interaction.user.id] = {"type": "reaction"}

        embed = discord.Embed(
            title="⚡ Reaction Test!",
            description="Get ready! Click the reaction when it appears!",
            color=COLORS["info"]
        )
        await interaction.response.send_message(embed=embed)

        # Wait random time
        wait_time = random.uniform(2, 8)
        await asyncio.sleep(wait_time)

        # Send the reaction message
        start_time = datetime.now()
        embed = discord.Embed(
            title="🔥 REACT NOW!",
            description="Click the ⚡ reaction as fast as you can!",
            color=COLORS["warning"]
        )
        msg = await interaction.followup.send(embed=embed)
        await msg.add_reaction("⚡")

        def check(reaction, user):
            return (user.id == interaction.user.id and 
                   str(reaction.emoji) == "⚡" and
                   reaction.message.id == msg.id)

        try:
            reaction, user = await self.bot.wait_for('reaction_add', check=check, timeout=5.0)
            reaction_time = (datetime.now() - start_time).total_seconds()

            # Calculate reward based on reaction time
            if reaction_time < 1:
                reward = 500
                grade = "Amazing! 🔥"
            elif reaction_time < 2:
                reward = 300
                grade = "Great! 👍"
            elif reaction_time < 3:
                reward = 200
                grade = "Good! 👌"
            else:
                reward = 100
                grade = "Okay! 😐"

            user_data = get_user_data(interaction.user.id)
            user_data["wallet"] = user_data.get("wallet", 0) + reward
            update_user_data(interaction.user.id, user_data)

            embed = discord.Embed(
                title="⚡ Results!",
                description=f"Reaction time: **{reaction_time:.3f}s**\nGrade: {grade}\nReward: {reward:,} {CURRENCY_NAME}",
                color=COLORS["success"]
            )
            await interaction.followup.send(embed=embed)

        except asyncio.TimeoutError:
            embed = discord.Embed(
                title="😴 Too Slow!",
                description="You didn't react in time!",
                color=COLORS["error"]
            )
            await interaction.followup.send(embed=embed)

        finally:
            if interaction.user.id in self.active_games:
                del self.active_games[interaction.user.id]

async def setup(bot):
    """Load the MinigamesExtended cog"""
    await bot.add_cog(MinigamesExtendedCog(bot))
