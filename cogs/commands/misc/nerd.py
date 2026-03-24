import asyncio
import datetime

import discord
from discord import app_commands
from discord.ext import commands

from data.services.guild_service import guild_service
from utils import cfg, ChromeyContext, transform_context
from utils.context import PromptData
from utils.framework import PermissionsFailure, always_whisper, nerds_and_up


class Nerd(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @nerds_and_up()
    @app_commands.command(description="Post an embed")
    @app_commands.guilds(cfg.guild_id)
    @app_commands.describe(title="Title for the embed")
    @transform_context
    async def postembed(self, ctx: ChromeyContext, title: str):
        """Post an embed in the current channel (Geniuses only)"""

        # get #common-issues channel
        channel = ctx.channel

        # prompt the user for common issue body
        await ctx.defer(ephemeral=True)
        prompt = PromptData(
            value_name="description",
            description="Please enter a description of this embed (optionally attach an image)",
            convertor=str,
            raw=True)

        res = await ctx.prompt(prompt)
        if res is None:
            await ctx.send_warning("Cancelled new embed.")
            return

        description, response = res

        embed, f = await self.prepare_issues_embed(title, description, response)
        await channel.send(embed=embed, file=f)

    async def prepare_issues_embed(self, title, description, message):
        embed = discord.Embed(title=title)
        embed.color = discord.Color.random()
        embed.description = description
        f = None
        if len(message.attachments) > 0:
            f = await message.attachments[0].to_file()
            embed.set_image(url=f"attachment://{f.filename}")
        embed.set_footer(text=f"Submitted by {message.author}")
        embed.timestamp = datetime.datetime.now()
        return embed, f

    @nerds_and_up()
    @app_commands.command(description="Put user on timeout to read rules")
    @app_commands.guilds(cfg.guild_id)
    @app_commands.describe(member="User to time out")
    @transform_context
    async def rules(self, ctx: ChromeyContext, member: discord.Member):
        """Put user on timeout to read rules (nerds and up)"""

        if member.id == ctx.author.id:
            raise commands.BadArgument("You can't call that on yourself.")
        if member.id == self.bot.user.id:
            raise commands.BadArgument("You can't call that on me :(")

        role = ctx.guild.get_role(cfg.roles.rules)

        if (role is None):
            raise commands.BadArgument('rules role not found!')

        try:
            ctx.tasks.schedule_unrules(member.id, datetime.datetime.now() + datetime.timedelta(minutes=15))
        except Exception:
            raise commands.BadArgument("This user is probably already on timeout.")

        embed = discord.Embed(title="You have been put in timeout.", color=discord.Color(value=0xebde34), description=f'{ctx.author.name} thinks you need to review the rules. You\'ve been placed on timeout for 15 minutes. During this time, you won\'t be able to interact with the server').set_footer(text=f'Requested by {ctx.author}', icon_url=ctx.author.display_avatar)
        try:
            await member.send(embed=embed)
        except discord.Forbidden:
            channel = ctx.guild.get_channel(cfg.channels.offtopic)
            await channel.send(f'{member.mention} I tried to DM this to you, but your DMs are closed! You\'ll be timed out in 10 seconds.', embed=embed)
            await ctx.defer()
            await asyncio.sleep(10)

        await member.add_roles(role)

        await ctx.respond(embed=discord.Embed(title="Done!", color=discord.Color(value=0x37b83b), description=f'Gave {member.mention} the rules role. We\'ll let them know and remove it in 15 minutes.').set_footer(text=f'Requested by {ctx.author}', icon_url=ctx.author.display_avatar))

    @nerds_and_up()
    @app_commands.command(description="Put user on timeout")
    @app_commands.guilds(cfg.guild_id)
    @app_commands.describe(member="User to time out", use_native_timeout="Use Discord's native timeout instead of the timeout role")
    @transform_context
    async def timeout(self, ctx: ChromeyContext, member: discord.Member, use_native_timeout: bool = False):
        """Put user on timeout (nerds and up)"""

        if member.id == ctx.author.id:
            raise commands.BadArgument("You can't call that on yourself.")
        if member.id == self.bot.user.id:
            raise commands.BadArgument("You can't call that on me :(")

        if use_native_timeout:
            # Use Discord's native timeout API
            try:
                ctx.tasks.schedule_untimeout(member.id, datetime.datetime.now() + datetime.timedelta(minutes=15))
            except Exception as e:
                print(e)
                raise commands.BadArgument("This user is probably already on timeout.")

            await member.edit(timed_out_until=discord.utils.utcnow() + datetime.timedelta(minutes=15))

            embed = discord.Embed(title="You have been put in timeout.", color=discord.Color(value=0xebde34), description=f'{ctx.author.name} gave you a timeout. We\'ll remove it in 15 minutes. Please read the rules and review them.').set_footer(text=f'Requested by {ctx.author}', icon_url=ctx.author.display_avatar)
            try:
                await member.send(embed=embed)
            except discord.Forbidden:
                channel = ctx.guild.get_channel(cfg.channels.offtopic)
                await channel.send(f'{member.mention} I tried to DM this to you, but your DMs are closed!', embed=embed)

            await ctx.respond(embed=discord.Embed(title="Done!", color=discord.Color(value=0x37b83b), description=f'Timed out {member.mention} using Discord native timeout. We\'ll let them know and remove it in 15 minutes.').set_footer(text=f'Requested by {ctx.author}', icon_url=ctx.author.display_avatar))
        else:
            # Use role-based timeout
            role = ctx.guild.get_role(cfg.roles.timeout)

            if (role is None):
                raise commands.BadArgument('timeout role not found!')

            try:
                ctx.tasks.schedule_untimeout_role(member.id, datetime.datetime.now() + datetime.timedelta(minutes=15))
            except Exception as e:
                print(e)
                raise commands.BadArgument("This user is probably already on timeout.")

            embed = discord.Embed(title="You have been put in timeout.", color=discord.Color(value=0xebde34), description=f'{ctx.author.name} gave you the timeout role. We\'ll remove it in 15 minutes. Please read the message in the timeout channel and review the rules.').set_footer(text=f'Requested by {ctx.author}', icon_url=ctx.author.display_avatar)
            try:
                await member.send(embed=embed)
            except discord.Forbidden:
                channel = ctx.guild.get_channel(cfg.channels.offtopic)
                await channel.send(f'{member.mention} I tried to DM this to you, but your DMs are closed! You\'ll be timed out in 10 seconds.', embed=embed)
                await ctx.defer()
                await asyncio.sleep(10)

            await member.add_roles(role)

            await ctx.respond(embed=discord.Embed(title="Done!", color=discord.Color(value=0x37b83b), description=f'Gave {member.mention} the timeout role. We\'ll let them know and remove it in 15 minutes.').set_footer(text=f'Requested by {ctx.author}', icon_url=ctx.author.display_avatar))

    @nerds_and_up()
    @app_commands.command(description="Create a poll")
    @app_commands.guilds(cfg.guild_id)
    @app_commands.describe(content="Description for the poll")
    @always_whisper
    @transform_context
    async def poll(self, ctx: ChromeyContext, content: str):
        """Create a poll (Nerds and up)"""

        embed = discord.Embed(title="New poll!", description=content, color=discord.Color.blurple())
        msg = await ctx.channel.send(embed=embed)
        await msg.add_reaction('👍')
        await msg.add_reaction('👎')

        await ctx.send_success("Done!")


async def setup(bot):
    await bot.add_cog(Nerd(bot))
