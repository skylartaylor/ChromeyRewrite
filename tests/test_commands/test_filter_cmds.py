"""Tests for filter management commands (cogs/commands/mod/filter.py).

Covers: filter add/remove/list, silent_filter, falsepositive,
        whitelist, blacklist, ignorechannel, unignorechannel, offlineping.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

import discord
from discord.ext import commands

from data.model.filterword import FilterWord
from tests.mocks.discord_mocks import (
    make_mock_bot, make_mock_guild, make_mock_member,
    make_mock_channel, make_mock_interaction,
)
from tests.mocks.db_mocks import MockGuildService, MockUserService


def _make_interaction(author, guild, bot, channel=None):
    """Build a mock interaction suitable for transform_context decorator."""
    if channel is None:
        channel = guild.get_channel(2001)
        if channel is None:
            channel = make_mock_channel(2001, "offtopic")
    interaction = make_mock_interaction(author, guild, channel, bot=bot)
    return interaction


@pytest.fixture
def mock_guild_svc():
    return MockGuildService()


@pytest.fixture
def mock_user_svc():
    return MockUserService()


@pytest.fixture
def filter_cog(bot, mock_guild_svc, mock_user_svc):
    """Import and instantiate the Filters cog with patched services."""
    with patch("cogs.commands.mod.filter.cfg") as mock_cfg, \
         patch("cogs.commands.mod.filter.guild_service", mock_guild_svc), \
         patch("cogs.commands.mod.filter.user_service", mock_user_svc):
        mock_cfg.guild_id = 123456789
        mock_cfg.guild_owner_id = 500
        mock_cfg.roles = MagicMock()
        mock_cfg.channels = MagicMock()

        from cogs.commands.mod.filter import Filters
        cog = Filters(bot)
        yield cog


# =========================================================================
# filter add
# =========================================================================

class TestFilterAdd:
    """Tests for /filter add."""

    @pytest.mark.asyncio
    async def test_add_word(self, filter_cog, bot, guild, mod_member, mock_guild_svc):
        """Adding a new word succeeds and calls send_success."""
        interaction = _make_interaction(mod_member, guild, bot)
        await filter_cog.add.callback(filter_cog, interaction, True, 2, "badword")

        interaction.response.send_message.assert_called_once()
        call_kwargs = interaction.response.send_message.call_args.kwargs
        embed = call_kwargs["embed"]
        assert "Added" in embed.title or "added" in embed.description.lower() if embed.description else "Added" in embed.title

    @pytest.mark.asyncio
    async def test_add_duplicate_word(self, filter_cog, bot, guild, mod_member, mock_guild_svc):
        """Adding a word that already exists raises BadArgument."""
        # Pre-populate the filter list
        fw = FilterWord()
        fw.word = "badword"
        fw.notify = True
        fw.bypass = 2
        mock_guild_svc._guild.filter_words.append(fw)

        # Mock add_filtered_word to return False for duplicate
        mock_guild_svc.add_filtered_word = MagicMock(return_value=False)

        interaction = _make_interaction(mod_member, guild, bot)
        with pytest.raises(commands.BadArgument, match="already filtered"):
            await filter_cog.add.callback(filter_cog, interaction, True, 2, "badword")


# =========================================================================
# filter remove
# =========================================================================

class TestFilterRemove:
    """Tests for /filter remove."""

    @pytest.mark.asyncio
    async def test_remove_existing_word(self, filter_cog, bot, guild, mod_member, mock_guild_svc):
        """Removing an existing word succeeds."""
        fw = FilterWord()
        fw.word = "badword"
        fw.notify = True
        fw.bypass = 2
        mock_guild_svc._guild.filter_words.append(fw)

        interaction = _make_interaction(mod_member, guild, bot)
        await filter_cog.remove.callback(filter_cog, interaction, "badword")

        interaction.response.send_message.assert_called_once()

    @pytest.mark.asyncio
    async def test_remove_nonexistent_word(self, filter_cog, bot, guild, mod_member, mock_guild_svc):
        """Removing a word that doesn't exist sends a warning."""
        interaction = _make_interaction(mod_member, guild, bot)
        await filter_cog.remove.callback(filter_cog, interaction, "nonexistent")

        interaction.response.send_message.assert_called_once()


# =========================================================================
# filter list
# =========================================================================

