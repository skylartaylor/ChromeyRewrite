"""Tests for moderation action commands (cogs/commands/mod/modactions.py).

Verifies that each command handler calls the correct helpers, services, and
Discord API methods with the right arguments.  Helpers like global_modactions.warn
and modactions_helpers.add_kick_case are mocked at the module boundary so we
test the *command layer* in isolation.

Expected behaviours are documented in tests/fixtures/expected_behaviors.py.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch, call
from datetime import datetime, timedelta, timezone

import discord
from discord.ext import commands

from tests.mocks.discord_mocks import (
    make_mock_bot, make_mock_guild, make_mock_member,
    make_mock_channel, make_mock_role, make_mock_interaction,
)
from tests.mocks.db_mocks import MockGuild


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_interaction(author, guild, bot, channel=None):
    """Build a mock interaction suitable for the transform_context decorator."""
    if channel is None:
        channel = guild.get_channel(2001)
        if channel is None:
            channel = make_mock_channel(2001, "offtopic")
    interaction = make_mock_interaction(author, guild, channel, bot=bot)
    return interaction


def _make_mock_db_guild(case_id=1, channel_modlogs=2002):
    """Return a lightweight mock that behaves like the DB guild document."""
    db_guild = MockGuild()
    db_guild.case_id = case_id
    db_guild.channel_modlogs = channel_modlogs
    return db_guild


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

# Patch targets are the names *as imported inside modactions.py*.
_MOD = "cogs.commands.mod.modactions"

@pytest.fixture
def modactions_cog(bot):
    """Import and instantiate ModActions with cfg and services patched."""
    with patch(f"{_MOD}.cfg") as mock_cfg, \
         patch(f"{_MOD}.guild_service") as mock_gs, \
         patch(f"{_MOD}.user_service") as mock_us, \
         patch(f"{_MOD}.warn") as mock_warn_helper, \
         patch(f"{_MOD}.ban") as _mock_ban_helper, \
         patch(f"{_MOD}.add_kick_case") as mock_add_kick, \
         patch(f"{_MOD}.add_ban_case") as mock_add_ban, \
         patch(f"{_MOD}.notify_user") as mock_notify, \
         patch(f"{_MOD}.submit_mod_log") as mock_submit, \
         patch(f"{_MOD}.prepare_mute_log") as mock_mute_log, \
         patch(f"{_MOD}.prepare_unmute_log") as mock_unmute_log, \
         patch(f"{_MOD}.prepare_unban_log") as mock_unban_log, \
         patch(f"{_MOD}.prepare_liftwarn_log") as mock_liftwarn_log, \
         patch(f"{_MOD}.prepare_editreason_log") as mock_editreason_log, \
         patch(f"{_MOD}.mods_and_above_external_resolver") as mock_ext_resolver, \
         patch(f"{_MOD}.mods_and_above_member_resolver") as mock_mem_resolver, \
         patch(f"{_MOD}.user_resolver") as mock_user_resolver:

        # Config
        mock_cfg.guild_id = 123456789
        mock_cfg.roles = MagicMock()
        mock_cfg.channels = MagicMock()

        # DB guild
        db_guild = _make_mock_db_guild()
        mock_gs.get_guild.return_value = db_guild

        # Default resolver behaviour: return the user argument unchanged.
        mock_ext_resolver.side_effect = lambda _ctx, u: u
        mock_mem_resolver.side_effect = lambda _ctx, u: u
        mock_user_resolver.side_effect = lambda _ctx, u: u

        # Helpers that return embeds
        mock_add_kick.return_value = discord.Embed(title="Kicked")
        mock_add_ban.return_value = discord.Embed(title="Banned")
        mock_mute_log.return_value = MagicMock(spec=discord.Embed)
        mock_unmute_log.return_value = MagicMock(spec=discord.Embed)
        mock_unban_log.return_value = MagicMock(spec=discord.Embed)
        mock_liftwarn_log.return_value = MagicMock(spec=discord.Embed)
        mock_editreason_log.return_value = MagicMock(spec=discord.Embed)

        # Async helpers
        mock_warn_helper.side_effect = AsyncMock()
        mock_notify.return_value = True
        mock_submit.return_value = None

        from cogs.commands.mod.modactions import ModActions
        cog = ModActions(bot)

        # Attach mocks to the cog so tests can inspect them.
        cog._mocks = {
            "cfg": mock_cfg,
            "guild_service": mock_gs,
            "user_service": mock_us,
            "warn_helper": mock_warn_helper,
            "ban_helper": _mock_ban_helper,
            "add_kick_case": mock_add_kick,
            "add_ban_case": mock_add_ban,
            "notify_user": mock_notify,
            "submit_mod_log": mock_submit,
            "prepare_mute_log": mock_mute_log,
            "prepare_unmute_log": mock_unmute_log,
            "prepare_unban_log": mock_unban_log,
            "prepare_liftwarn_log": mock_liftwarn_log,
            "prepare_editreason_log": mock_editreason_log,
            "ext_resolver": mock_ext_resolver,
            "mem_resolver": mock_mem_resolver,
            "user_resolver": mock_user_resolver,
            "db_guild": db_guild,
        }
        yield cog


# ==========================================================================
# /warn
# ==========================================================================

class TestWarnCommand:
    """Tests for the /warn slash command."""

    @pytest.mark.asyncio
    async def test_warn_delegates_to_warn_helper(self, modactions_cog, bot, guild, mod_member, target_member):
        """The warn command should delegate to global_modactions.warn()."""
        interaction = _make_interaction(mod_member, guild, bot)
        await modactions_cog.warn.callback(modactions_cog, interaction, target_member, "spam")

        modactions_cog._mocks["warn_helper"].assert_called_once()
        args = modactions_cog._mocks["warn_helper"].call_args[0]
        # First arg is the ChromeyContext, second is user, third is reason
        assert args[1] is target_member
        assert args[2] == "spam"

    @pytest.mark.asyncio
    async def test_warn_calls_external_resolver(self, modactions_cog, bot, guild, mod_member, target_member):
        """warn uses mods_and_above_external_resolver to validate the target."""
        interaction = _make_interaction(mod_member, guild, bot)
        await modactions_cog.warn.callback(modactions_cog, interaction, target_member, "test")

        modactions_cog._mocks["ext_resolver"].assert_called_once()

    def test_warn_requires_mod_and_up(self, modactions_cog):
        """The /warn command must have at least one permission check (mod_and_up)."""
        checks = modactions_cog.warn.checks
        assert len(checks) > 0, "/warn must have at least one permission check"


# ==========================================================================
# /kick
# ==========================================================================

class TestKickCommand:
    """Tests for the /kick slash command."""

    @pytest.mark.asyncio
    async def test_kick_kicks_member(self, modactions_cog, bot, guild, mod_member, target_member):
        """kick should call member.kick() with the reason."""
        interaction = _make_interaction(mod_member, guild, bot)
        await modactions_cog.kick.callback(modactions_cog, interaction, target_member, "rule violation")

        target_member.kick.assert_called_once()
        assert "rule violation" in target_member.kick.call_args.kwargs["reason"]

    @pytest.mark.asyncio
    async def test_kick_creates_case(self, modactions_cog, bot, guild, mod_member, target_member):
        """kick should call add_kick_case to persist the case."""
        interaction = _make_interaction(mod_member, guild, bot)
        await modactions_cog.kick.callback(modactions_cog, interaction, target_member, "test reason")

        modactions_cog._mocks["add_kick_case"].assert_called_once()

    @pytest.mark.asyncio
    async def test_kick_dms_user_before_kick(self, modactions_cog, bot, guild, mod_member, target_member):
        """kick should DM the user via notify_user BEFORE calling member.kick()."""
        call_order = []

        async def track_notify(*args, **kwargs):
            call_order.append("notify")
            return True

        async def track_kick(*args, **kwargs):
            call_order.append("kick")

        modactions_cog._mocks["notify_user"].side_effect = track_notify
        target_member.kick = AsyncMock(side_effect=track_kick)

        interaction = _make_interaction(mod_member, guild, bot)
        await modactions_cog.kick.callback(modactions_cog, interaction, target_member, "bye")

        assert call_order == ["notify", "kick"]

    @pytest.mark.asyncio
    async def test_kick_submits_mod_log(self, modactions_cog, bot, guild, mod_member, target_member):
        """kick should post to the mod-log channel."""
        interaction = _make_interaction(mod_member, guild, bot)
        await modactions_cog.kick.callback(modactions_cog, interaction, target_member, "reason")

        modactions_cog._mocks["submit_mod_log"].assert_called_once()

    def test_kick_requires_mod_and_up(self, modactions_cog):
        checks = modactions_cog.kick.checks
        assert len(checks) > 0, "/kick must have at least one permission check"


# ==========================================================================
# /mute
# ==========================================================================

class TestMuteCommand:
    """Tests for the /mute slash command."""

    @pytest.mark.asyncio
    async def test_mute_applies_timeout(self, modactions_cog, bot, guild, mod_member, target_member):
        """mute should call member.timeout() with the calculated time."""
        interaction = _make_interaction(mod_member, guild, bot)
        await modactions_cog.mute.callback(modactions_cog, interaction, target_member, "1h", "being noisy")

        target_member.timeout.assert_called_once()

    @pytest.mark.asyncio
    async def test_mute_schedules_untimeout(self, modactions_cog, bot, guild, mod_member, target_member):
        """mute should schedule an untimeout job via ctx.tasks."""
        interaction = _make_interaction(mod_member, guild, bot)
        await modactions_cog.mute.callback(modactions_cog, interaction, target_member, "1h", "test")

        bot.tasks.schedule_untimeout.assert_called_once()
        # First arg should be the member ID
        assert bot.tasks.schedule_untimeout.call_args[0][0] == target_member.id

    @pytest.mark.asyncio
    async def test_mute_increments_caseid_and_adds_case(self, modactions_cog, bot, guild, mod_member, target_member):
        """mute should persist the case via guild_service and user_service."""
        interaction = _make_interaction(mod_member, guild, bot)
        await modactions_cog.mute.callback(modactions_cog, interaction, target_member, "30m", "test")

        modactions_cog._mocks["guild_service"].inc_caseid.assert_called_once()
        modactions_cog._mocks["user_service"].add_case.assert_called_once()
        # First arg to add_case should be the member ID
        assert modactions_cog._mocks["user_service"].add_case.call_args[0][0] == target_member.id

    @pytest.mark.asyncio
    async def test_mute_rejects_duration_over_14_days(self, modactions_cog, bot, guild, mod_member, target_member):
        """Mutes longer than 14 days should raise BadArgument."""
        interaction = _make_interaction(mod_member, guild, bot)
        with pytest.raises(commands.BadArgument, match="14 days"):
            await modactions_cog.mute.callback(modactions_cog, interaction, target_member, "15d", "too long")

    @pytest.mark.asyncio
    async def test_mute_rejects_already_timed_out(self, modactions_cog, bot, guild, mod_member, target_member):
        """If the member is already timed out, mute should raise BadArgument."""
        target_member.is_timed_out.return_value = True
        interaction = _make_interaction(mod_member, guild, bot)
        with pytest.raises(commands.BadArgument, match="already muted"):
            await modactions_cog.mute.callback(modactions_cog, interaction, target_member, "1h", "test")

    @pytest.mark.asyncio
    async def test_mute_rejects_invalid_duration(self, modactions_cog, bot, guild, mod_member, target_member):
        """An unparseable duration should raise BadArgument."""
        interaction = _make_interaction(mod_member, guild, bot)
        with pytest.raises(commands.BadArgument, match="valid duration"):
            await modactions_cog.mute.callback(modactions_cog, interaction, target_member, "notaduration", "test")

    @pytest.mark.asyncio
    async def test_mute_prepares_log_and_responds(self, modactions_cog, bot, guild, mod_member, target_member):
        """mute should call prepare_mute_log and respond with the embed."""
        interaction = _make_interaction(mod_member, guild, bot)
        await modactions_cog.mute.callback(modactions_cog, interaction, target_member, "1h", "test")

        modactions_cog._mocks["prepare_mute_log"].assert_called_once()


# ==========================================================================
# /unmute
# ==========================================================================

class TestUnmuteCommand:
    """Tests for the /unmute slash command."""

    @pytest.mark.asyncio
    async def test_unmute_removes_timeout(self, modactions_cog, bot, guild, mod_member, target_member):
        """unmute should call member.edit(timed_out_until=None)."""
        target_member.is_timed_out.return_value = True
        interaction = _make_interaction(mod_member, guild, bot)
        await modactions_cog.unmute.callback(modactions_cog, interaction, target_member, "served time")

        target_member.edit.assert_called_once_with(timed_out_until=None)

    @pytest.mark.asyncio
    async def test_unmute_cancels_scheduled_job(self, modactions_cog, bot, guild, mod_member, target_member):
        """unmute should cancel the pending untimeout job."""
        target_member.is_timed_out.return_value = True
        interaction = _make_interaction(mod_member, guild, bot)
        await modactions_cog.unmute.callback(modactions_cog, interaction, target_member, "done")

        bot.tasks.cancel_unmute.assert_called_once_with(target_member.id)

    @pytest.mark.asyncio
    async def test_unmute_creates_case(self, modactions_cog, bot, guild, mod_member, target_member):
        """unmute should persist an UNMUTE case."""
        target_member.is_timed_out.return_value = True
        interaction = _make_interaction(mod_member, guild, bot)
        await modactions_cog.unmute.callback(modactions_cog, interaction, target_member, "reason")

        modactions_cog._mocks["guild_service"].inc_caseid.assert_called_once()
        modactions_cog._mocks["user_service"].add_case.assert_called_once()

    @pytest.mark.asyncio
    async def test_unmute_rejects_if_not_timed_out(self, modactions_cog, bot, guild, mod_member, target_member):
        """If member is not timed out, unmute should raise BadArgument."""
        target_member.is_timed_out.return_value = False
        interaction = _make_interaction(mod_member, guild, bot)
        with pytest.raises(commands.BadArgument, match="not muted"):
            await modactions_cog.unmute.callback(modactions_cog, interaction, target_member, "test")

    @pytest.mark.asyncio
    async def test_unmute_tolerates_cancel_failure(self, modactions_cog, bot, guild, mod_member, target_member):
        """If cancel_unmute raises, unmute should swallow the error."""
        target_member.is_timed_out.return_value = True
        bot.tasks.cancel_unmute.side_effect = Exception("no such job")

        interaction = _make_interaction(mod_member, guild, bot)
        # Should not raise
        await modactions_cog.unmute.callback(modactions_cog, interaction, target_member, "ok")

        target_member.edit.assert_called_once()


# ==========================================================================
# /ban
# ==========================================================================

class TestBanCommand:
    """Tests for the /ban slash command."""

    @pytest.mark.asyncio
    async def test_ban_bans_guild_member(self, modactions_cog, bot, guild, mod_member, target_member):
        """ban on a guild Member should call user.ban()."""
        interaction = _make_interaction(mod_member, guild, bot)
        await modactions_cog.ban.callback(modactions_cog, interaction, target_member, "bad behaviour")

        target_member.ban.assert_called_once()

    @pytest.mark.asyncio
    async def test_ban_updates_ban_cache(self, modactions_cog, bot, guild, mod_member, target_member):
        """ban should call bot.ban_cache.ban(user.id)."""
        interaction = _make_interaction(mod_member, guild, bot)
        await modactions_cog.ban.callback(modactions_cog, interaction, target_member, "reason")

        bot.ban_cache.ban.assert_called_once_with(target_member.id)

    @pytest.mark.asyncio
    async def test_ban_creates_case(self, modactions_cog, bot, guild, mod_member, target_member):
        """ban should create a case via add_ban_case."""
        interaction = _make_interaction(mod_member, guild, bot)
        await modactions_cog.ban.callback(modactions_cog, interaction, target_member, "test")

        modactions_cog._mocks["add_ban_case"].assert_called_once()

    @pytest.mark.asyncio
    async def test_ban_rejects_already_banned_external(self, modactions_cog, bot, guild, mod_member):
        """If an external user is already in ban_cache, ban should raise."""
        external_user = MagicMock(spec=discord.User)
        external_user.id = 9999
        external_user.display_avatar = MagicMock()
        external_user.display_avatar.url = "https://example.com/avatar.png"
        modactions_cog._mocks["ext_resolver"].side_effect = lambda _ctx, u: external_user

        bot.ban_cache.is_banned.return_value = True

        interaction = _make_interaction(mod_member, guild, bot)
        with pytest.raises(commands.BadArgument, match="already banned"):
            await modactions_cog.ban.callback(modactions_cog, interaction, external_user, "duplicate")

    @pytest.mark.asyncio
    async def test_ban_dms_guild_member(self, modactions_cog, bot, guild, mod_member, target_member):
        """ban should DM guild members (not external users) via notify_user."""
        interaction = _make_interaction(mod_member, guild, bot)
        await modactions_cog.ban.callback(modactions_cog, interaction, target_member, "reason")

        modactions_cog._mocks["notify_user"].assert_called_once()

    def test_ban_requires_mod_and_up(self, modactions_cog):
        checks = modactions_cog.ban.checks
        assert len(checks) > 0, "/ban must have at least one permission check"


# ==========================================================================
# /unban
# ==========================================================================

class TestUnbanCommand:
    """Tests for the /unban slash command."""

    @pytest.mark.asyncio
    async def test_unban_unbans_user(self, modactions_cog, bot, guild, mod_member):
        """unban should call guild.unban()."""
        external_user = MagicMock(spec=discord.User)
        external_user.id = 7777
        external_user.display_avatar = MagicMock()
        external_user.display_avatar.url = "https://example.com/avatar.png"
        modactions_cog._mocks["user_resolver"].side_effect = lambda _ctx, u: external_user

        # User is banned and NOT in guild
        bot.ban_cache.is_banned.return_value = True
        guild.get_member = MagicMock(return_value=None)

        interaction = _make_interaction(mod_member, guild, bot)
        await modactions_cog.unban.callback(modactions_cog, interaction, external_user, "appeal accepted")

        guild.unban.assert_called_once()

    @pytest.mark.asyncio
    async def test_unban_removes_from_ban_cache(self, modactions_cog, bot, guild, mod_member):
        """unban should call bot.ban_cache.unban()."""
        external_user = MagicMock(spec=discord.User)
        external_user.id = 7777
        external_user.display_avatar = MagicMock()
        modactions_cog._mocks["user_resolver"].side_effect = lambda _ctx, u: external_user
        bot.ban_cache.is_banned.return_value = True
        guild.get_member = MagicMock(return_value=None)

        interaction = _make_interaction(mod_member, guild, bot)
        await modactions_cog.unban.callback(modactions_cog, interaction, external_user, "reason")

        bot.ban_cache.unban.assert_called_once_with(external_user.id)

    @pytest.mark.asyncio
    async def test_unban_creates_case(self, modactions_cog, bot, guild, mod_member):
        """unban should persist an UNBAN case."""
        external_user = MagicMock(spec=discord.User)
        external_user.id = 7777
        external_user.display_avatar = MagicMock()
        modactions_cog._mocks["user_resolver"].side_effect = lambda _ctx, u: external_user
        bot.ban_cache.is_banned.return_value = True
        guild.get_member = MagicMock(return_value=None)

        interaction = _make_interaction(mod_member, guild, bot)
        await modactions_cog.unban.callback(modactions_cog, interaction, external_user, "reason")

        modactions_cog._mocks["guild_service"].inc_caseid.assert_called_once()
        modactions_cog._mocks["user_service"].add_case.assert_called_once()

    @pytest.mark.asyncio
    async def test_unban_rejects_if_not_banned(self, modactions_cog, bot, guild, mod_member):
        """If user is not in ban_cache, unban should raise."""
        external_user = MagicMock(spec=discord.User)
        external_user.id = 7777
        modactions_cog._mocks["user_resolver"].side_effect = lambda _ctx, u: external_user
        bot.ban_cache.is_banned.return_value = False
        guild.get_member = MagicMock(return_value=None)

        interaction = _make_interaction(mod_member, guild, bot)
        with pytest.raises(commands.BadArgument, match="isn't banned"):
            await modactions_cog.unban.callback(modactions_cog, interaction, external_user, "reason")


# ==========================================================================
# /purge
# ==========================================================================

class TestPurgeCommand:
    """Tests for the /purge slash command."""

    @pytest.mark.asyncio
    async def test_purge_purges_messages(self, modactions_cog, bot, guild, mod_member):
        """purge should call channel.purge(limit=N)."""
        channel = make_mock_channel(2001, "offtopic")

        # Make history return an async generator with some messages
        async def mock_history(**kwargs):
            for i in range(5):
                yield MagicMock()
        channel.history = MagicMock(return_value=mock_history())

        interaction = _make_interaction(mod_member, guild, bot, channel=channel)
        await modactions_cog.purge.callback(modactions_cog, interaction, 5)

        channel.purge.assert_called_once_with(limit=5)

    @pytest.mark.asyncio
    async def test_purge_clamps_to_100(self, modactions_cog, bot, guild, mod_member):
        """If limit >= 100, purge should clamp to 100."""
        channel = make_mock_channel(2001, "offtopic")

        async def mock_history(**kwargs):
            for i in range(100):
                yield MagicMock()
        channel.history = MagicMock(return_value=mock_history())

        interaction = _make_interaction(mod_member, guild, bot, channel=channel)
        await modactions_cog.purge.callback(modactions_cog, interaction, 150)

        channel.purge.assert_called_once_with(limit=100)

    @pytest.mark.asyncio
    async def test_purge_rejects_zero(self, modactions_cog, bot, guild, mod_member):
        """purge with limit <= 0 should raise BadArgument."""
        interaction = _make_interaction(mod_member, guild, bot)
        with pytest.raises(commands.BadArgument, match="greater than 0"):
            await modactions_cog.purge.callback(modactions_cog, interaction, 0)

    def test_purge_requires_mod_and_up(self, modactions_cog):
        checks = modactions_cog.purge.checks
        assert len(checks) > 0, "/purge must have at least one permission check"


# ==========================================================================
# /liftwarn
# ==========================================================================

class TestLiftwarnCommand:
    """Tests for the /liftwarn slash command."""

    def _setup_cases(self, mock_us, user_id, case_id="1"):
        """Set up a mock cases document with a WARN case."""
        case = MagicMock()
        case._id = case_id
        case._type = "WARN"
        case.lifted = False
        case.reason = "original reason"

        cases_doc = MagicMock()
        cases_doc.cases.filter.return_value.first.return_value = case
        mock_us.get_cases.return_value = cases_doc
        return case, cases_doc

    @pytest.mark.asyncio
    async def test_liftwarn_lifts_warn_case(self, modactions_cog, bot, guild, mod_member, target_member):
        """liftwarn should set case.lifted=True and save."""
        case, cases_doc = self._setup_cases(
            modactions_cog._mocks["user_service"], target_member.id
        )

        interaction = _make_interaction(mod_member, guild, bot)
        await modactions_cog.liftwarn.callback(modactions_cog, interaction, target_member, "1", "was a mistake")

        assert case.lifted is True
        assert case.lifted_reason == "was a mistake"
        cases_doc.save.assert_called_once()

    @pytest.mark.asyncio
    async def test_liftwarn_sends_log_and_notifies(self, modactions_cog, bot, guild, mod_member, target_member):
        """liftwarn should prepare a log, notify the user, and respond."""
        self._setup_cases(modactions_cog._mocks["user_service"], target_member.id)

        interaction = _make_interaction(mod_member, guild, bot)
        await modactions_cog.liftwarn.callback(modactions_cog, interaction, target_member, "1", "appeal accepted")

        modactions_cog._mocks["prepare_liftwarn_log"].assert_called_once()
        modactions_cog._mocks["notify_user"].assert_called_once()

    @pytest.mark.asyncio
    async def test_liftwarn_rejects_nonexistent_case(self, modactions_cog, bot, guild, mod_member, target_member):
        """liftwarn should raise BadArgument if the case doesn't exist."""
        mock_us = modactions_cog._mocks["user_service"]
        cases_doc = MagicMock()
        cases_doc.cases.filter.return_value.first.return_value = None
        mock_us.get_cases.return_value = cases_doc

        interaction = _make_interaction(mod_member, guild, bot)
        with pytest.raises(commands.BadArgument, match="no case"):
            await modactions_cog.liftwarn.callback(modactions_cog, interaction, target_member, "999", "nope")

    @pytest.mark.asyncio
    async def test_liftwarn_rejects_non_warn_case(self, modactions_cog, bot, guild, mod_member, target_member):
        """liftwarn should reject cases that are not WARNs."""
        mock_us = modactions_cog._mocks["user_service"]
        case = MagicMock()
        case._id = "1"
        case._type = "MUTE"
        case.lifted = False

        cases_doc = MagicMock()
        cases_doc.cases.filter.return_value.first.return_value = case
        mock_us.get_cases.return_value = cases_doc

        interaction = _make_interaction(mod_member, guild, bot)
        with pytest.raises(commands.BadArgument, match="not a warn"):
            await modactions_cog.liftwarn.callback(modactions_cog, interaction, target_member, "1", "nope")

    @pytest.mark.asyncio
    async def test_liftwarn_rejects_already_lifted(self, modactions_cog, bot, guild, mod_member, target_member):
        """liftwarn should reject cases that are already lifted."""
        mock_us = modactions_cog._mocks["user_service"]
        case = MagicMock()
        case._id = "1"
        case._type = "WARN"
        case.lifted = True

        cases_doc = MagicMock()
        cases_doc.cases.filter.return_value.first.return_value = case
        mock_us.get_cases.return_value = cases_doc

        interaction = _make_interaction(mod_member, guild, bot)
        with pytest.raises(commands.BadArgument, match="already lifted"):
            await modactions_cog.liftwarn.callback(modactions_cog, interaction, target_member, "1", "nope")


