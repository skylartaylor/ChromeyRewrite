import discord
from discord import Color, Embed, app_commands
from discord.ext import commands

from utils import cfg, ChromeyContext, transform_context
from utils.framework.autocompleters import board_autocompleter, device_autocompleter, get_skylar_api
from utils.framework import PermissionsFailure
from utils.menu import Menu


async def format_devices_page(_, entries, current_page, all_pages):
    embed = Embed(
        title=f'Search results', color=Color.blurple())
    for v in entries:
        embed.add_field(name=v[0], value=(
            v[1][:250] + '...') if len(v[1]) > 250 else v[1], inline=False)
    embed.set_footer(text=f"Page {current_page} of {len(all_pages)}")
    return embed


class Devices(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(description="Retreive the brand name for a given Chromebook board name")
    @app_commands.guilds(cfg.guild_id)
    @app_commands.describe(board="Board name to convert")
    @app_commands.autocomplete(board=board_autocompleter)
    @transform_context
    async def board2device(self, ctx: ChromeyContext, board: str):
        """Retreive the brand name for a given Chromebook board name"""

        # case insensitivity
        board = board.lower()

        # fetch data from skylar's API
        response = await get_skylar_api()
        if response is None:
            raise commands.BadArgument(
                "An error occurred communicating with the API.")

        devices = [device for device in response if device.get(
            "Codename").lower() == board.lower()]
        if not devices:
            raise commands.BadArgument("A board with that name was not found!")

        device_match = devices[0]

        await ctx.respond(embed=Embed(title=f'{device_match["Codename"]} belongs to...', color=Color(value=0x37b83b), description=device_match["Brand names"]).set_footer(text=f"Powered by https://cros.tech/ (by Skylar), requested by {ctx.author.name}#{ctx.author.discriminator}", icon_url=ctx.author.display_avatar))

    @app_commands.command(description="Retrieve the board name from a specified brand name as a search term")
    @app_commands.guilds(cfg.guild_id)
    @app_commands.describe(search_term="Model name to search for")
    @app_commands.autocomplete(search_term=device_autocompleter)
    @transform_context
    async def device2board(self, ctx: ChromeyContext, search_term: str):
        """Retrieve the board name from a specified brand name as a search term"""

        if search_term == "":
            raise commands.BadArgument(
                "You need to supply a boardname! Example: `!d2b acer chromebook`")

        search_term = search_term.lower()

        # fetch data from skylar's API
        response = await get_skylar_api()
        if response is None:
            raise commands.BadArgument(
                "An error occurred communicating with the API.")

        search_results = [(device["Codename"], device["Brand names"])
                          for device in response if 'Brand names' in device and search_term in device['Brand names'].lower()]

        if not search_results:
            raise commands.BadArgument("A board with that name was not found!")

        menu = Menu(ctx, search_results, per_page=8, page_formatter=format_devices_page, whisper=ctx.whisper)
        await menu.start()

    @app_commands.command(description="Get ChromeOS version data for a specified Chromebook board name")
    @app_commands.guilds(cfg.guild_id)
    @app_commands.describe(board="Name of board to get updates for")
    @app_commands.autocomplete(board=board_autocompleter)
    @transform_context
    async def updates(self, ctx: ChromeyContext, board: str):
        """Get ChromeOS version data for a specified Chromebook board name"""

        # ensure the board arg is only alphabetical chars
        if (not board.isalpha()):
            raise commands.BadArgument(
                "The board should only be alphabetical characters!")

        # case insensitivity
        board = board.lower()

        # fetch data from skylar's API
        data = await get_skylar_api()

        # loop through response to find board
        devices = [d for d in data if d['Codename'] == board]
        if not devices:
            raise commands.BadArgument("Couldn't find a result with that boardname!")

        data_board = devices[0]

        embed = Embed(
            title=f"ChromeOS update status for {board}", color=Color(value=0x37b83b))
        version = data_board["Stable"].split("<br>")
        embed.add_field(
            name=f'Stable Channel', value=f'**Version**: {version[1]}\n**Platform**: {version[0]}')

        version = data_board["Beta"].split("<br>")
        if len(version) == 2:
            embed.add_field(
                name=f'Beta Channel', value=f'**Version**: {version[1]}\n**Platform**: {version[0]}')
        else:
            embed.add_field(name=f'Beta Channel',
                            value=f'**Version**: {data_board["Beta"]}')

        version = data_board["Dev"].split("<br>")
        if len(version) == 2:
            embed.add_field(
                name=f'Dev Channel', value=f'**Version**: {version[1]}\n**Platform**: {version[0]}')
        else:
            embed.add_field(name=f'Dev Channel',
                            value=f'**Version**: {data_board["Dev"]}')

        if (data_board["Canary"] is not None):
            version = data_board["Canary"].split("<br>")
            if len(version) == 2:
                embed.add_field(
                    name=f'Canary Channel', value=f'**Version**: {version[1]}\n**Platform**: {version[0]}')

        embed.set_footer(
            text=f"Powered by https://cros.tech/ (by Skylar), requested by {ctx.author.name}#{ctx.author.discriminator}", icon_url=ctx.author.display_avatar)
        await ctx.respond(embed=embed)


async def setup(bot):
    await bot.add_cog(Devices(bot))
