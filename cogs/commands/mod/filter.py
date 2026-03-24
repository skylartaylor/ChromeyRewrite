import discord
from discord import app_commands
from discord.ext import commands

from data.model.filterword import FilterWord
from data.services.guild_service import guild_service
from data.services.user_service import user_service
from utils import cfg, ChromeyContext, transform_context
from utils.views.menu import Menu
from utils.framework import PermissionsFailure, admin_and_up, always_whisper, mod_and_up
from utils.framework.permissions import gatekeeper
from typing import List


def format_filter_page(_, entries, current_page, all_pages):
    """Formats the page for the filtered words embed

    Parameters
    ----------
    entry : dict
        "The dictionary for the entry"
    all_pages : list
        "All entries that we will eventually iterate through"
    current_page : number
        "The number of the page that we are currently on"

    Returns
    -------
    discord.Embed
        "The embed that we will send"

    """
    embed = discord.Embed(
        title=f'Filtered words', color=discord.Color.blurple())
    for word in entries:
        notify_flag = ""
        pirate_flag = ""
        if word.notify:
            notify_flag = "🔔"
        if word.silent_filter:
            pirate_flag = "🏴‍☠️"
        embed.add_field(name=word.word, value=f"Bypassed by: {gatekeeper.level_info(word.bypass)}\nFlags: {notify_flag}{pirate_flag}")
    embed.set_footer(
        text=f"Page {current_page} of {len(all_pages)}")
    return embed


async def _filterwords_autocomplete(interaction: discord.Interaction, current: str) -> List[app_commands.Choice[str]]:
    words = [word.word for word in guild_service.get_guild().filter_words]
    words.sort()
    return [app_commands.Choice(name=word, value=word) for word in words if str(word).startswith(str(current))][:25]


