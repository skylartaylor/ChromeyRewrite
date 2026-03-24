import json
from typing import List

import aiohttp
import discord
from aiocache import cached
from discord import app_commands
from data.services.guild_service import guild_service


@cached(ttl=3600)
async def get_skylar_api():
    async with aiohttp.ClientSession() as session:
        async with session.get('https://raw.githubusercontent.com/skylartaylor/cros-updates/master/src/data/cros-updates.json') as response:
            if response.status == 200:
                text = await response.text()
                return json.loads(text)
            else:
                return None


async def board_autocompleter(interaction: discord.Interaction, current: str) -> List[app_commands.Choice[str]]:
    boards = await get_skylar_api()
    if boards is None:
        return []

    results = [device.get("Codename") for device in boards
               if device.get("Codename") is not None
               and len(device.get("Codename")) < 60
               and current.lower() in device.get("Codename").lower()]
    results.sort()
    return [app_commands.Choice(name=b, value=b) for b in results[:25]]


async def device_autocompleter(interaction: discord.Interaction, current: str) -> List[app_commands.Choice[str]]:
    boards = await get_skylar_api()
    if boards is None:
        return []

    devices = [device.get("Brand names")[:100] for device in boards
               if device.get("Brand names") is not None
               and current.lower() in device.get("Brand names").lower()]
    devices.sort()
    return [app_commands.Choice(name=d, value=d) for d in devices[:25]]


async def tags_autocomplete(interaction: discord.Interaction, current: str) -> List[app_commands.Choice[str]]:
    tags = [tag.name.lower() for tag in guild_service.get_guild().tags]
    tags = list(set(tags))
    tags.sort()
    return [app_commands.Choice(name=t, value=t) for t in tags if t.lower().startswith(current.lower())][:25]
