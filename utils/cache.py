import discord
from .config import cfg
from .logging import logger


class BanCache:
    def __init__(self, bot):
        self.bot = bot
        self.cache = set()

    async def fetch_ban_cache(self):
        guild = self.bot.get_guild(cfg.guild_id)
        the_list = [ban async for ban in guild.bans(limit=None)]
        self.cache = {entry.user.id for entry in the_list}

    def is_banned(self, user_id):
        return user_id in self.cache

    def ban(self, user_id):
        self.cache.add(user_id)

    def unban(self, user_id):
        self.cache.discard(user_id)


class IssueCache:
    def __init__(self, bot):
        self.bot = bot
        self.cache = {}

    def __contains__(self, item):
        if item in self.cache:
            return True

    async def fetch_issue_cache(self):
        guild = self.bot.get_guild(cfg.guild_id)
        if not guild:
            return

        channel = guild.get_channel(cfg.channels.support)
        if channel is None:
            logger.warn("Support channel not found! The /issue command will not work.")
            return

        async for message in channel.history(limit=None, oldest_first=True):
            if message.author.id != self.bot.user.id:
                continue
            if not message.embeds:
                continue
            embed = message.embeds[0]
            if not embed.footer.text:
                continue
            if embed.footer.text.startswith("Submitted by"):
                self.cache[f"{embed.title}"] = message
            else:
                continue


class RuleCache:
    def __init__(self, bot):
        self.bot = bot
        self.cache = {}

    async def fetch_rule_cache(self):
        guild = self.bot.get_guild(cfg.guild_id)
        if not guild:
            return

        channel = guild.get_channel(cfg.channels.rules)
        if channel is None:
            logger.warn("Rules channel not found! The /rule command will not work.")
            return

        async for message in channel.history(limit=None, oldest_first=True):
            if not message.embeds:
                continue
            for embed in message.embeds:
                self.cache[f"{embed.title}"] = embed
