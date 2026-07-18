import os
import discord
from discord.ext import commands
from dotenv import load_dotenv
import database
import aiohttp
import qrcode
import io
from payment_monitor import check_payments

# Load .env
load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")
RAW_ROLE_ID = os.getenv("ROLE_ID_TO_ASSIGN")
BLOCKCYPHER_TOKEN = os.getenv("BLOCKCYPHER_TOKEN")
PRICE_IN_LTC = float(os.getenv("PRICE_IN_LTC", "0.005")) 

if RAW_ROLE_ID is None:
    raise ValueError("ERROR: ROLE_ID_TO_ASSIGN is missing in your .env file!")
ROLE_ID = int(RAW_ROLE_ID)

async def get_ltc_usd_price():
    # Public API to get current exchange rate
    url = "https://api.coinbase.com/v2/prices/LTC-USD/spot"
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as resp:
                data = await resp.json()
                return float(data['data']['amount'])
    except:
        return 0.0

class TicketView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Check Payment", custom_id="check_payment", style=discord.ButtonStyle.blurple)
    async def check(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Checking blockchain...", ephemeral=True)

    @discord.ui.button(label="Cancel Order", custom_id="cancel_order", style=discord.ButtonStyle.red)
    async def cancel(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.channel.delete()

class PurchaseView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="🛒 Purchase Claim", custom_id="persistent_view:purchase", style=discord.ButtonStyle.green)
    async def purchase(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        
        try:
            url = f"https://api.blockcypher.com/v1/ltc/main/addrs?token={BLOCKCYPHER_TOKEN}"
            async with aiohttp.ClientSession() as session:
                async with session.post(url) as resp:
                    data = await resp.json()
                    address = data.get('address')
            
            if not address:
                await interaction.followup.send("Failed to generate payment address.", ephemeral=True)
                return

            # Calculate Price
            amount_to_pay = int(PRICE_IN_LTC * 100000000)
            ltc_price_usd = await get_ltc_usd_price()
            price_usd = PRICE_IN_LTC * ltc_price_usd
            
            await database.add_pending_purchase(interaction.user.id, address, amount_to_pay)
            
            # Create Private Channel
            guild = interaction.guild
            overwrites = {
                guild.default_role: discord.PermissionOverwrite(read_messages=False),
                interaction.user: discord.PermissionOverwrite(read_messages=True, send_messages=True),
                guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True)
            }
            channel = await guild.create_text_channel(name=f"order-{interaction.user.name}", overwrites=overwrites)
            
            # Generate QR Code
            qr = qrcode.make(address)
            buffer = io.BytesIO()
            qr.save(buffer, format="PNG")
            buffer.seek(0)
            file = discord.File(fp=buffer, filename="qr.png")
            
            # Send Embed
            embed = discord.Embed(title="Payment Instructions", color=discord.Color.green())
            embed.add_field(name="Address", value=f"`{address}`", inline=False)
            embed.add_field(name="LTC", value=f"{PRICE_IN_LTC}", inline=True)
            embed.add_field(name="USD", value=f"${price_usd:.2f}", inline=True)
            embed.set_thumbnail(url="attachment://qr.png")
            
            await channel.send(embed=embed, file=file, view=TicketView())
            await interaction.followup.send(f"Channel created: {channel.mention}", ephemeral=True)
            
        except Exception as e:
            print(f"Error in button callback: {e}")
            await interaction.followup.send("An error occurred.", ephemeral=True)

class MyBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(command_prefix="!", intents=intents)

    async def setup_hook(self):
        await database.init_db()
        self.add_view(PurchaseView())
        self.add_view(TicketView())
        check_payments.start(self)

bot = MyBot()

@bot.command()
@commands.has_permissions(administrator=True)
async def panel_send(ctx):
    # Fetch current price for display
    ltc_price_usd = await get_ltc_usd_price()
    price_usd = PRICE_IN_LTC * ltc_price_usd

    # Create the Informational Embed
    embed = discord.Embed(
        title="Role Purchase", 
        description="", 
        color=discord.Color.blue()
    )
    embed.add_field(name="LTC", value=f"{PRICE_IN_LTC} LTC", inline=True)
    embed.add_field(name="USD", value=f"${price_usd:.2f}", inline=True)
    embed.add_field(name="Accepted Currency", value="LTC", inline=False)
    embed.add_field(name="Duration:", value="30 Days", inline=True)

    await ctx.send(embed=embed, view=PurchaseView())

if __name__ == "__main__":
    bot.run(TOKEN)