# ==========================================================================
# /editreason
# ==========================================================================

class TestEditreasonCommand:
    """Tests for the /editreason slash command."""

    def _setup_cases_and_channel(self, modactions_cog, guild, case_id="1"):
        """Set up cases doc and a modlogs channel with history."""
        mock_us = modactions_cog._mocks["user_service"]

        case = MagicMock()
        case._id = case_id
        case._type = "WARN"
        case.reason = "old reason"

        cases_doc = MagicMock()
        cases_doc.cases.filter.return_value.first.return_value = case
        mock_us.get_cases.return_value = cases_doc

        # Set up modlogs channel with async history
        modlogs_channel = make_mock_channel(2002, "mod-logs")

        async def mock_history(**kwargs):
            return
            yield  # make it an async generator that yields nothing

        modlogs_channel.history = MagicMock(return_value=mock_history())

        # The editreason command uses cfg.channels.modlogs (not db_guild.channel_modlogs)
        modactions_cog._mocks["cfg"].channels.modlogs = 2002

        # Ensure guild.get_channel returns our modlogs channel
        original_get_channel = guild.get_channel.side_effect

        def patched_get_channel(cid):
            if cid == 2002:
                return modlogs_channel
            if original_get_channel:
                return original_get_channel(cid)
            return None

        guild.get_channel = MagicMock(side_effect=patched_get_channel)

        return case, cases_doc, modlogs_channel

    @pytest.mark.asyncio
    async def test_editreason_updates_case_reason(self, modactions_cog, bot, guild, mod_member, target_member):
        """editreason should update the case reason and save."""
        case, cases_doc, _ = self._setup_cases_and_channel(modactions_cog, guild)

        interaction = _make_interaction(mod_member, guild, bot)
        await modactions_cog.editreason.callback(
            modactions_cog, interaction, target_member, "1", "new reason"
        )

        assert case.reason == "new reason"
        cases_doc.save.assert_called_once()

    @pytest.mark.asyncio
    async def test_editreason_notifies_user(self, modactions_cog, bot, guild, mod_member, target_member):
        """editreason should notify the user about the case update."""
        self._setup_cases_and_channel(modactions_cog, guild)

        interaction = _make_interaction(mod_member, guild, bot)
        await modactions_cog.editreason.callback(
            modactions_cog, interaction, target_member, "1", "updated"
        )

        modactions_cog._mocks["notify_user"].assert_called_once()

    @pytest.mark.asyncio
    async def test_editreason_prepares_log(self, modactions_cog, bot, guild, mod_member, target_member):
        """editreason should call prepare_editreason_log with old and new reason."""
        case, _, _ = self._setup_cases_and_channel(modactions_cog, guild)

        interaction = _make_interaction(mod_member, guild, bot)
        await modactions_cog.editreason.callback(
            modactions_cog, interaction, target_member, "1", "new"
        )

        modactions_cog._mocks["prepare_editreason_log"].assert_called_once()
        call_args = modactions_cog._mocks["prepare_editreason_log"].call_args[0]
        # Should pass old_reason as the 4th argument
        assert call_args[3] == "old reason"

    @pytest.mark.asyncio
    async def test_editreason_rejects_nonexistent_case(self, modactions_cog, bot, guild, mod_member, target_member):
        """editreason should raise BadArgument for missing case."""
        mock_us = modactions_cog._mocks["user_service"]
        cases_doc = MagicMock()
        cases_doc.cases.filter.return_value.first.return_value = None
        mock_us.get_cases.return_value = cases_doc

        interaction = _make_interaction(mod_member, guild, bot)
        with pytest.raises(commands.BadArgument, match="no case"):
            await modactions_cog.editreason.callback(
                modactions_cog, interaction, target_member, "999", "nope"
            )
