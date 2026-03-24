"""Test nerd commands — especially /timeout baby jail fix.

CRITICAL CONFORMANCE TEST:
Old bot (commit 3f74b60) at nerd.py:142 called ctx.tasks.schedule_untimeout()
which removes the DISCORD API TIMEOUT. But the command adds a ROLE (role_timeout).
The role was never automatically removed — this is the "baby jail" bug.

New bot MUST call ctx.tasks.schedule_untimeout_role() for role-based timeouts.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

import discord
from discord.ext import commands

from tests.mocks.discord_mocks import (
    make_mock_bot, make_mock_guild, make_mock_member,
    make_mock_channel, make_mock_role, make_mock_interaction,
)


def _make_interaction(author, guild, bot, channel=None):
    """Build a mock interaction suitable for transform_context decorator."""
    if channel is None:
        channel = guild.get_channel(2001)  # offtopic
        if channel is None:
            channel = make_mock_channel(2001, "offtopic")
    interaction = make_mock_interaction(author, guild, channel, bot=bot)
    # transform_context wraps callback and calls ChromeyContext(interaction),
    # so we pass the interaction directly as the second arg after self.
    return interaction


@pytest.fixture
def nerd_cog(bot):
    """Import and instantiate the Nerd cog with patches for cfg and guild_service."""
    with patch("cogs.commands.misc.nerd.cfg") as mock_cfg, \
         patch("cogs.commands.misc.nerd.guild_service"):
        mock_cfg.guild_id = 123456789
        mock_cfg.roles = MagicMock()
        mock_cfg.roles.timeout = 1004
        mock_cfg.roles.rules = 1005
        mock_cfg.channels = MagicMock()
        mock_cfg.channels.offtopic = 2001

        from cogs.commands.misc.nerd import Nerd
        cog = Nerd(bot)
        yield cog


class TestTimeoutRoleBased:
    """Tests for /timeout with use_native_timeout=False (role-based)."""

    @pytest.mark.asyncio
    async def test_timeout_adds_timeout_role(self, nerd_cog, bot, guild, nerd_member, target_member):
        """Role-based timeout should call member.add_roles with the timeout role."""
        interaction = _make_interaction(nerd_member, guild, bot)
        await nerd_cog.timeout.callback(nerd_cog, interaction, target_member, False)
        timeout_role = guild.get_role(1004)
        target_member.add_roles.assert_called_once_with(timeout_role)

    @pytest.mark.asyncio
    async def test_timeout_role_calls_schedule_untimeout_role(self, nerd_cog, bot, guild, nerd_member, target_member):
        """CRITICAL: role-based timeout must schedule untimeout_role, NOT untimeout.
        This is the baby jail bug fix — schedule_untimeout only removes the Discord API
        timeout, leaving the role stuck forever."""
        interaction = _make_interaction(nerd_member, guild, bot)
        await nerd_cog.timeout.callback(nerd_cog, interaction, target_member, False)
        bot.tasks.schedule_untimeout_role.assert_called_once()
        bot.tasks.schedule_untimeout.assert_not_called()

    @pytest.mark.asyncio
    async def test_timeout_role_sends_dm(self, nerd_cog, bot, guild, nerd_member, target_member):
        interaction = _make_interaction(nerd_member, guild, bot)
        await nerd_cog.timeout.callback(nerd_cog, interaction, target_member, False)
        target_member.send.assert_called_once()
        embed = target_member.send.call_args.kwargs["embed"]
        assert "timeout" in embed.title.lower()


class TestTimeoutNative:
    """Tests for /timeout with use_native_timeout=True (Discord API timeout)."""

    @pytest.mark.asyncio
    async def test_native_timeout_calls_schedule_untimeout(self, nerd_cog, bot, guild, nerd_member, target_member):
        """Native timeout should schedule the Discord API untimeout."""
        interaction = _make_interaction(nerd_member, guild, bot)
        await nerd_cog.timeout.callback(nerd_cog, interaction, target_member, True)
        bot.tasks.schedule_untimeout.assert_called_once()
        bot.tasks.schedule_untimeout_role.assert_not_called()

    @pytest.mark.asyncio
    async def test_native_timeout_calls_member_edit(self, nerd_cog, bot, guild, nerd_member, target_member):
        """Native timeout should call member.edit(timed_out_until=...)."""
        interaction = _make_interaction(nerd_member, guild, bot)
        await nerd_cog.timeout.callback(nerd_cog, interaction, target_member, True)
        target_member.edit.assert_called_once()
        assert "timed_out_until" in target_member.edit.call_args.kwargs


class TestRulesCommand:
    """Tests for /rules command."""

    @pytest.mark.asyncio
    async def test_rules_adds_rules_role(self, nerd_cog, bot, guild, nerd_member, target_member):
        interaction = _make_interaction(nerd_member, guild, bot)
        await nerd_cog.rules.callback(nerd_cog, interaction, target_member)
        rules_role = guild.get_role(1005)
        target_member.add_roles.assert_called_once_with(rules_role)

    @pytest.mark.asyncio
    async def test_rules_schedules_unrules(self, nerd_cog, bot, guild, nerd_member, target_member):
        interaction = _make_interaction(nerd_member, guild, bot)
        await nerd_cog.rules.callback(nerd_cog, interaction, target_member)
        bot.tasks.schedule_unrules.assert_called_once()


class TestSelfAndBotTargetRejection:
    """Commands must reject self-targeting and bot-targeting."""

    @pytest.mark.asyncio
    async def test_timeout_rejects_self_target(self, nerd_cog, bot, guild, nerd_member):
        interaction = _make_interaction(nerd_member, guild, bot)
        with pytest.raises(commands.BadArgument, match="yourself"):
            await nerd_cog.timeout.callback(nerd_cog, interaction, nerd_member, False)

    @pytest.mark.asyncio
    async def test_timeout_rejects_bot_target(self, nerd_cog, bot, guild, nerd_member):
        bot_member = make_mock_member(id=bot.user.id, name="Bloo", is_bot=True)
        interaction = _make_interaction(nerd_member, guild, bot)
        with pytest.raises(commands.BadArgument, match="me"):
            await nerd_cog.timeout.callback(nerd_cog, interaction, bot_member, False)


class TestPermissionDecorators:
    """Verify the cog uses the correct permission decorators."""

    def test_timeout_requires_nerds_and_up(self, nerd_cog):
        # The timeout command should have app_commands checks registered.
        # nerds_and_up adds an app_commands.check — verify it exists.
        checks = nerd_cog.timeout.checks
        assert len(checks) > 0, "/timeout must have at least one permission check"

    def test_rules_requires_nerds_and_up(self, nerd_cog):
        checks = nerd_cog.rules.checks
        assert len(checks) > 0, "/rules must have at least one permission check"
