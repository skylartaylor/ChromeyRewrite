"""Tests for the karma command group (cogs/commands/misc/karma.py).

Covers: give, take, get, karmaset, leaderboard, history, modhistory.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

import discord
from discord.ext import commands

from tests.mocks.discord_mocks import (
    make_mock_bot, make_mock_guild, make_mock_member,
    make_mock_channel, make_mock_interaction,
)
from tests.mocks.db_mocks import MockUserService


def _make_interaction(author, guild, bot, channel=None):
    """Build a mock interaction suitable for transform_context decorator."""
    if channel is None:
        channel = guild.get_channel(2001)
        if channel is None:
            channel = make_mock_channel(2001, "offtopic")
    interaction = make_mock_interaction(author, guild, channel, bot=bot)
    return interaction


@pytest.fixture
def mock_user_svc():
    return MockUserService()


@pytest.fixture
def karma_cog(bot, mock_user_svc):
    """Import and instantiate the Karma cog with patched services."""
    with patch("cogs.commands.misc.karma.cfg") as mock_cfg, \
         patch("cogs.commands.misc.karma.user_service", mock_user_svc):
        mock_cfg.guild_id = 123456789
        mock_cfg.guild_owner_id = 500
        mock_cfg.roles = MagicMock()
        mock_cfg.channels = MagicMock()

        from cogs.commands.misc.karma import Karma
        cog = Karma(bot)
        yield cog


# =========================================================================
# karma give
# =========================================================================

class TestKarmaGive:
    """Tests for /karma give."""

    @pytest.mark.asyncio
    async def test_give_adds_karma(self, karma_cog, bot, guild, nerd_member, target_member, mock_user_svc):
        """Successfully giving karma increments receiver's karma and records history."""
        interaction = _make_interaction(nerd_member, guild, bot)
        await karma_cog.give.callback(karma_cog, interaction, target_member, 2, "good job")

        receiver = mock_user_svc.get_user(target_member.id)
        assert receiver.karma == 2
        assert len(receiver.karma_received_history) == 1
        assert receiver.karma_received_history[0]["amount"] == 2
        assert receiver.karma_received_history[0]["reason"] == "good job"

    @pytest.mark.asyncio
    async def test_give_records_giver_history(self, karma_cog, bot, guild, nerd_member, target_member, mock_user_svc):
        """Giving karma also records the action in the giver's given history."""
        interaction = _make_interaction(nerd_member, guild, bot)
        await karma_cog.give.callback(karma_cog, interaction, target_member, 1, "thanks")

        giver = mock_user_svc.get_user(nerd_member.id)
        assert len(giver.karma_given_history) == 1
        assert giver.karma_given_history[0]["to"] == target_member.id
        assert giver.karma_given_history[0]["amount"] == 1

    @pytest.mark.asyncio
    async def test_give_rejects_self(self, karma_cog, bot, guild, nerd_member):
        """Giving karma to yourself raises BadArgument (unless guild owner)."""
        interaction = _make_interaction(nerd_member, guild, bot)
        with pytest.raises(commands.BadArgument, match="yourself"):
            await karma_cog.give.callback(karma_cog, interaction, nerd_member, 1, "me")

    @pytest.mark.asyncio
    async def test_give_allows_guild_owner(self, karma_cog, bot, guild, regular_member, mock_user_svc):
        """Guild owner (id=500) CAN give karma to themselves."""
        # regular_member has id=500 which matches cfg.guild_owner_id
        interaction = _make_interaction(regular_member, guild, bot)
        await karma_cog.give.callback(karma_cog, interaction, regular_member, 1, "owner perks")

        receiver = mock_user_svc.get_user(regular_member.id)
        assert receiver.karma == 1

    @pytest.mark.asyncio
    async def test_give_rejects_bot_target(self, karma_cog, bot, guild, nerd_member):
        """Cannot give karma to a bot."""
        bot_member = make_mock_member(id=999, name="SomeBot", is_bot=True)
        interaction = _make_interaction(nerd_member, guild, bot)
        with pytest.raises(commands.BadArgument, match="bot"):
            await karma_cog.give.callback(karma_cog, interaction, bot_member, 1, "nope")

    @pytest.mark.asyncio
    async def test_give_rejects_zero(self, karma_cog, bot, guild, nerd_member, target_member):
        """Value of 0 is outside 1-3 range."""
        interaction = _make_interaction(nerd_member, guild, bot)
        with pytest.raises(commands.BadArgument, match="1-3"):
            await karma_cog.give.callback(karma_cog, interaction, target_member, 0, "zero")

    @pytest.mark.asyncio
    async def test_give_rejects_four(self, karma_cog, bot, guild, nerd_member, target_member):
        """Value of 4 is outside 1-3 range."""
        interaction = _make_interaction(nerd_member, guild, bot)
        with pytest.raises(commands.BadArgument, match="1-3"):
            await karma_cog.give.callback(karma_cog, interaction, target_member, 4, "too much")

    @pytest.mark.asyncio
    async def test_give_default_reason(self, karma_cog, bot, guild, nerd_member, target_member, mock_user_svc):
        """Omitting reason defaults to 'No reason.'"""
        interaction = _make_interaction(nerd_member, guild, bot)
        await karma_cog.give.callback(karma_cog, interaction, target_member, 1)

        receiver = mock_user_svc.get_user(target_member.id)
        assert receiver.karma_received_history[0]["reason"] == "No reason."


