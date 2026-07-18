import discord
from discord.ext import tasks
import aiohttp
import database
import os

def get_config():
    role_id = os.getenv("ROLE_ID_TO_ASSIGN")
    token = os.getenv("BLOCKCYPHER_TOKEN")
    return int(role_id) if role_id else None, token

@tasks.loop(minutes=2.0)
async def check_payments(bot):
    role_id, blockcypher_token = get_config()
    
    # Validation check
    if not role_id or not blockcypher_token:
        print("Error: ROLE_ID_TO_ASSIGN or BLOCKCYPHER_TOKEN is missing in .env")
        return
        
    pending_orders = await database.get_pending_purchases()
    
    async with aiohttp.ClientSession() as session:
        for user_id, address, expected_amount in pending_orders:
            url = f"https://api.blockcypher.com/v1/ltc/main/addrs/{address}/balance?token={blockcypher_token}"
            try:
                async with session.get(url) as response:
                    if response.status == 200:
                        data = await response.json()
                        balance = data.get('final_balance', 0)
                        
                        if balance >= expected_amount:
                            guild = bot.guilds[0] # Note: This assumes the bot is in one main guild
                            member = await guild.fetch_member(user_id)
                            role = guild.get_role(role_id)
                            if role:
                                await member.add_roles(role)
                                await database.mark_as_completed(user_id)
                                print(f"Role assigned to {member.name}")
                    else:
                        print(f"Error checking {address}: {response.status}")
            except Exception as e:
                print(f"Error checking {address}: {e}")
