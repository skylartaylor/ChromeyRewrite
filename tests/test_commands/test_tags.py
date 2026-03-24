"""Tests for the Tags command cog (cogs/commands/info/tags.py).

Verifies /tag display, /taglist pagination, /search matching, and /tags add
prompt behavior.
"""

import inspect

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

import discord
from discord.ext import commands

from utils.context import ChromeyContext
from tests.mocks.discord_mocks import (
    make_mock_bot, make_mock_guild, make_mock_member,
    make_mock_channel, make_mock_interaction,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_mock_tag(name, content="tag content", args=False, use_count=0):
    """Build a lightweight object mimicking a Tag document."""
    tag = MagicMock()
    tag._id = 1234
    tag.name = name
    tag.content = content
    tag.args = args
    tag.use_count = use_count
    tag.added_by_tag = "Tester#0001"
    tag.added_by_id = 100
    tag.added_date = MagicMock()
    # image.read() returns None by default (no image)
    tag.image = MagicMock()
    tag.image.read.return_value = None
    tag.image.content_type = None
    return tag


def _make_interaction(author, guild, bot, channel=None):
    if channel is None:
        channel = make_mock_channel(2001, "general")
    interaction = make_mock_interaction(author, guild, channel, bot=bot)
    return interaction


def _make_ctx(author, guild, bot, channel=None):
    """Build a ChromeyContext wrapping a mock interaction, for calling unwrapped callbacks."""
    interaction = _make_interaction(author, guild, bot, channel)
    ctx = ChromeyContext(interaction)
    return ctx


# ---------------------------------------------------------------------------
# Fixture: instantiate Tags cog with deps patched
# ---------------------------------------------------------------------------

@pytest.fixture
def tags_cog(bot, guild):
    with patch("cogs.commands.info.tags.cfg") as mock_cfg, \
         patch("cogs.commands.info.tags.guild_service") as mock_gs:

        mock_cfg.guild_id = guild.id

        mock_gs.get_tag_by_name.return_value = None
        mock_gs.get_guild.return_value = MagicMock(tags=[])

        from cogs.commands.info.tags import Tags
        cog = Tags(bot)

        cog._mock_cfg = mock_cfg
        cog._mock_gs = mock_gs

        yield cog


# ---------------------------------------------------------------------------
# Tests: /tag command
# ---------------------------------------------------------------------------

class TestTagDisplay:

    @pytest.mark.asyncio
    async def test_valid_tag_displays_content(self, tags_cog, bot, guild, regular_member):
        tag = _make_mock_tag("hello", content="Hello World!")
        tags_cog._mock_gs.get_tag_by_name.return_value = tag

        interaction = _make_interaction(regular_member, guild, bot)
        await tags_cog.tag.callback(tags_cog, interaction, name="hello")

        interaction.response.send_message.assert_called_once()
        call_args = interaction.response.send_message.call_args
        assert "Hello World!" in str(call_args)

    @pytest.mark.asyncio
    async def test_nonexistent_tag_raises_error(self, tags_cog, bot, guild, regular_member):
        tags_cog._mock_gs.get_tag_by_name.return_value = None

        interaction = _make_interaction(regular_member, guild, bot)
        with pytest.raises(commands.BadArgument, match="does not exist"):
            await tags_cog.tag.callback(tags_cog, interaction, name="nope")

    @pytest.mark.asyncio
    async def test_tag_with_user_mention(self, tags_cog, bot, guild, regular_member, target_member):
        tag = _make_mock_tag("info", content="Check this out")
        tags_cog._mock_gs.get_tag_by_name.return_value = tag

        interaction = _make_interaction(regular_member, guild, bot)
        await tags_cog.tag.callback(
            tags_cog, interaction, name="info", user_to_mention=target_member
        )

        call_args = interaction.response.send_message.call_args
        response_text = str(call_args)
        assert target_member.mention in response_text


# ---------------------------------------------------------------------------
# Tests: /taglist command
# ---------------------------------------------------------------------------

class TestTagList:

    @pytest.mark.asyncio
    async def test_taglist_with_tags_shows_menu(self, tags_cog, bot, guild, regular_member):
        tags = [_make_mock_tag("alpha"), _make_mock_tag("beta")]
        tags_cog._mock_gs.get_guild.return_value = MagicMock(tags=tags)

        ctx = _make_ctx(regular_member, guild, bot)
        unwrapped = inspect.unwrap(tags_cog.taglist.callback)
        with patch("cogs.commands.info.tags.Menu") as MockMenu:
            mock_menu_instance = MagicMock()
            mock_menu_instance.start = AsyncMock()
            MockMenu.return_value = mock_menu_instance

            await unwrapped(tags_cog, ctx)
            MockMenu.assert_called_once()
            mock_menu_instance.start.assert_called_once()

    @pytest.mark.asyncio
    async def test_taglist_with_no_tags_raises_error(self, tags_cog, bot, guild, regular_member):
        tags_cog._mock_gs.get_guild.return_value = MagicMock(tags=[])

        ctx = _make_ctx(regular_member, guild, bot)
        unwrapped = inspect.unwrap(tags_cog.taglist.callback)
        with pytest.raises(commands.BadArgument, match="no tags"):
            await unwrapped(tags_cog, ctx)


# ---------------------------------------------------------------------------
# Tests: /search command
# ---------------------------------------------------------------------------

class TestSearch:

    @pytest.mark.asyncio
    async def test_search_with_match_shows_results(self, tags_cog, bot, guild, regular_member):
        tags = [_make_mock_tag("camera-fix"), _make_mock_tag("wifi-fix")]
        tags_cog._mock_gs.get_guild.return_value = MagicMock(tags=tags)

        ctx = _make_ctx(regular_member, guild, bot)
        unwrapped = inspect.unwrap(tags_cog.search.callback)
        with patch("cogs.commands.info.tags.Menu") as MockMenu:
            mock_menu_instance = MagicMock()
            mock_menu_instance.start = AsyncMock()
            MockMenu.return_value = mock_menu_instance

            await unwrapped(tags_cog, ctx, command_name="fix")
            MockMenu.assert_called_once()

    @pytest.mark.asyncio
    async def test_search_with_no_match_raises_error(self, tags_cog, bot, guild, regular_member):
        tags = [_make_mock_tag("camera-fix")]
        tags_cog._mock_gs.get_guild.return_value = MagicMock(tags=tags)

        ctx = _make_ctx(regular_member, guild, bot)
        unwrapped = inspect.unwrap(tags_cog.search.callback)
        with pytest.raises(commands.BadArgument, match="No commands found"):
            await unwrapped(tags_cog, ctx, command_name="zzz")


# ---------------------------------------------------------------------------
# Tests: /tags add command
# ---------------------------------------------------------------------------

class TestTagsAdd:

    @pytest.mark.asyncio
    async def test_add_prompts_for_content(self, tags_cog, bot, guild, nerd_member):
        tags_cog._mock_gs.get_tag_by_name.return_value = None

        interaction = _make_interaction(nerd_member, guild, bot)

        with patch.object(tags_cog, "tag", create=True), \
             patch("cogs.commands.info.tags.PromptData") as MockPrompt:

            # Simulate prompt returning None (user cancelled)
            from utils.context import ChromeyContext
            with patch.object(ChromeyContext, "prompt", new_callable=AsyncMock, return_value=None) as mock_prompt, \
                 patch.object(ChromeyContext, "send_warning", new_callable=AsyncMock), \
                 patch.object(ChromeyContext, "defer", new_callable=AsyncMock):

                await tags_cog.add.callback(tags_cog, interaction, name="newtag", args=False)
                mock_prompt.assert_called_once()
