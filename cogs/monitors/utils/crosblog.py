import discord
import feedparser
from data.services.guild_service import guild_service
from discord.ext import commands, tasks
from utils import cfg


class CrosBlog(commands.Cog):
    """Watch Google's release feed to watch for new ChromeOS updates. Send to Discord channel if found."""

    def __init__(self, bot):
        self.bot = bot
        self.url = "http://feeds.feedburner.com/GoogleChromeReleases"
        self.prev_data = feedparser.parse(self.url)

    async def cog_load(self):
        self.watcher_loop.start()

    async def cog_unload(self):
        self.watcher_loop.cancel()

    @tasks.loop(seconds=60)
    async def watcher_loop(self):
        # fetch feed posts
        data = feedparser.parse(self.url)
        # determine the newest post date from the cached posts
        max_prev_date = max([something["published_parsed"]
                             for something in self.prev_data.entries])
        # get a list of posts from the new posts where the date is newer than the max_prev_date
        new_posts = [
            post for post in data.entries if post["published_parsed"] > max_prev_date]
        # new posts?
        if len(new_posts) > 0:
            # check each new post for matching tags
            await self.check_new_entries(new_posts)

        # update local cache
        self.prev_data = data

    @watcher_loop.before_loop
    async def before_watcher(self):
        await self.bot.wait_until_ready()

    async def check_new_entries(self, posts):
        # loop through new entries to see if tags contain one that we want
        # if we find match, post update in channel
        for post in posts:
            try:
                tags = [thing["term"] for thing in post["tags"]]
            except Exception:
                continue

            if "Chrome OS" in tags:
                if "Stable updates" in tags:
                    await self.push_update(post, "Stable Channel")
                elif "Beta updates" in tags:
                    await self.push_update(post, "Beta Channel")
                elif "Dev updates" in tags:
                    await self.push_update(post, "Dev Channel")
                elif "Canary updates" in tags:
                    await self.push_update(post, "Canary Channel")

    async def push_update(self, post, category=None):
        guild_id = cfg.guild_id
        guild_roles = self.bot.get_guild(guild_id).roles
        channel = self.bot.get_guild(guild_id).get_channel(
            cfg.channels.deals)
        if category is None:
            await channel.send(f'New blog was posted!\n{post.title}\n{post.link}', allowed_mentions=discord.AllowedMentions(roles=True))
        else:
            role = discord.utils.get(guild_roles, name=category)
            if role:
                await channel.send(f'{role.mention} New blog was posted for {category}!\n{post.title}\n{post.link}', allowed_mentions=discord.AllowedMentions(roles=True))


async def setup(bot):
    await bot.add_cog(CrosBlog(bot))