class Filters(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(description="Toggles bot pinging for reports when offline.")
    @app_commands.guilds(cfg.guild_id)
    @app_commands.describe(should_ping="Do you want to get pinged?")
    @mod_and_up()
    @always_whisper
    @transform_context
    async def offlineping(self, ctx: ChromeyContext, should_ping: bool = None):
        """Toggles bot pinging for reports when offline

        Example usage
        --------------
        /offlineping val:<value>

        Parameters
        ----------
        val : bool
            "True or False, if you want pings or not"

        """

        cur = user_service.get_user(ctx.author.id)

        if should_ping is None:
            should_ping = not cur.offline_report_ping

        cur.offline_report_ping = should_ping
        cur.save()

        if should_ping:
            await ctx.send_success("You will now be pinged for reports when offline")
        else:
            await ctx.send_warning("You will no longer be pinged for reports when offline")

    _filter = app_commands.Group(name="filter", description="Interact with filter", guild_ids=[cfg.guild_id])

    @_filter.command(description="Add a word to filter")
    @app_commands.describe(notify="Whether to generate a report or not when this word is filtered", bypass="Level that bypasses this filter", phrase="Phrase to filter")
    @mod_and_up()
    @transform_context
    async def add(self, ctx: ChromeyContext, notify: bool, bypass: int, phrase: str) -> None:
        """Adds a word to filter (admin only)

        Example usage
        -------------
        /filter add notify:<shouldnotify> bypass:<bypasslevel> <phrase>

        Parameters
        ----------
        notify : bool
            "Whether to generate a report or not when this word is filtered"
        bypass : int
            "Level that can bypass this word"
        phrase : str
            "Phrase to filter"
        """

        fw = FilterWord()
        fw.bypass = bypass
        fw.notify = notify
        fw.word = phrase

        if not guild_service.add_filtered_word(fw):
            raise commands.BadArgument("That word is already filtered!")

        phrase = discord.utils.escape_markdown(phrase)
        phrase = discord.utils.escape_mentions(phrase)

        await ctx.send_success(title="Added new word to filter!", description=f"This filter {'will' if notify else 'will not'} ping for reports, level {bypass} can bypass it, and the phrase is `{phrase}`")

    @_filter.command(description="List filtered words", name="list")
    @mod_and_up()
    @transform_context
    async def _list(self, ctx: ChromeyContext):
        """Lists filtered words (admin only)

        Example usage
        -------------
        /filter list

        """

        filters = guild_service.get_guild().filter_words
        if len(filters) == 0:
            raise commands.BadArgument("The filterlist is currently empty. Please add a word using `/filter`.")

        filters = sorted(filters, key=lambda word: word.word.lower())

        menu = Menu(ctx, filters, per_page=12, page_formatter=format_filter_page, whisper=False)
        await menu.start()

    @_filter.command(description="Remove word from filter")
    @app_commands.describe(word="Word to remove")
    @mod_and_up()
    @transform_context
    async def remove(self, ctx: ChromeyContext, word: str):
        """Removes a word from filter (admin only)

        Example usage
        --------------
        /filter remove <word>

        Parameters
        ----------
        word : str
            "Word to remove"

        """

        word = word.lower()

        words = guild_service.get_guild().filter_words
        words = list(filter(lambda w: w.word.lower() == word.lower(), words))

        if len(words) > 0:
            guild_service.remove_filtered_word(words[0].word)
            await ctx.send_success("Deleted!")
        else:
            await ctx.send_warning("That word is not filtered.", delete_after=5)

    @remove.autocomplete("word")
    async def remove_word_autocomplete(self, interaction: discord.Interaction, current: str):
        return await _filterwords_autocomplete(interaction, current)

    @app_commands.command(description="Whitelist a guild from invite filter")
    @app_commands.guilds(cfg.guild_id)
    @app_commands.describe(id="Guild ID to whitelist")
    @admin_and_up()
    @transform_context
    async def whitelist(self, ctx: ChromeyContext, id: str):
        """Whitelists a guild from invite filter (admin only)

        Example usage
        --------------
        /whitelist <guildid>

        Parameters
        ----------
        id : int
            "ID of guild to whitelist"

        """

        try:
            id = int(id)
        except ValueError:
            raise commands.BadArgument("Invalid ID!")

        if guild_service.add_whitelisted_guild(id):
            await ctx.send_success("Whitelisted.")
        else:
            await ctx.send_warning("That server is already whitelisted.", delete_after=5)

    @app_commands.command(description="Blacklist a guild from invite filter")
    @app_commands.guilds(cfg.guild_id)
    @app_commands.describe(id="Guild ID to blacklist")
    @admin_and_up()
    @transform_context
    async def blacklist(self, ctx: ChromeyContext, id: str):
        """Blacklists a guild from invite filter (admin only)

        Example usage
        --------------
        /blacklist <guildid>

        Parameters
        ----------
        id : int
            "ID of guild to blacklist"

        """

        try:
            id = int(id)
        except ValueError:
            raise commands.BadArgument("Invalid ID!")

        if guild_service.remove_whitelisted_guild(id):
            await ctx.send_success("Blacklisted.")
        else:
            await ctx.send_warning("That server is already blacklisted.", delete_after=5)

    @app_commands.command(description="Ignore channel in filter")
    @app_commands.guilds(cfg.guild_id)
    @app_commands.describe(channel="Channel to ignore")
    @admin_and_up()
    @transform_context
    async def ignorechannel(self, ctx: ChromeyContext, channel: discord.TextChannel) -> None:
        """Ignores channel in filter (admin only)

        Example usage
        -------------
        /ignorechannel <channel>

        Parameters
        ----------
        channel : discord.Channel
            "Channel to ignore"

        """

        if guild_service.add_ignored_channel(channel.id):
            await ctx.send_success(f"The filter will no longer run in {channel.mention}.")
        else:
            await ctx.send_warning("That channel is already ignored.", delete_after=5)

    @app_commands.command(description="Unignore channel in filter")
    @app_commands.guilds(cfg.guild_id)
    @app_commands.describe(channel="Channel to unignore")
    @admin_and_up()
    @transform_context
    async def unignorechannel(self, ctx: ChromeyContext, channel: discord.TextChannel) -> None:
        """Unignores channel in filter (admin only)

        Example usage
        -------------
        /unignorechannel <channel>

        Parameters
        ----------
        channel : discord.Channel
            "Channel to unignore"

        """

        if guild_service.remove_ignored_channel(channel.id):
            await ctx.send_success(f"Resumed filtering in {channel.mention}.")
        else:
            await ctx.send_warning("That channel is not already ignored.", delete_after=5)

    @app_commands.command(description="Disabling enhanced filter checks on a word")
    @app_commands.guilds(cfg.guild_id)
    @app_commands.describe(word="Word to mark as false positive")
    @mod_and_up()
    @transform_context
    async def falsepositive(self, ctx: ChromeyContext, word: str):
        """Disabling enhanced filter checks on a word (admin only)

        Example usage
        --------------
        /falsepositive <word>

        Parameters
        ----------
        word : str
            "Word to mark as false positive"

        """

        word = word.lower()

        words = guild_service.get_guild().filter_words
        words = list(filter(lambda w: w.word.lower() == word.lower(), words))

        if len(words) > 0:
            words[0].false_positive = not words[0].false_positive
            if guild_service.update_filtered_word(words[0]):
                await ctx.send_success("Marked as potential false positive, we won't perform the enhanced checks on it!" if words[0].false_positive else "Removed as potential false positive.")
            else:
                raise commands.BadArgument("Unexpected error occured trying to mark as false positive!")
        else:
            await ctx.send_warning("That word is not filtered.", delete_after=5)

    @falsepositive.autocomplete("word")
    async def falsepositive_word_autocomplete(self, interaction: discord.Interaction, current: str):
        return await _filterwords_autocomplete(interaction, current)

    @app_commands.command(description="Toggle silent filtering on a word")
    @app_commands.guilds(cfg.guild_id)
    @app_commands.describe(word="Word to toggle silent filtering on")
    @mod_and_up()
    @transform_context
    async def silent_filter(self, ctx: ChromeyContext, word: str):
        """Toggle silent filtering on a word. When enabled, the message will be
        deleted without notifying the user or generating a report.

        Example usage
        --------------
        /silent_filter <word>

        Parameters
        ----------
        word : str
            "Word to toggle silent filtering on"

        """

        word = word.lower()

        words = guild_service.get_guild().filter_words
        words = list(filter(lambda w: w.word.lower() == word.lower(), words))

        if len(words) > 0:
            words[0].silent_filter = not words[0].silent_filter
            if guild_service.update_filtered_word(words[0]):
                await ctx.send_success("Silent filtering **enabled** for this word. Messages will be deleted without notification." if words[0].silent_filter else "Silent filtering **disabled** for this word.")
            else:
                raise commands.BadArgument("Unexpected error occured trying to toggle silent filter!")
        else:
            await ctx.send_warning("That word is not filtered.", delete_after=5)

    @silent_filter.autocomplete("word")
    async def silent_filter_word_autocomplete(self, interaction: discord.Interaction, current: str):
        return await _filterwords_autocomplete(interaction, current)


async def setup(bot):
    await bot.add_cog(Filters(bot))