# =========================================================================
# karma take
# =========================================================================

class TestKarmaTake:
    """Tests for /karma take."""

    @pytest.mark.asyncio
    async def test_take_subtracts_karma(self, karma_cog, bot, guild, nerd_member, target_member, mock_user_svc):
        """Taking karma decrements the receiver's karma (stored as negative)."""
        interaction = _make_interaction(nerd_member, guild, bot)
        await karma_cog.take.callback(karma_cog, interaction, target_member, 2, "bad behavior")

        receiver = mock_user_svc.get_user(target_member.id)
        assert receiver.karma == -2
        assert receiver.karma_received_history[0]["amount"] == -2

    @pytest.mark.asyncio
    async def test_take_records_giver_history(self, karma_cog, bot, guild, nerd_member, target_member, mock_user_svc):
        """Taking karma records negative amount in giver's history."""
        interaction = _make_interaction(nerd_member, guild, bot)
        await karma_cog.take.callback(karma_cog, interaction, target_member, 3, "spam")

        giver = mock_user_svc.get_user(nerd_member.id)
        assert giver.karma_given_history[0]["amount"] == -3

    @pytest.mark.asyncio
    async def test_take_rejects_self(self, karma_cog, bot, guild, nerd_member):
        """Cannot take karma from yourself."""
        interaction = _make_interaction(nerd_member, guild, bot)
        with pytest.raises(commands.BadArgument, match="yourself"):
            await karma_cog.take.callback(karma_cog, interaction, nerd_member, 1, "no")

    @pytest.mark.asyncio
    async def test_take_rejects_bot(self, karma_cog, bot, guild, nerd_member):
        """Cannot take karma from a bot."""
        bot_member = make_mock_member(id=999, name="SomeBot", is_bot=True)
        interaction = _make_interaction(nerd_member, guild, bot)
        with pytest.raises(commands.BadArgument, match="bot"):
            await karma_cog.take.callback(karma_cog, interaction, bot_member, 1, "nope")

    @pytest.mark.asyncio
    async def test_take_rejects_out_of_range(self, karma_cog, bot, guild, nerd_member, target_member):
        """Value outside 1-3 is rejected."""
        interaction = _make_interaction(nerd_member, guild, bot)
        with pytest.raises(commands.BadArgument, match="1-3"):
            await karma_cog.take.callback(karma_cog, interaction, target_member, 5, "too much")


# =========================================================================
# karma get
# =========================================================================

class TestKarmaGet:
    """Tests for /karma get."""

    @pytest.mark.asyncio
    async def test_get_returns_embed(self, karma_cog, bot, guild, nerd_member, target_member):
        """Get command responds with an embed containing karma info."""
        interaction = _make_interaction(nerd_member, guild, bot)
        await karma_cog.get.callback(karma_cog, interaction, target_member)

        interaction.response.send_message.assert_called_once()
        call_kwargs = interaction.response.send_message.call_args.kwargs
        embed = call_kwargs["embed"]
        assert "Karma" in embed.title or "karma" in embed.title.lower()


# =========================================================================
# karmaset
# =========================================================================

class TestKarmaSet:
    """Tests for /karmaset (mod_and_up)."""

    @pytest.mark.asyncio
    async def test_karmaset_sets_value(self, karma_cog, bot, guild, mod_member, target_member, mock_user_svc):
        """Karmaset directly sets a user's karma value."""
        interaction = _make_interaction(mod_member, guild, bot)
        await karma_cog.karmaset.callback(karma_cog, interaction, target_member, 42)

        user = mock_user_svc.get_user(target_member.id)
        assert user.karma == 42

    @pytest.mark.asyncio
    async def test_karmaset_responds_with_embed(self, karma_cog, bot, guild, mod_member, target_member):
        """Karmaset responds with an embed showing new value."""
        interaction = _make_interaction(mod_member, guild, bot)
        await karma_cog.karmaset.callback(karma_cog, interaction, target_member, 10)

        interaction.response.send_message.assert_called_once()


