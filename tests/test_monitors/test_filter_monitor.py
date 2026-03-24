"""Tests for the Filter monitor cog (cogs/monitors/mod/filter.py).

Verifies message filtering, permission bypasses, silent filters,
nickname filtering, message-edit re-filtering, and excluded channels.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timezone

import discord
from discord.ext import commands

from tests.mocks.discord_mocks import (
    make_mock_bot, make_mock_guild, make_mock_member,
    make_mock_channel, make_mock_message,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_filter_word(word, notify=False, silent=False):
    """Build a lightweight object mimicking FilterWord."""
    fw = MagicMock()
    fw.word = word
    fw.notify = notify
    fw.silent_filter = silent
    fw.bypass = 0
    fw.false_positive = False
    return fw


def _make_db_guild(*, excluded_channels=None, channel_private=2003):
    db_guild = MagicMock()
    db_guild.filter_excluded_channels = excluded_channels or []
    db_guild.filter_excluded_guilds = [253908290105376768]
    db_guild.channel_private = channel_private
    return db_guild


# ---------------------------------------------------------------------------
# Fixture: instantiate Filter cog with all external deps patched
# ---------------------------------------------------------------------------

@pytest.fixture
def filter_cog(bot, guild):
    with patch("cogs.monitors.mod.filter.cfg") as mock_cfg, \
         patch("cogs.monitors.mod.filter.guild_service") as mock_gs, \
         patch("cogs.monitors.mod.filter.gatekeeper") as mock_gk, \
         patch("cogs.monitors.mod.filter.find_triggered_filters", new_callable=AsyncMock) as mock_ftf, \
         patch("cogs.monitors.mod.filter.has_only_silent_filtered_words") as mock_silent, \
         patch("cogs.monitors.mod.filter.report", new_callable=AsyncMock) as mock_report:

        mock_cfg.guild_id = guild.id

        db_guild = _make_db_guild()
        mock_gs.get_guild.return_value = db_guild

        # Default: gatekeeper says no permissions
        mock_gk.has.return_value = False

        # Default: no filter triggers
        mock_ftf.return_value = []
        mock_silent.return_value = False

        from cogs.monitors.mod.filter import Filter
        cog = Filter(bot)

        # Expose mocks on the cog so tests can configure them
        cog._mock_cfg = mock_cfg
        cog._mock_gs = mock_gs
        cog._mock_gk = mock_gk
        cog._mock_ftf = mock_ftf
        cog._mock_silent = mock_silent
        cog._mock_report = mock_report
        cog._db_guild = db_guild

        yield cog


def _msg(guild, author, content="hello", channel=None):
    """Shorthand to build a mock message in the correct guild."""
    channel = channel or make_mock_channel(2006, "general")
    msg = make_mock_message(author, content=content, channel=channel, guild=guild)
    msg.created_at = datetime.now(timezone.utc)
    return msg


# ---------------------------------------------------------------------------
# Tests: basic word filter
# ---------------------------------------------------------------------------

class TestWordFilter:

    @pytest.mark.asyncio
    async def test_filtered_word_deletes_message(self, filter_cog, guild, regular_member):
        fw = _make_filter_word("badword", notify=False)
        filter_cog._mock_ftf.return_value = [fw]

        msg = _msg(guild, regular_member, content="this has badword")
        await filter_cog.on_message(msg)
        msg.delete.assert_called_once()

    @pytest.mark.asyncio
    async def test_filtered_word_with_notify_calls_report(self, filter_cog, guild, regular_member):
        fw = _make_filter_word("slur", notify=True)
        filter_cog._mock_ftf.return_value = [fw]

        msg = _msg(guild, regular_member, content="a slur here")
        await filter_cog.on_message(msg)
        filter_cog._mock_report.assert_called_once()
        msg.delete.assert_called_once()

    @pytest.mark.asyncio
    async def test_no_filtered_word_does_not_delete(self, filter_cog, guild, regular_member):
        filter_cog._mock_ftf.return_value = []

        msg = _msg(guild, regular_member, content="perfectly fine message")
        await filter_cog.on_message(msg)
        msg.delete.assert_not_called()


# ---------------------------------------------------------------------------
# Tests: permission bypasses
# ---------------------------------------------------------------------------

class TestPermissionBypasses:

    @pytest.mark.asyncio
    async def test_admin_bypasses_filter(self, filter_cog, guild, admin_member):
        """Level 3+ (admin) should bypass all filters."""
        fw = _make_filter_word("badword")
        filter_cog._mock_ftf.return_value = [fw]

        # gatekeeper.has(guild, member, 3) -> True for admin
        def gk_has(g, m, level):
            if m is admin_member and level == 3:
                return True
            return False
        filter_cog._mock_gk.has.side_effect = gk_has

        msg = _msg(guild, admin_member, content="badword")
        await filter_cog.on_message(msg)
        msg.delete.assert_not_called()

    @pytest.mark.asyncio
    async def test_mod_skips_invite_filter_but_not_word_filter(self, filter_cog, guild, mod_member):
        """Level 2 (mod) bypasses invite filter but NOT word filter."""
        fw = _make_filter_word("badword")
        filter_cog._mock_ftf.return_value = [fw]

        # gatekeeper: level 3 -> False, level 2 -> True
        def gk_has(g, m, level):
            if m is mod_member and level == 2:
                return True
            return False
        filter_cog._mock_gk.has.side_effect = gk_has

        msg = _msg(guild, mod_member, content="badword")
        await filter_cog.on_message(msg)
        # Word filter runs before the level-2 check, so message should be deleted
        msg.delete.assert_called_once()


# ---------------------------------------------------------------------------
# Tests: silent filter
# ---------------------------------------------------------------------------

class TestSilentFilter:

    @pytest.mark.asyncio
    async def test_silent_filter_does_not_delete_message(self, filter_cog, guild, regular_member):
        """Silent filtered words are logged but the message is NOT deleted."""
        fw = _make_filter_word("sneaky", silent=True)
        filter_cog._mock_ftf.return_value = [fw]
        filter_cog._mock_silent.return_value = True

        # Provide a log channel for the silent log
        log_channel = make_mock_channel(2003, "private-logs")
        guild.get_channel = MagicMock(return_value=log_channel)

        msg = _msg(guild, regular_member, content="sneaky word")
        await filter_cog.on_message(msg)

        # Message is NOT deleted (silent filter only logs)
        msg.delete.assert_not_called()
        # Report is NOT called for silent filters
        filter_cog._mock_report.assert_not_called()
        # Log channel was used
        log_channel.send.assert_called_once()


# ---------------------------------------------------------------------------
# Tests: message edit re-filtering
# ---------------------------------------------------------------------------

class TestMessageEdit:

    @pytest.mark.asyncio
    async def test_edit_with_filtered_word_triggers_filter(self, filter_cog, guild, regular_member):
        fw = _make_filter_word("badword")
        filter_cog._mock_ftf.return_value = [fw]

        msg = _msg(guild, regular_member, content="edited to badword")
        before = _msg(guild, regular_member, content="original text")
        await filter_cog.on_message_edit(before, msg)
        msg.delete.assert_called_once()


# ---------------------------------------------------------------------------
# Tests: nickname filter
# ---------------------------------------------------------------------------

class TestNickFilter:

    @pytest.mark.asyncio
    async def test_nick_with_filtered_word_changes_name(self, filter_cog):
        fw = _make_filter_word("badnick")
        filter_cog._mock_ftf.return_value = [fw]

        member = make_mock_member(id=700, name="BadNickUser")
        member.display_name = "badnick_lover"

        await filter_cog.nick_filter(member)
        member.edit.assert_called_once_with(nick="change name pls")


# ---------------------------------------------------------------------------
# Tests: bot messages ignored
# ---------------------------------------------------------------------------

class TestBotBypass:

    @pytest.mark.asyncio
    async def test_bot_message_not_filtered(self, filter_cog, guild):
        bot_author = make_mock_member(id=999, name="SomeBot", is_bot=True)
        msg = _msg(guild, bot_author, content="badword")
        await filter_cog.on_message(msg)
        msg.delete.assert_not_called()


# ---------------------------------------------------------------------------
# Tests: wrong guild ignored
# ---------------------------------------------------------------------------

class TestGuildCheck:

    @pytest.mark.asyncio
    async def test_wrong_guild_not_filtered(self, filter_cog, regular_member):
        other_guild = make_mock_guild(id=99999)
        fw = _make_filter_word("badword")
        filter_cog._mock_ftf.return_value = [fw]

        msg = _msg(other_guild, regular_member, content="badword")
        await filter_cog.on_message(msg)
        msg.delete.assert_not_called()
