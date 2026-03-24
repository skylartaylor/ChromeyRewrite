"""One-time database setup script.

Creates the Guild document in MongoDB that the bot requires.
Role and channel IDs are now stored in config.json, not the database.

Usage:
    1. Copy .env.example to .env and fill in your values
    2. Copy config.example.json to config.json and fill in your role/channel IDs
    3. Start MongoDB (or use a connection string)
    4. Run: python setup.py
"""
import asyncio
import os

import mongoengine
from dotenv import find_dotenv, load_dotenv

from data.model.guild import Guild

load_dotenv(find_dotenv())


async def setup():
    print("STARTING SETUP...")
    guild = Guild()
    guild._id = int(os.environ.get("MAIN_GUILD_ID"))
    guild.case_id = 1
    guild.filter_excluded_channels = []
    guild.filter_excluded_guilds = []
    guild.logging_excluded_channels = []
    guild.locked_channels = []
    guild.save()
    print(f"Guild document created for ID {guild._id}")
    print("DONE — you can now start the bot with: python main.py")


if __name__ == "__main__":
    if os.environ.get("DB_CONNECTION_STRING") is None:
        mongoengine.register_connection(
            host=os.environ.get("DB_HOST"),
            port=int(os.environ.get("DB_PORT")),
            alias="default", name="chromey")
    else:
        mongoengine.register_connection(
            host=os.environ.get("DB_CONNECTION_STRING"),
            alias="default", name="chromey")
    asyncio.run(setup())