# =========================================================================
# leaderboard
# =========================================================================

class TestLeaderboard:
    """Tests for /leaderboard."""

    @pytest.mark.asyncio
    async def test_leaderboard_no_data(self, karma_cog, bot, guild, nerd_member):
        """Leaderboard with no data raises BadArgument."""
        interaction = _make_interaction(nerd_member, guild, bot)
        with patch("cogs.commands.misc.karma.user_service") as mock_us:
            mock_us.leaderboard.return_value = []
            with pytest.raises(commands.BadArgument, match="No history"):
                await karma_cog.leaderboard.callback(karma_cog, interaction)

    @pytest.mark.asyncio
    async def test_leaderboard_with_data(self, karma_cog, bot, guild, nerd_member, target_member):
        """Leaderboard with data creates a Menu."""
        mock_lb_user = MagicMock()
        mock_lb_user._id = target_member.id
        mock_lb_user.karma = 10

        interaction = _make_interaction(nerd_member, guild, bot)
        with patch("cogs.commands.misc.karma.user_service") as mock_us, \
             patch("cogs.commands.misc.karma.Menu") as mock_menu:
            mock_us.leaderboard.return_value = [mock_lb_user]
            mock_menu_inst = AsyncMock()
            mock_menu.return_value = mock_menu_inst

            await karma_cog.leaderboard.callback(karma_cog, interaction)
            mock_menu.assert_called_once()
            mock_menu_inst.start.assert_called_once()


# =========================================================================
# karma history
# =========================================================================

class TestKarmaHistory:
    """Tests for /karma history."""

    @pytest.mark.asyncio
    async def test_history_no_data(self, karma_cog, bot, guild, nerd_member, target_member, mock_user_svc):
        """History with empty list raises BadArgument."""
        interaction = _make_interaction(nerd_member, guild, bot)
        with pytest.raises(commands.BadArgument, match="no history"):
            await karma_cog.history.callback(karma_cog, interaction, target_member)

    @pytest.mark.asyncio
    async def test_history_with_data(self, karma_cog, bot, guild, nerd_member, target_member, mock_user_svc):
        """History with data opens a paginated Menu."""
        import datetime
        user = mock_user_svc.get_user(target_member.id)
        user.karma_received_history.append({
            "amount": 2, "from": nerd_member.id,
            "date": datetime.datetime.now(), "reason": "helpful"
        })

        interaction = _make_interaction(nerd_member, guild, bot)
        with patch("cogs.commands.misc.karma.Menu") as mock_menu:
            mock_menu_inst = AsyncMock()
            mock_menu.return_value = mock_menu_inst

            await karma_cog.history.callback(karma_cog, interaction, target_member)
            mock_menu.assert_called_once()
            mock_menu_inst.start.assert_called_once()


# =========================================================================
# karma modhistory
# =========================================================================

class TestKarmaModHistory:
    """Tests for /karma modhistory."""

    @pytest.mark.asyncio
    async def test_modhistory_no_data(self, karma_cog, bot, guild, nerd_member, mod_member, mock_user_svc):
        """Modhistory with empty given list raises BadArgument."""
        interaction = _make_interaction(nerd_member, guild, bot)
        with pytest.raises(commands.BadArgument, match="no history"):
            await karma_cog.modhistory.callback(karma_cog, interaction, mod_member)

    @pytest.mark.asyncio
    async def test_modhistory_with_data(self, karma_cog, bot, guild, nerd_member, mod_member, mock_user_svc):
        """Modhistory with data opens a paginated Menu."""
        import datetime
        user = mock_user_svc.get_user(mod_member.id)
        user.karma_given_history.append({
            "amount": 1, "to": 600,
            "date": datetime.datetime.now(), "reason": "test"
        })

        interaction = _make_interaction(nerd_member, guild, bot)
        with patch("cogs.commands.misc.karma.Menu") as mock_menu:
            mock_menu_inst = AsyncMock()
            mock_menu.return_value = mock_menu_inst

            await karma_cog.modhistory.callback(karma_cog, interaction, mod_member)
            mock_menu.assert_called_once()
            mock_menu_inst.start.assert_called_once()