class TestFilterList:
    """Tests for /filter list."""

    @pytest.mark.asyncio
    async def test_list_empty(self, filter_cog, bot, guild, mod_member, mock_guild_svc):
        """Listing with no configured words raises BadArgument."""
        interaction = _make_interaction(mod_member, guild, bot)
        with pytest.raises(commands.BadArgument, match="empty"):
            await filter_cog._list.callback(filter_cog, interaction)

    @pytest.mark.asyncio
    async def test_list_with_words(self, filter_cog, bot, guild, mod_member, mock_guild_svc):
        """Listing with words opens a paginated Menu."""
        fw = FilterWord()
        fw.word = "test"
        fw.notify = True
        fw.bypass = 0
        fw.silent_filter = False
        mock_guild_svc._guild.filter_words.append(fw)

        interaction = _make_interaction(mod_member, guild, bot)
        with patch("cogs.commands.mod.filter.Menu") as mock_menu:
            mock_menu_inst = AsyncMock()
            mock_menu.return_value = mock_menu_inst

            await filter_cog._list.callback(filter_cog, interaction)
            mock_menu.assert_called_once()
            mock_menu_inst.start.assert_called_once()


# =========================================================================
# silent_filter
# =========================================================================

class TestSilentFilter:
    """Tests for /silent_filter toggle."""

    @pytest.mark.asyncio
    async def test_toggle_silent_filter_on(self, filter_cog, bot, guild, mod_member, mock_guild_svc):
        """Toggling silent_filter on an existing word flips the flag."""
        fw = FilterWord()
        fw.word = "badword"
        fw.notify = True
        fw.bypass = 2
        fw.silent_filter = False
        fw.false_positive = False
        mock_guild_svc._guild.filter_words.append(fw)

        # Mock update_filtered_word to return truthy
        mock_guild_svc.update_filtered_word = MagicMock(return_value=True)

        interaction = _make_interaction(mod_member, guild, bot)
        await filter_cog.silent_filter.callback(filter_cog, interaction, "badword")

        assert fw.silent_filter is True
        interaction.response.send_message.assert_called_once()

    @pytest.mark.asyncio
    async def test_silent_filter_nonexistent_word(self, filter_cog, bot, guild, mod_member, mock_guild_svc):
        """Toggling silent_filter on a word not in the list sends a warning."""
        interaction = _make_interaction(mod_member, guild, bot)
        await filter_cog.silent_filter.callback(filter_cog, interaction, "missing")

        interaction.response.send_message.assert_called_once()


# =========================================================================
# falsepositive
# =========================================================================

class TestFalsePositive:
    """Tests for /falsepositive toggle."""

    @pytest.mark.asyncio
    async def test_toggle_false_positive(self, filter_cog, bot, guild, mod_member, mock_guild_svc):
        """Toggling false_positive flips the flag on the word."""
        fw = FilterWord()
        fw.word = "edgecase"
        fw.notify = True
        fw.bypass = 0
        fw.false_positive = False
        fw.silent_filter = False
        mock_guild_svc._guild.filter_words.append(fw)

        mock_guild_svc.update_filtered_word = MagicMock(return_value=True)

        interaction = _make_interaction(mod_member, guild, bot)
        await filter_cog.falsepositive.callback(filter_cog, interaction, "edgecase")

        assert fw.false_positive is True
        interaction.response.send_message.assert_called_once()

    @pytest.mark.asyncio
    async def test_false_positive_nonexistent(self, filter_cog, bot, guild, mod_member, mock_guild_svc):
        """Toggling false_positive on a missing word sends a warning."""
        interaction = _make_interaction(mod_member, guild, bot)
        await filter_cog.falsepositive.callback(filter_cog, interaction, "nope")

        interaction.response.send_message.assert_called_once()


# =========================================================================
# whitelist
# =========================================================================

class TestWhitelist:
    """Tests for /whitelist (add guild to invite whitelist)."""

    @pytest.mark.asyncio
    async def test_whitelist_new_guild(self, filter_cog, bot, guild, admin_member, mock_guild_svc):
        """Whitelisting a new guild ID succeeds."""
        mock_guild_svc.add_whitelisted_guild = MagicMock(return_value=True)

        interaction = _make_interaction(admin_member, guild, bot)
        await filter_cog.whitelist.callback(filter_cog, interaction, "987654321")

        interaction.response.send_message.assert_called_once()

    @pytest.mark.asyncio
    async def test_whitelist_duplicate(self, filter_cog, bot, guild, admin_member, mock_guild_svc):
        """Whitelisting an already-whitelisted guild sends a warning."""
        mock_guild_svc.add_whitelisted_guild = MagicMock(return_value=False)

        interaction = _make_interaction(admin_member, guild, bot)
        await filter_cog.whitelist.callback(filter_cog, interaction, "987654321")

        interaction.response.send_message.assert_called_once()


