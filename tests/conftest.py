"""Shared fixtures for all tests."""
import os

# Set test environment variables BEFORE any bot modules are imported
os.environ.setdefault("MAIN_GUILD_ID", "123456789")
os.environ.setdefault("GUILD_OWNER_ID", "500")
os.environ.setdefault("CHROMEY_TOKEN", "fake-token-for-testing")
os.environ.setdefault("DB_CONNECTION_STRING", "mongodb://localhost:27017")

import sys
from unittest.mock import MagicMock

# Mock the database module to prevent actual MongoDB connection during tests
_mock_db = MagicMock()
sys.modules.setdefault('utils.database', _mock_db)

import pytest
from unittest.mock import patch
from tests.mocks.discord_mocks import (
    make_mock_bot, make_mock_guild, make_mock_member,
    make_mock_channel, make_mock_role, make_mock_interaction,
)
from tests.mocks.db_mocks import MockGuildService, MockUserService


# Test role IDs
ADMIN_ROLE_ID = 1001
MOD_ROLE_ID = 1002
NERDS_ROLE_ID = 1003
TIMEOUT_ROLE_ID = 1004
RULES_ROLE_ID = 1005
BIRTHDAY_ROLE_ID = 1006

# Test channel IDs
OFFTOPIC_CHANNEL_ID = 2001
MODLOGS_CHANNEL_ID = 2002
PRIVATE_LOGS_CHANNEL_ID = 2003
PUBLIC_LOGS_CHANNEL_ID = 2004
REPORTS_CHANNEL_ID = 2005
GENERAL_CHANNEL_ID = 2006
RULES_CHANNEL_ID = 2007


@pytest.fixture
def mock_cfg():
    """Mock config with test IDs."""
    cfg = MagicMock()
    cfg.guild_id = 123456789
    cfg.guild_owner_id = 500
    cfg.dev = False

    cfg.roles = MagicMock()
    cfg.roles.administrator = ADMIN_ROLE_ID
    cfg.roles.moderator = MOD_ROLE_ID
    cfg.roles.nerds = NERDS_ROLE_ID
    cfg.roles.timeout = TIMEOUT_ROLE_ID
    cfg.roles.rules = RULES_ROLE_ID
    cfg.roles.birthday = BIRTHDAY_ROLE_ID

    cfg.channels = MagicMock()
    cfg.channels.offtopic = OFFTOPIC_CHANNEL_ID
    cfg.channels.modlogs = MODLOGS_CHANNEL_ID
    cfg.channels.private_logs = PRIVATE_LOGS_CHANNEL_ID
    cfg.channels.public_logs = PUBLIC_LOGS_CHANNEL_ID
    cfg.channels.reports = REPORTS_CHANNEL_ID
    cfg.channels.general = GENERAL_CHANNEL_ID
    cfg.channels.rules = RULES_CHANNEL_ID

    return cfg


@pytest.fixture
def test_roles():
    """Create test roles matching config IDs."""
    return {
        'admin': make_mock_role(ADMIN_ROLE_ID, "Administrator", position=90),
        'mod': make_mock_role(MOD_ROLE_ID, "Moderator", position=80),
        'nerds': make_mock_role(NERDS_ROLE_ID, "Nerds", position=70),
        'timeout': make_mock_role(TIMEOUT_ROLE_ID, "Timeout", position=10),
        'rules': make_mock_role(RULES_ROLE_ID, "Rules", position=10),
        'birthday': make_mock_role(BIRTHDAY_ROLE_ID, "Birthday", position=5),
    }


@pytest.fixture
def test_channels():
    """Create test channels matching config IDs."""
    return {
        'offtopic': make_mock_channel(OFFTOPIC_CHANNEL_ID, "offtopic"),
        'modlogs': make_mock_channel(MODLOGS_CHANNEL_ID, "mod-logs"),
        'private_logs': make_mock_channel(PRIVATE_LOGS_CHANNEL_ID, "private-logs"),
        'public_logs': make_mock_channel(PUBLIC_LOGS_CHANNEL_ID, "public-logs"),
        'reports': make_mock_channel(REPORTS_CHANNEL_ID, "reports"),
        'general': make_mock_channel(GENERAL_CHANNEL_ID, "general"),
        'rules': make_mock_channel(RULES_CHANNEL_ID, "rules"),
    }


@pytest.fixture
def admin_member(test_roles):
    return make_mock_member(id=200, name="Admin", roles=[test_roles['admin']], top_role_position=90)


@pytest.fixture
def mod_member(test_roles):
    return make_mock_member(id=300, name="Mod", roles=[test_roles['mod']], top_role_position=80)


@pytest.fixture
def nerd_member(test_roles):
    return make_mock_member(id=400, name="Nerd", roles=[test_roles['nerds']], top_role_position=70)


@pytest.fixture
def regular_member():
    return make_mock_member(id=500, name="Regular", top_role_position=1)


@pytest.fixture
def target_member():
    """A member to be the target of mod actions."""
    return make_mock_member(id=600, name="Target", top_role_position=1)


@pytest.fixture
def mock_guild_service():
    return MockGuildService()


@pytest.fixture
def mock_user_service():
    return MockUserService()


@pytest.fixture
def guild(test_roles, test_channels, admin_member, mod_member, nerd_member, regular_member, target_member):
    all_roles = list(test_roles.values())
    all_channels = list(test_channels.values())
    all_members = [admin_member, mod_member, nerd_member, regular_member, target_member]
    g = make_mock_guild(
        id=123456789,
        members=all_members,
        roles=all_roles,
        channels=all_channels,
        owner=admin_member
    )
    return g


@pytest.fixture
def bot(guild):
    b = make_mock_bot()
    b.get_guild = MagicMock(return_value=guild)
    return b
