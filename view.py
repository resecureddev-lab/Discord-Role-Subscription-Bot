import discord

class PurchaseView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Purchase Role", custom_id="persistent_view:purchase", style=discord.ButtonStyle.green)
    async def purchase(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Check your new private channel!", ephemeral=True)
