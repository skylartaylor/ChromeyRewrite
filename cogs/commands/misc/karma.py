import datetime
import typing

import discord
import humanize
from discord import app_commands
from discord.ext import commands

from data.services.user_service import user_service
from utils import cfg, ChromeyContext, transform_context
from utils.framework import PermissionsFailure, mod_and_up, nerds_and_up
from utils.framework.permissions import gatekeeper
from utils.views.menu import Menu


def format_history_page(ctx, entries, current_page, all_pages):
    embed = discord.Embed(
        title='History', color=discord.Color(value=0xfcba03))
    for v in entries:
        invoker_text = f"<@{v['from']}>"

        if v["amount"] < 0:
            embed.add_field(
                name=f'{humanize.naturaltime(v["date"])}', value=f'{invoker_text} took {v["amount"]} karma from {ctx.invokee.mention}\n**Reason**: {v["reason"]}', inline=False)
        else:
            embed.add_field(
                name=f'{humanize.naturaltime(v["date"])}', value=f'{invoker_text} gave {v["amount"]} karma to {ctx.invokee.mention}\n**Reason**: {v["reason"]}', inline=False)

    embed.set_footer(text=f'Page {current_page}/{len(all_pages)}')
    return embed


def format_modhistory_page(ctx, entries, current_page, all_pages):
    embed = discord.Embed(
        title='History', color=discord.Color(value=0xfcba03))
    for v in entries:
        target = f"<@{v['to']}>"

        if v["amount"] < 0:
            embed.add_field(
                name=f'{humanize.naturaltime(v["date"])}', value=f'{ctx.invoker} took {v["amount"]} karma from {target}\n**Reason**: {v["reason"]}', inline=False)
        else:
            embed.add_field(
                name=f'{humanize.naturaltime(v["date"])}', value=f'{ctx.invoker} gave {v["amount"]} karma to {target}\n**Reason**: {v["reason"]}', inline=False)

    embed.set_footer(text=f'Page {current_page}/{len(all_pages)}')
    return embed


def format_leaderboard_page(ctx, entries, current_page, all_pages):
    embed = discord.Embed(
        title=f'Leaderboard: Page {current_page}/{len(all_pages)}', color=discord.Color(value=0xfcba03))
    embed.set_footer(icon_url=ctx.author.display_avatar,
                     text="Note: Nerds and Moderators were excluded from these results.")
    embed.description = ""

    for i, data in enumerate(entries):
        user, member = data
        embed.add_field(
            name=f"Rank {i+1}", value=f"<@{member.id}> ({member})\n{user.karma} karma", inline=False)
    return embed


