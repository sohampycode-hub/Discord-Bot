import discord
from discord.ext import commands 
import logging
from dotenv import load_dotenv
import json 
import os 
import webserver 

ENV_DISCORD_TOKEN = "YOUR_DISCORD_TOKEN" # MAKE A FILE NAMED .env AND ADD THIS LINE THERE WITH YOUR ACTUAL DISCORD TOKEN IN THE PLACE OF YOUR_DISCORD_TOKEN 

load_dotenv()
token = os.getenv(ENV_DISCORD_TOKEN)
if not token:
    raise RuntimeError(f"{ENV_DISCORD_TOKEN} not found in environment variables. "
                       f"Please set it in your .env file or as an environment variable.")

handler = logging.FileHandler(filename='discord.log', encoding='utf-8', mode='w')
intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix='/', intents=intents)

FINANCE_FILE = "finance_data.json"

def load_data():
    """Loads the finance data from the JSON file."""
    if os.path.exists(FINANCE_FILE):
        with open(FINANCE_FILE, "r") as f:
            return json.load(f)
    return {}

def save_data(data):
    """Saves the finance data to the JSON file."""
    with open(FINANCE_FILE, "w") as f:
        json.dump(data, f, indent=4)

@bot.event
async def on_ready():
    """Event that fires when the bot is ready and connected to Discord."""
    print(f"Logged in as {bot.user.name}")
    await bot.change_presence(activity=discord.Game(name="Managing finances!"))
    # Sync slash commands with Discord.
    try:
        synced = await bot.tree.sync()
        print(f"Synced {len(synced)} command(s).")
    except Exception as e:
        print(f"Failed to sync commands: {e}")

@bot.tree.error
async def on_tree_error(interaction: discord.Interaction, error: discord.app_commands.AppCommandError):
    # This will catch errors from all tree commands
    if isinstance(error, commands.MissingPermissions):
        await interaction.response.send_message("You do not have the required permissions to use this command.", ephemeral=True)
    else:
        print(f"An unhandled error occurred: {error}")
        await interaction.response.send_message("An unexpected error occurred while processing your command.", ephemeral=True)

@bot.tree.command(name="add_cash", description="Add cash to a member's balance. (Admin only)")
@commands.has_permissions(administrator=True)
async def add_cash(interaction: discord.Interaction, member: discord.Member, amount: float):
    """
    Adds a specified amount of cash to a user's balance.
    This command is restricted to administrators.

    Args:
        interaction (discord.Interaction): The interaction object.
        member (discord.Member): The member whose balance to update.
        amount (float): The amount of cash to add.
    """
    if amount <= 0:
        await interaction.response.send_message("Please provide a positive amount.", ephemeral=True)
        return

    data = load_data()
    # Use the member's user ID as the key for data storage.
    user_id = str(member.id)
    
    if user_id not in data:
        data[user_id] = {"balance": 0.0, "transactions": []}
    
    data[user_id]["balance"] += amount
    data[user_id]["transactions"].append({"type": "add", "amount": amount, "timestamp": interaction.created_at.isoformat()})
    
    save_data(data)
    
    await interaction.response.send_message(
        f"Successfully added £{amount:.2f} to {member.mention}'s balance. "
        f"Their new balance is **£{data[user_id]['balance']:.2f}**.",
        ephemeral=False
    )

@bot.tree.command(name="remove_cash", description="Remove cash from a member's balance. (Admin only)")
@commands.has_permissions(administrator=True)
async def remove_cash(interaction: discord.Interaction, member: discord.Member, amount: float):
    """
    Removes a specified amount of cash from a user's balance.
    This command is restricted to administrators.

    Args:
        interaction (discord.Interaction): The interaction object.
        member (discord.Member): The member whose balance to update.
        amount (float): The amount of cash to remove.
    """
    if amount <= 0:
        await interaction.response.send_message("Please provide a positive amount.", ephemeral=True)
        return

    data = load_data()
    user_id = str(member.id)

    if user_id not in data or data[user_id]["balance"] < amount:
        await interaction.response.send_message(
            f"{member.mention} does not have enough cash to remove £{amount:.2f}.",
            ephemeral=True
        )
        return
        
    data[user_id]["balance"] -= amount
    data[user_id]["transactions"].append({"type": "remove", "amount": amount, "timestamp": interaction.created_at.isoformat()})
    
    save_data(data)
    
    await interaction.response.send_message(
        f"Successfully removed £{amount:.2f} from {member.mention}'s balance. "
        f"Their new balance is **£{data[user_id]['balance']:.2f}**.",
        ephemeral=False
    )

@bot.tree.command(name="balance", description="Shows the balance of a member.")
async def balance(interaction: discord.Interaction, member: discord.Member = None):
    """
    Shows the balance of the specified member or the user who used the command.
    This command is available to all members.

    Args:
        interaction (discord.Interaction): The interaction object.
        member (discord.Member, optional): The member whose balance to show. Defaults to the user who used the command.
    """
    if member is None:
        member = interaction.user
    
    data = load_data()
    user_id = str(member.id)
    
    if user_id in data:
        balance_amount = data[user_id]["balance"]
        await interaction.response.send_message(
            f"{member.mention}'s current balance is **£{balance_amount:.2f}**.",
            ephemeral=False
        )
    else:
        await interaction.response.send_message(
            f"{member.mention} does not have a registered account yet. "
            "Use `/add_cash` to create one.",
            ephemeral=True
        )

webserver.keep_alive()
bot.run(token, log_handler=handler, log_level=logging.DEBUG)  

