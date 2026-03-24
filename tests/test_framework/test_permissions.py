"""Test permission level calculations.

Expected behaviors from old py-cord source (commit 3f74b60):
- Level 0: Everyone
- Level 1: Nerds role (ID 1003 in tests)
- Level 2: Moderator role (ID 1002)
- Level 3: Administrator role (ID 1001)
- Level 4: Guild owner
- Level 5: Bot owner (guild_owner_id in config)
- Each level cascades (admin has nerd permissions)
"""

import pytest
from unittest.mock import MagicMock

from tests.mocks.discord_mocks import make_mock_member, make_mock_role, make_mock_guild
from utils.framework.permissions import gatekeeper


@pytest.fixture
def nobody(test_roles):
    """A member with no roles and an ID that is NOT the bot owner (500)."""
    return make_mock_member(id=9001, name="Nobody", roles=[], top_role_position=0)


class TestPermissionLevelZero:
    """Level 0 — everyone passes."""

    def test_regular_member_passes_level_0(self, guild, nobody):
        assert gatekeeper.has(guild, nobody, 0) is True

    def test_nerd_passes_level_0(self, guild, nerd_member):
        assert gatekeeper.has(guild, nerd_member, 0) is True


class TestPermissionLevelOne:
    """Level 1 — Nerds role (ID 1003) required."""

    def test_nerd_passes_level_1(self, guild, nerd_member):
        assert gatekeeper.has(guild, nerd_member, 1) is True

    def test_no_role_member_fails_level_1(self, guild, nobody):
        assert gatekeeper.has(guild, nobody, 1) is False

    def test_mod_passes_level_1_via_cascade(self, guild, mod_member):
        """Moderators cascade down to nerd permissions."""
        assert gatekeeper.has(guild, mod_member, 1) is True

    def test_admin_passes_level_1_via_cascade(self, guild, admin_member):
        """Administrators cascade down to nerd permissions."""
        assert gatekeeper.has(guild, admin_member, 1) is True


class TestPermissionLevelTwo:
    """Level 2 — Moderator role (ID 1002) required."""

    def test_mod_passes_level_2(self, guild, mod_member):
        assert gatekeeper.has(guild, mod_member, 2) is True

    def test_nerd_fails_level_2(self, guild, nerd_member):
        assert gatekeeper.has(guild, nerd_member, 2) is False

    def test_admin_passes_level_2_via_cascade(self, guild, admin_member):
        """Administrators cascade down to moderator permissions."""
        assert gatekeeper.has(guild, admin_member, 2) is True


class TestPermissionLevelThree:
    """Level 3 — Administrator role (ID 1001) required."""

    def test_admin_passes_level_3(self, guild, admin_member):
        assert gatekeeper.has(guild, admin_member, 3) is True

    def test_mod_fails_level_3(self, guild, mod_member):
        assert gatekeeper.has(guild, mod_member, 3) is False

    def test_nerd_fails_level_3(self, guild, nerd_member):
        assert gatekeeper.has(guild, nerd_member, 3) is False


class TestPermissionLevelFour:
    """Level 4 — Guild owner required."""

    def test_guild_owner_passes_level_4(self, guild, admin_member):
        # admin_member is set as guild.owner in conftest
        assert gatekeeper.has(guild, admin_member, 4) is True

    def test_non_owner_admin_fails_level_4(self, guild, test_roles):
        """An admin who is NOT the guild owner should fail level 4."""
        other_admin = make_mock_member(
            id=9999, name="OtherAdmin",
            roles=[test_roles['admin']], top_role_position=90,
        )
        assert gatekeeper.has(guild, other_admin, 4) is False

    def test_no_role_member_fails_level_4(self, guild, nobody):
        assert gatekeeper.has(guild, nobody, 4) is False


class TestPermissionLevelFive:
    """Level 5 — Bot owner (member.id == cfg.guild_owner_id)."""

    def test_bot_owner_passes_level_5(self, guild):
        # cfg.guild_owner_id is 500 per conftest env vars
        bot_owner = make_mock_member(id=500, name="BotOwner")
        assert gatekeeper.has(guild, bot_owner, 5) is True

    def test_guild_owner_fails_level_5_if_not_bot_owner(self, guild, admin_member):
        # admin_member.id is 200, guild_owner_id is 500
        assert gatekeeper.has(guild, admin_member, 5) is False

    def test_no_role_member_fails_level_5(self, guild, nobody):
        # nobody.id is 9001, not 500
        assert gatekeeper.has(guild, nobody, 5) is False


class TestEdgeCases:
    """Edge cases and error handling."""

    def test_wrong_guild_id_fails(self, test_roles, nerd_member):
        """Permission checks should fail when guild.id != cfg.guild_id."""
        wrong_guild = make_mock_guild(
            id=999,
            roles=list(test_roles.values()),
            members=[nerd_member],
        )
        assert gatekeeper.has(wrong_guild, nerd_member, 1) is False

    def test_missing_role_in_guild_returns_false(self, nobody):
        """If the guild has no matching role object, get_role returns None
        and the check should return False — not crash."""
        empty_guild = make_mock_guild(id=123456789, roles=[], members=[nobody])
        assert gatekeeper.has(empty_guild, nobody, 1) is False

    def test_undefined_level_raises(self, guild, nobody):
        with pytest.raises(AttributeError, match="Undefined permission level"):
            gatekeeper.has(guild, nobody, 99)

    def test_level_info_strings(self):
        assert gatekeeper.level_info(0) == "Everyone and up"
        assert gatekeeper.level_info(1) == "Nerds and up"
        assert gatekeeper.level_info(5) == "Bot owner"

    def test_lowest_and_highest_level(self):
        assert gatekeeper.lowest_level == 0
        assert gatekeeper.highest_level == 5
