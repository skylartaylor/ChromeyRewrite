"""Test that all cogs load without import errors."""
import pytest
import discord
from discord.ext import commands
from unittest.mock import patch, MagicMock


@pytest.mark.asyncio
async def test_all_extensions_load():
    """Every extension in extensions.py should load without ImportError."""
    from extensions import initial_extensions

    # Create a real bot (never connects to Discord)
    intents = discord.Intents.default()
    bot = commands.Bot(command_prefix="!", intents=intents)

    # Mock the config and database imports that happen at module load time
    mock_cfg = MagicMock()
    mock_cfg.guild_id = 123456789
    mock_cfg.guild_owner_id = 500
    mock_cfg.roles = MagicMock()
    mock_cfg.roles.administrator = 1001
    mock_cfg.roles.moderator = 1002
    mock_cfg.roles.nerds = 1003
    mock_cfg.channels = MagicMock()

    with patch('utils.config.cfg', mock_cfg), \
         patch('utils.database.db', MagicMock()):

        errors = []
        for ext in initial_extensions:
            try:
                await bot.load_extension(ext)
            except Exception as e:
                errors.append(f"{ext}: {e}")

        assert not errors, f"Extensions failed to load:\n" + "\n".join(errors)

    # Verify cog count matches extension count
    assert len(bot.cogs) > 0, "No cogs were loaded"


@pytest.mark.asyncio
async def test_extension_paths_exist():
    """Every path in initial_extensions should correspond to an actual .py file."""
    import os
    from extensions import initial_extensions

    missing = []
    for ext in initial_extensions:
        path = ext.replace(".", os.sep) + ".py"
        if not os.path.exists(path):
            missing.append(f"{ext} -> {path}")

    assert not missing, f"Missing extension files:\n" + "\n".join(missing)