class Karma(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.user_cache = {}

    karma = app_commands.Group(name="karma", description="Interact with karma", guild_ids=[cfg.guild_id])

    @nerds_and_up()
    @karma.command(description="Get a user's karma")
    @app_commands.describe(member="Member to get karma of")
    @transform_context
    async def get(self, ctx: ChromeyContext, member: discord.Member) -> None:
        """Get a user's karma"""

        if isinstance(member, int):
            try:
                member = await self.bot.fetch_user(member)
            except discord.NotFound:
                raise commands.BadArgument(
                    f"Couldn't find user with ID {member}")

        karma, rank, overall = user_service.karma_rank(member.id)

        embed = discord.Embed(
            title=f"Karma results", color=discord.Color(value=0x37b83b))
        embed.add_field(
            name="Karma", value=f'{member.mention} has {karma} karma')
        embed.add_field(
            name="Leaderboard rank", value=f'{member.mention} is rank {rank}/{overall}')
        embed.set_footer(
            text=f'Requested by {ctx.author}', icon_url=ctx.author.display_avatar)

        await ctx.respond(embed=embed)

    @mod_and_up()
    @app_commands.command(description="Force set a user's karma")
    @app_commands.guilds(cfg.guild_id)
    @app_commands.describe(member="Member whose karma to set", val="Karma value to set")
    @transform_context
    async def karmaset(self, ctx: ChromeyContext, member: discord.Member, val: int):
        """Force set a user's karma (mod only)"""

        m = user_service.get_user(member.id)
        m.karma = val
        m.save()

        embed = discord.Embed(title=f"Updated {member}'s karma!",
                              color=discord.Color(value=0x37b83b))
        embed.description = ""
        embed.description += f'**Current karma**: {m.karma}\n'
        embed.set_footer(
            text=f'Requested by {ctx.author}', icon_url=ctx.author.display_avatar)
        await ctx.respond(member.mention, embed=embed)

    @nerds_and_up()
    @karma.command(description="Give up to 3 karma to a user")
    @app_commands.describe(member="User to give karma to", val="Amount of karma (1-3)", reason="Reason for giving karma")
    @transform_context
    async def give(self, ctx: ChromeyContext, member: discord.Member, val: int, reason: str = "No reason."):
        """Give up to 3 karma to a user. Optionally, you can include a reason as an argument."""

        if val < 1 or val > 3:
            raise commands.BadArgument(
                "You can give 1-3 karma in a command!\nExample usage `!karma give @member 3 reason blah blah blah`")

        if member.bot:
            raise commands.BadArgument(
                "You can't give a bot karma")

        if member.id == ctx.author.id and member.id != cfg.guild_owner_id:
            raise commands.BadArgument(
                "You can't give yourself karma")

        receiver = user_service.get_user(member.id)
        receive_action = {
            "amount": val,
            "from": ctx.author.id,
            "date": datetime.datetime.now(),
            "reason": reason
        }
        receiver.karma += val
        receiver.karma_received_history.append(receive_action)
        receiver.save()

        giver = user_service.get_user(ctx.author.id)
        give_action = {
            "amount": val,
            "to": member.id,
            "date": datetime.datetime.now(),
            "reason": reason
        }
        giver.karma_given_history.append(give_action)
        giver.save()

        embed = discord.Embed(title=f"Updated {member.name}#{member.discriminator}'s karma!",
                              color=discord.Color(value=0x37b83b))
        embed.description = ""

        embed.description += f'**Karma given**: {val}\n'
        embed.description += f'**Current karma**: {receiver.karma}\n'
        embed.description += f'**Reason**: {reason}'
        embed.set_footer(
            text=f'Requested by {ctx.author}', icon_url=ctx.author.display_avatar)
        await ctx.respond(member.mention, embed=embed)

    @nerds_and_up()
    @karma.command(description="Take up to 3 karma from a user")
    @app_commands.describe(member="User to take karma from", val="Amount of karma (1-3)", reason="Reason for taking karma")
    @transform_context
    async def take(self, ctx: ChromeyContext, member: discord.Member, val: int, reason: str = "No reason."):
        """Take up to 3 karma from a user. Optionally, you can include a reason as an argument."""

        if val < 1 or val > 3:
            raise commands.BadArgument(
                "You can give 1-3 karma in a command!\nExample usage `!karma give @member 3 reason blah blah blah`")

        if member.bot:
            raise commands.BadArgument(
                "You can't give a bot karma")

        if member.id == ctx.author.id and member.id != cfg.guild_owner_id:
            raise commands.BadArgument(
                "You can't give yourself karma")

        val = (-1) * val

        receiver = user_service.get_user(member.id)
        receive_action = {
            "amount": val,
            "from": ctx.author.id,
            "date": datetime.datetime.now(),
            "reason": reason
        }
        receiver.karma += val
        receiver.karma_received_history.append(receive_action)
        receiver.save()

        giver = user_service.get_user(ctx.author.id)
        give_action = {
            "amount": val,
            "to": member.id,
            "date": datetime.datetime.now(),
            "reason": reason
        }
        giver.karma_given_history.append(give_action)
        giver.save()

        embed = discord.Embed(title=f"Updated {member.name}#{member.discriminator}'s karma!",
                              color=discord.Color(value=0x37b83b))
        embed.description = ""

        embed.description += f'**Karma taken**: {(-1) * val}\n'
        embed.description += f'**Current karma**: {receiver.karma}\n'
        embed.description += f'**Reason**: {reason}'
        embed.set_footer(
            text=f'Requested by {ctx.author}', icon_url=ctx.author.display_avatar)
        await ctx.respond(member.mention, embed=embed)

    @nerds_and_up()
    @karma.command(description="View karma history for a user")
    @app_commands.describe(member="Member whose karma history to get")
    @transform_context
    async def history(self, ctx: ChromeyContext, member: discord.Member):
        """History of a specific user's karma"""

        data = sorted(user_service.get_user(member.id).karma_received_history, key=lambda d: d['date'], reverse=True)

        if not data:
            raise commands.BadArgument("This user had no history.")

        ctx.invokee = member
        menu = Menu(ctx, data, per_page=10, page_formatter=format_history_page, whisper=False)
        await menu.start()

    @nerds_and_up()
    @karma.command(description="View karma actions performed by a mod")
    @app_commands.describe(mod="Mod to see action history of")
    @transform_context
    async def modhistory(self, ctx: ChromeyContext, mod: discord.Member):
        """History of karma given by a user"""

        data = sorted(user_service.get_user(mod.id).karma_given_history, key=lambda d: d['date'], reverse=True)

        if not data:
            raise commands.BadArgument("This user had no history.")

        ctx.invoker = mod
        menu = Menu(ctx, data, per_page=10, page_formatter=format_modhistory_page, whisper=False)
        await menu.start()

    @app_commands.command(description="View karma leaderboard")
    @app_commands.guilds(cfg.guild_id)
    @transform_context
    async def leaderboard(self, ctx: ChromeyContext):
        """Get karma leaderboard for the server"""

        data = user_service.leaderboard()

        if not data:
            raise commands.BadArgument("No history in this guild!")
        else:
            data_final = []
            for leaderboard_user in data:
                member = ctx.guild.get_member(leaderboard_user._id)
                if member is None:
                    try:
                        member = await self.bot.fetch_user(leaderboard_user._id)
                    except:
                        continue
                data_final.append((leaderboard_user, member))

        menu = Menu(ctx, data_final, per_page=10, page_formatter=format_leaderboard_page, whisper=False)
        await menu.start()


async def setup(bot):
    await bot.add_cog(Karma(bot))
