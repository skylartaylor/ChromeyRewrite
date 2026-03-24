import discord
import feedparser
from data.services.guild_service import guild_service
from discord.ext import commands, tasks
from utils import cfg


class DealWatcher(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # all the feeds we need to watch
        self.feeds = [
            {
                'feed': "https://www.aboutchromebooks.com/feed/",
                'name': "AboutChromebooks.com",
                'profilePicture':
                    "https://cdn.discordapp.com/emojis/363434654000349184.png?v=1",
                'filters': ["deal", "deals"],
                'requiredFilters': [],
                'good_feed': False,
                'prev_data': feedparser.parse('https://www.aboutchromebooks.com/feed/')
            },
            {
                'feed': "https://www.androidpolice.com/feed/",
                'name': "AndroidPolice.com",
                'profilePicture':
                    "https://lh4.googleusercontent.com/-2lq9WcxRgB0/AAAAAAAAAAI/AAAAAAAAAQk/u15SBRi49fE/s250-c-k/photo.jpg",
                'filters': ["deal", "deals", "sale", "sales"],
                'requiredFilters': ["chromebook", "chromebooks", "chromeos", "chrome os"],
                'good_feed': True,
                'prev_data': feedparser.parse('https://www.androidpolice.com/feed/')

            },
            {
                'feed': "https://www.androidauthority.com/feed/",
                'name': "AndroidAuthority.com",
                'profilePicture':
                    "https://images-na.ssl-images-amazon.com/images/I/51L8Vd5bndL._SY355_.png",
                'filters': ["deal", "deals", "sale", "sales"],
                'requiredFilters': ["chromebook", "chromebooks", "chromeos", "chrome os" "google chrome os"],
                'good_feed': True,
                'prev_data': feedparser.parse('https://www.androidauthority.com/feed/')
            }
        ]

    async def cog_load(self):
        self.watcher_loop.start()

    async def cog_unload(self):
        self.watcher_loop.cancel()

    @tasks.loop(seconds=60)
    async def watcher_loop(self):
        for feed in self.feeds:
            if feed['good_feed']:
                await self.good_feed(feed)
            else:
                await self.bad_feed(feed)

    @watcher_loop.before_loop
    async def before_watcher(self):
        await self.bot.wait_until_ready()

    async def good_feed(self, feed):
        # determine args (from cached data)
        kwargs = dict(modified=feed["prev_data"].modified if hasattr(feed["prev_data"], 'modified')
                      else None, etag=feed["prev_data"].etag if hasattr(feed["prev_data"], 'modified') else None)
        # fetch feed data w/ args
        data = feedparser.parse(
            feed["feed"], **{k: v for k, v in kwargs.items() if v is not None})

        # has the feed changed?
        if (data.status != 304):
            # get newest post date from cached data. any new post will have a date newer than this
            max_prev_date = max([something["published_parsed"]
                                 for something in feed["prev_data"].entries])
            # get new posts
            new_posts = [
                post for post in data.entries if post["published_parsed"] > max_prev_date]
            if len(new_posts) > 0:
                await self.check_new_entries(feed, new_posts)

        feed["prev_data"] = data

    async def bad_feed(self, feed):
        # fetch feed data
        data = feedparser.parse(feed["feed"])
        # get newest post date from cached data
        max_prev_date = max([something["published_parsed"]
                             for something in feed["prev_data"].entries])
        # get new posts
        new_posts = [
            post for post in data.entries if post["published_parsed"] > max_prev_date]
        if len(new_posts) > 0:
            await self.check_new_entries(feed, new_posts)
        feed["prev_data"] = data

    async def check_new_entries(self, feed, entries):
        for entry in entries:
            post_tags = [tag.term.lower() for tag in entry.tags]
            if len(feed["requiredFilters"]) != 0:
                match = [tag for tag in feed["filters"] if tag in post_tags]
                match_required = [
                    tag for tag in feed["requiredFilters"] if tag in post_tags]
                if len(match) > 0 and len(match_required) > 0:
                    await self.push_update(entry, feed)
            else:
                match = [tag for tag in feed["filters"] if tag in post_tags]
                if len(match) > 0:
                    await self.push_update(entry, feed)

    async def push_update(self, post, feed):
        db_guild = guild_service.get_guild()
        guild_id = cfg.guild_id
        channel = self.bot.get_guild(guild_id).get_channel(
            cfg.channels.deals)
        role = self.bot.get_guild(guild_id).get_role(
            cfg.roles.deals)
        await channel.send(f'{role.mention} New deal was posted!\n{post.title}\n{post.link}', allowed_mentions=discord.AllowedMentions(everyone=False, users=False, roles=True))


async def setup(bot):
    await bot.add_cog(DealWatcher(bot))