# =========================================================================
# blacklist
# =========================================================================

class TestBlacklist:
    """Tests for /blacklist (remove guild from invite whitelist)."""

    @pytest.mark.asyncio
    async def test_blacklist_removes_guild(self, filter_cog, bot, guild, admin_member, mock_guild_svc):
        """Blacklisting a whitelisted guild succeeds."""
        mock_guild_svc.remove_whitelisted_guild = MagicMock(return_value=True)

        interaction = _make_interaction(admin_member, guild, bot)
        await filter_cog.blacklist.callback(filter_cog, interaction, "987654321")

        interaction.response.send_message.assert_called_once()


# =========================================================================
# ignorechannel / unignorechannel
# =========================================================================

class TestIgnoreChannel:
    """Tests for /ignorechannel and /unignorechannel."""

    @pytest.mark.asyncio
    async def test_ignorechannel_adds(self, filter_cog, bot, guild, admin_member, mock_guild_svc):
        """Ignoring a channel succeeds when not already ignored."""
        mock_guild_svc.add_ignored_channel = MagicMock(return_value=True)
        channel = make_mock_channel(3001, "spam-channel")

        interaction = _make_interaction(admin_member, guild, bot)
        await filter_cog.ignorechannel.callback(filter_cog, interaction, channel)

        interaction.response.send_message.assert_called_once()

    @pytest.mark.asyncio
    async def test_ignorechannel_already_ignored(self, filter_cog, bot, guild, admin_member, mock_guild_svc):
        """Ignoring an already-ignored channel sends a warning."""
        mock_guild_svc.add_ignored_channel = MagicMock(return_value=False)
        channel = make_mock_channel(3001, "spam-channel")

        interaction = _make_interaction(admin_member, guild, bot)
        await filter_cog.ignorechannel.callback(filter_cog, interaction, channel)

        interaction.response.send_message.assert_called_once()

    @pytest.mark.asyncio
    async def test_unignorechannel_removes(self, filter_cog, bot, guild, admin_member, mock_guild_svc):
        """Unignoring a channel that was ignored succeeds."""
        mock_guild_svc.remove_ignored_channel = MagicMock(return_value=True)
        channel = make_mock_channel(3001, "spam-channel")

        interaction = _make_interaction(admin_member, guild, bot)
        await filter_cog.unignorechannel.callback(filter_cog, interaction, channel)

        interaction.response.send_message.assert_called_once()

    @pytest.mark.asyncio
    async def test_unignorechannel_not_ignored(self, filter_cog, bot, guild, admin_member, mock_guild_svc):
        """Unignoring a channel that was not ignored sends a warning."""
        mock_guild_svc.remove_ignored_channel = MagicMock(return_value=False)
        channel = make_mock_channel(3001, "spam-channel")

        interaction = _make_interaction(admin_member, guild, bot)
        await filter_cog.unignorechannel.callback(filter_cog, interaction, channel)

        interaction.response.send_message.assert_called_once()


# =========================================================================
# offlineping
# =========================================================================

class TestOfflinePing:
    """Tests for /offlineping toggle."""

    @pytest.mark.asyncio
    async def test_offlineping_toggles_on(self, filter_cog, bot, guild, mod_member, mock_user_svc):
        """Toggling offline ping on when currently off sets it to True."""
        user = mock_user_svc.get_user(mod_member.id)
        user.offline_report_ping = False

        interaction = _make_interaction(mod_member, guild, bot)
        await filter_cog.offlineping.callback(filter_cog, interaction)

        assert user.offline_report_ping is True
        interaction.response.send_message.assert_called_once()

    @pytest.mark.asyncio
    async def test_offlineping_toggles_off(self, filter_cog, bot, guild, mod_member, mock_user_svc):
        """Toggling offline ping off when currently on sets it to False."""
        user = mock_user_svc.get_user(mod_member.id)
        user.offline_report_ping = True

        interaction = _make_interaction(mod_member, guild, bot)
        await filter_cog.offlineping.callback(filter_cog, interaction)

        assert user.offline_report_ping is False
        interaction.response.send_message.assert_called_once()

    @pytest.mark.asyncio
    async def test_offlineping_explicit_value(self, filter_cog, bot, guild, mod_member, mock_user_svc):
        """Passing an explicit should_ping value overrides the toggle."""
        user = mock_user_svc.get_user(mod_member.id)
        user.offline_report_ping = False

        interaction = _make_interaction(mod_member, guild, bot)
        await filter_cog.offlineping.callback(filter_cog, interaction, True)

        assert user.offline_report_ping is True
