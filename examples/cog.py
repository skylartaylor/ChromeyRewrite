import discord
from discord import app_commands
from discord.ext import commands

import logging
import traceback
from utils.config import cfg
from utils.context import ChromeyContext, transform_context
from utils.framework import PermissionsFailure, mod_and_up, whisper

logger = logging.getLogger(__name__)

"""
Make sure to add the cog to the initial_extensions list
in main.py
"""


class CogName(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.guilds(cfg.guild_id)
    @app_commands.command(description="Make bot say something")
    @transform_context
    @whisper
    @mod_and_up()
    async def say(self, ctx: ChromeyContext, message: str):
        await ctx.respond(message, ephemeral=ctx.whisper)

    @say.error
    async def info_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError):
        if isinstance(error, app_commands.CommandInvokeError):
            error = error.original

        if (isinstance(error, PermissionsFailure)
            or isinstance(error, app_commands.MissingPermissions)
            or isinstance(error, app_commands.BotMissingPermissions)
                or isinstance(error, commands.NoPrivateMessage)):
            ctx = ChromeyContext(interaction)
            await ctx.send_error(error)
        else:
            ctx = ChromeyContext(interaction)
            await ctx.send_error("A fatal error occured. Tell <@109705860275539968> about this.")
            logger.error(traceback.format_exc())


async def setup(bot):
    await bot.add_cog(CogName(bot))
