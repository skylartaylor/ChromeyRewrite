import discord
from discord import app_commands
from discord.ext import commands

from utils import cfg, ChromeyContext, transform_context
from utils.context import PromptData
from utils.framework import PermissionsFailure, admin_and_up


class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @admin_and_up()
    @app_commands.command(description="Change bot's profile picture")
    @app_commands.guilds(cfg.guild_id)
    @transform_context
    async def setpfp(self, ctx: ChromeyContext):
        """Set the bot's profile picture (admin only)"""

        await ctx.defer(ephemeral=True)
        prompt = PromptData(
            value_name="image",
            description="Please attach an image.",
            raw=True)
        _, response = await ctx.prompt(prompt)

        if len(response.attachments) < 1:
            raise commands.BadArgument(
                "Please attach an image to use as the profile picture.")

        await self.bot.user.edit(avatar=await response.attachments[0].read())
        await ctx.send_success("Done!", delete_after=5)


async def setup(bot):
    await bot.add_cog(Admin(bot))
