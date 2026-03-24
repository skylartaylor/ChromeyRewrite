"""Tests for ChromeyContext behavior.

Verifies that respond_or_edit dispatches correctly depending on interaction
response state, and that send_success / send_warning / send_error produce
the expected embeds and colors.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

import discord

from tests.mocks.discord_mocks import (
    make_mock_bot, make_mock_guild, make_mock_member,
    make_mock_channel, make_mock_interaction,
)
from utils.context import ChromeyContext


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_ctx(*, response_done=False, bot=None):
    """Build a ChromeyContext wrapping a mock interaction."""
    guild = make_mock_guild()
    user = make_mock_member(id=100, name="TestUser")
    channel = make_mock_channel(2001, "general")
    bot = bot or make_mock_bot()
    interaction = make_mock_interaction(user, guild, channel, bot=bot)
    interaction.response.is_done = MagicMock(return_value=response_done)
    ctx = ChromeyContext(interaction)
    return ctx


# ---------------------------------------------------------------------------
# respond_or_edit dispatch
# ---------------------------------------------------------------------------

class TestRespondOrEdit:

    @pytest.mark.asyncio
    async def test_uses_send_message_when_response_not_done(self):
        ctx = _make_ctx(response_done=False)
        await ctx.respond_or_edit("hello")
        ctx.interaction.response.send_message.assert_called_once()

    @pytest.mark.asyncio
    async def test_uses_edit_original_response_when_response_done(self):
        ctx = _make_ctx(response_done=True)
        await ctx.respond_or_edit("hello")
        ctx.interaction.edit_original_response.assert_called_once()

    @pytest.mark.asyncio
    async def test_uses_followup_send_when_followup_true_and_done(self):
        ctx = _make_ctx(response_done=True)
        await ctx.respond_or_edit("hello", followup=True)
        ctx.interaction.followup.send.assert_called_once()
        ctx.interaction.edit_original_response.assert_not_called()


# ---------------------------------------------------------------------------
# send_success / send_warning / send_error
# ---------------------------------------------------------------------------

class TestEmbedHelpers:

    @pytest.mark.asyncio
    async def test_send_success_uses_dark_green(self):
        ctx = _make_ctx(response_done=False)
        await ctx.send_success("It worked!")
        call_kwargs = ctx.interaction.response.send_message.call_args.kwargs
        embed = call_kwargs["embed"]
        assert embed.color == discord.Color.dark_green()

    @pytest.mark.asyncio
    async def test_send_warning_uses_orange(self):
        ctx = _make_ctx(response_done=False)
        await ctx.send_warning("Watch out!")
        call_kwargs = ctx.interaction.response.send_message.call_args.kwargs
        embed = call_kwargs["embed"]
        assert embed.color == discord.Color.orange()

    @pytest.mark.asyncio
    async def test_send_error_uses_red_and_footer(self):
        ctx = _make_ctx(response_done=False)
        await ctx.send_error("Something broke")
        call_kwargs = ctx.interaction.response.send_message.call_args.kwargs
        embed = call_kwargs["embed"]
        assert embed.color == discord.Color.red()
        assert "bot maintainer" in embed.footer.text.lower()

    @pytest.mark.asyncio
    async def test_whisper_makes_response_ephemeral(self):
        ctx = _make_ctx(response_done=False)
        ctx.whisper = True
        await ctx.send_success("secret")
        call_kwargs = ctx.interaction.response.send_message.call_args.kwargs
        assert call_kwargs.get("ephemeral") is True


# ---------------------------------------------------------------------------
# Property delegation
# ---------------------------------------------------------------------------

class TestPropertyDelegation:

    def test_guild_delegates_to_interaction(self):
        ctx = _make_ctx()
        assert ctx.guild is ctx.interaction.guild

    def test_channel_delegates_to_interaction(self):
        ctx = _make_ctx()
        assert ctx.channel is ctx.interaction.channel

    def test_author_delegates_to_interaction_user(self):
        ctx = _make_ctx()
        assert ctx.author is ctx.interaction.user

    def test_bot_delegates_to_interaction_client(self):
        ctx = _make_ctx()
        assert ctx.bot is ctx.interaction.client
