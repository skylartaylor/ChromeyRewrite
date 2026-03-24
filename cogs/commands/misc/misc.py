import base64
import datetime
import io
import json

import discord
import pytimeparse
from discord import app_commands
from discord.ext import commands
from PIL import Image

from data.services.guild_service import guild_service
from utils import cfg, ChromeyContext, transform_context
from utils.framework import PermissionsFailure, always_whisper, whisper
from utils.framework.permissions import gatekeeper


class PFPView(discord.ui.View):
    def __init__(self, ctx: ChromeyContext):
        super().__init__(timeout=30)
        self.ctx = ctx

    async def on_timeout(self):
        for child in self.children:
            child.disabled = True
        await self.ctx.respond_or_edit(view=self)


class PFPButton(discord.ui.Button):
    def __init__(self, ctx: ChromeyContext, member: discord.Member):
        super().__init__(label="Show other avatar", style=discord.ButtonStyle.primary)
        self.ctx = ctx
        self.member = member
        self.other = False

    async def callback(self, interaction: discord.Interaction):
        if interaction.user != self.ctx.author:
            return
        if not self.other:
            avatar = self.member.guild_avatar
            self.other = not self.other
        else:
            avatar = self.member.avatar or self.member.default_avatar
            self.other = not self.other

        embed = interaction.message.embeds[0]
        embed.set_image(url=avatar.replace(size=4096))

        animated = ["gif", "png", "jpeg", "webp"]
        not_animated = ["png", "jpeg", "webp"]

        def fmt(format_):
            return f"[{format_}]({avatar.replace(format=format_, size=4096)})"

        if avatar.is_animated():
            embed.description = f"View As\n {'  '.join([fmt(format_) for format_ in animated])}"
        else:
            embed.description = f"View As\n {'  '.join([fmt(format_) for format_ in not_animated])}"

        await interaction.response.edit_message(embed=embed)


class Misc(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.spam_cooldown = commands.CooldownMapping.from_cooldown(
            3, 15.0, commands.BucketType.channel)

        self.helpers_cooldown = commands.CooldownMapping.from_cooldown(
            1, 86400, commands.BucketType.member)

        try:
            with open('emojis.json') as f:
                self.emojis = json.loads(f.read())
        except:
            raise Exception(
                "Could not find emojis.json. Make sure to run scrape_emojis.py")

    @app_commands.command(description="Send yourself a reminder after a given time gap")
    @app_commands.guilds(cfg.guild_id)
    @app_commands.describe(reminder="What do you want to be reminded?", duration="When do we remind you? (i.e 1m, 1h, 1d)")
    @whisper
    @transform_context
    async def remindme(self, ctx: ChromeyContext, reminder: str, duration: str):
        """Sends you a reminder after a given time gap"""
        now = datetime.datetime.now()
        delta = pytimeparse.parse(duration)
        if delta is None:
            raise commands.BadArgument(
                "Please give me a valid time to remind you! (i.e 1h, 30m)")

        time = now + datetime.timedelta(seconds=delta)
        if time < now:
            raise commands.BadArgument("Time has to be in the future >:(")
        reminder = discord.utils.escape_markdown(reminder)

        ctx.tasks.schedule_reminder(ctx.author.id, reminder, time)
        embed = discord.Embed(title="Reminder set", color=discord.Color.random(
        ), description=f"We'll remind you {discord.utils.format_dt(time, style='R')}")
        await ctx.respond(embed=embed, ephemeral=ctx.whisper, delete_after=5)

    @app_commands.command(description="Post large version of a given emoji")
    @app_commands.guilds(cfg.guild_id)
    @app_commands.describe(emoji="Emoji to enlarge")
    @transform_context
    async def jumbo(self, ctx: ChromeyContext, emoji: str):
        """Posts large version of a given emoji"""
        # non-mod users will be ratelimited
        bot_chan = cfg.channels.offtopic
        if not gatekeeper.has(ctx.guild, ctx.author, 2) and ctx.channel.id != bot_chan:
            bucket = self.spam_cooldown.get_bucket(ctx.interaction)
            if bucket.update_rate_limit():
                raise commands.BadArgument("This command is on cooldown.")

        # is this a regular Unicode emoji?
        try:
            em = await commands.PartialEmojiConverter().convert(ctx, emoji)
        except commands.PartialEmojiConversionFailure:
            em = emoji
        if isinstance(em, str):
            async with ctx.channel.typing():
                emoji_url_file = self.emojis.get(em)
                if emoji_url_file is None:
                    raise commands.BadArgument(
                        "Couldn't find a suitable emoji.")

            im = Image.open(io.BytesIO(base64.b64decode(emoji_url_file)))
            image_conatiner = io.BytesIO()
            im.save(image_conatiner, 'png')
            image_conatiner.seek(0)
            _file = discord.File(image_conatiner, filename='image.png')
            await ctx.respond(file=_file)
        else:
            await ctx.respond(em.url)

    @app_commands.command(description="Get avatar of another user or yourself.")
    @app_commands.guilds(cfg.guild_id)
    @app_commands.describe(member="User to get avatar of")
    @whisper
    @transform_context
    async def avatar(self, ctx: ChromeyContext, member: discord.Member = None) -> None:
        """Get avatar of another user or yourself."""
        if member is None:
            member = ctx.author

        await self.handle_avatar(ctx, member)

    async def handle_avatar(self, ctx, member: discord.Member):
        embed = discord.Embed(title=f"{member}'s avatar")
        animated = ["gif", "png", "jpeg", "webp"]
        not_animated = ["png", "jpeg", "webp"]

        avatar = member.avatar or member.default_avatar

        def fmt(format_):
            return f"[{format_}]({avatar.replace(format=format_, size=4096)})"

        if member.display_avatar.is_animated():
            embed.description = f"View As\n {'  '.join([fmt(format_) for format_ in animated])}"
        else:
            embed.description = f"View As\n {'  '.join([fmt(format_) for format_ in not_animated])}"

        embed.set_image(url=avatar.replace(size=4096))
        embed.color = discord.Color.random()

        view = PFPView(ctx)
        if member.guild_avatar is not None:
            view.add_item(PFPButton(ctx, member))

        view.message = await ctx.respond(embed=embed, ephemeral=ctx.whisper, view=view)

    @app_commands.command(description="Tag helpers, usable in #support once every 24 hours per user")
    @app_commands.guilds(cfg.guild_id)
    @always_whisper
    @transform_context
    async def helpers(self, ctx: ChromeyContext):
        """Tag helpers, usable in #support once every 24 hours per user"""
        if ctx.channel.id != cfg.channels.support:
            raise commands.BadArgument(f'This command is only usable in <#{cfg.channels.support}>!')

        bucket = self.helpers_cooldown.get_bucket(ctx)
        current = datetime.datetime.now().replace(tzinfo=datetime.timezone.utc).timestamp()
        if bucket.update_rate_limit(current):
            raise commands.BadArgument("This command is on cooldown.")

        helper_role = ctx.guild.get_role(cfg.roles.helpers)
        await ctx.channel.send(f'{ctx.author.mention} pinged {helper_role.mention}', allowed_mentions=discord.AllowedMentions(roles=True))
        await ctx.send_success("Done!")


async def setup(bot):
    await bot.add_cog(Misc(bot))
