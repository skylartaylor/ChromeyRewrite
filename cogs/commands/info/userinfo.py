import discord
from discord import app_commands
from discord.ext import commands
from discord.utils import format_dt

from datetime import datetime
from math import floor
from typing import Union

from data.services.user_service import user_service
from utils import cfg, ChromeyContext, transform_context
from utils.framework import PermissionsFailure, whisper
from utils.framework.permissions import gatekeeper
from utils.menu import Menu
from utils.framework.transformers import user_resolver


def format_cases_page(ctx, entries, current_page, all_pages):
    """Formats the page for the cases embed."""
    page_count = 0

    user = ctx.case_user
    u = user_service.get_user(user.id)

    for page in all_pages:
        for case in page:
            page_count = page_count + 1
    embed = discord.Embed(
        title='Cases', color=discord.Color.blurple())
    embed.set_author(name=user, icon_url=user.display_avatar)
    for case in entries:
        timestamp = case.date
        formatted = f"{format_dt(timestamp, style='F')} ({format_dt(timestamp, style='R')})"
        if case._type == "WARN" or case._type == "LIFTWARN":
            if case.lifted:
                embed.add_field(name=f'{determine_emoji(case._type)} Case #{case._id} [LIFTED]',
                                value=f'**Reason**: {case.reason}\n**Lifted by**: {case.lifted_by_tag}\n**Lift reason**: {case.lifted_reason}\n**Warned on**: {formatted}', inline=True)
            elif case._type == "LIFTWARN":
                embed.add_field(name=f'{determine_emoji(case._type)} Case #{case._id} [LIFTED (legacy)]',
                                value=f'**Reason**: {case.reason}\n**Moderator**: {case.mod_tag}\n**Warned on**: {formatted}', inline=True)
            else:
                embed.add_field(name=f'{determine_emoji(case._type)} Case #{case._id}',
                                value=f'**Reason**: {case.reason}\n**Moderator**: {case.mod_tag}\n**Warned on**: {formatted}', inline=True)
        elif case._type == "MUTE":
            embed.add_field(name=f'{determine_emoji(case._type)} Case #{case._id}',
                            value=f'**{pun_map[case._type]}**: {case.punishment}\n**Reason**: {case.reason}\n**Moderator**: {case.mod_tag}\n**Time**: {formatted}', inline=True)
        elif case._type in pun_map:
            embed.add_field(name=f'{determine_emoji(case._type)} Case #{case._id}',
                            value=f'**Reason**: {case.reason}\n**Moderator**: {case.mod_tag}\n**{pun_map[case._type]} on**: {formatted}', inline=True)
        else:
            embed.add_field(name=f'{determine_emoji(case._type)} Case #{case._id}',
                            value=f'**Reason**: {case.reason}\n**Moderator**: {case.mod_tag}\n**Time**: {formatted}', inline=True)
    embed.set_footer(
        text=f"Page {current_page} of {len(all_pages)} - newest cases first ({page_count} total cases)")
    return embed


pun_map = {
    "KICK": "Kicked",
    "BAN": "Banned",
    "CLEM": "Clemmed",
    "UNBAN": "Unbanned",
    "MUTE": "Duration",
}


def determine_emoji(type):
    emoji_dict = {
        "KICK": "👢",
        "BAN": "❌",
        "UNBAN": "✅",
        "MUTE": "🔇",
        "WARN": "⚠️",
        "UNMUTE": "🔈",
        "LIFTWARN": "⚠️",
        "CLEM": "👎"
    }
    return emoji_dict[type]


class UserInfo(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.start_time = datetime.now()

    @app_commands.command(description="Get info of another user or yourself.")
    @app_commands.guilds(cfg.guild_id)
    @app_commands.describe(user="User to get info of")
    @whisper
    @transform_context
    async def userinfo(self, ctx: ChromeyContext, user: discord.Member = None) -> None:
        """Gets info of another user or yourself."""
        await self.handle_userinfo(ctx, user)

    async def handle_userinfo(self, ctx: ChromeyContext, user: Union[int, discord.Member]):
        is_mod = gatekeeper.has(ctx.guild, ctx.author, 2)
        if user is None:
            user = ctx.author
        elif isinstance(user, str) or isinstance(user, int):
            user = await user_resolver(ctx, user)

        # is the invokee in the guild?
        if isinstance(user, discord.User) and not is_mod:
            raise commands.BadArgument(
                "You do not have permission to use this command.")

        # non-mods are only allowed to request their own userinfo
        if not is_mod and user.id != ctx.author.id:
            raise commands.BadArgument(
                "You do not have permission to use this command.")

        # prepare list of roles and join date
        roles = ""
        if isinstance(user, discord.Member) and user.joined_at is not None:
            reversed_roles = user.roles
            reversed_roles.reverse()

            for role in reversed_roles[:-1]:
                roles += role.mention + " "
            joined = f"{format_dt(user.joined_at, style='F')} ({format_dt(user.joined_at, style='R')})"
        else:
            roles = "No roles."
            joined = f"User not in {ctx.guild}"

        embed = discord.Embed(title=f"User Information", color=user.color)
        embed.set_author(name=user)
        embed.set_thumbnail(url=user.display_avatar)
        embed.add_field(name="Username",
                        value=f'{user} ({user.mention})', inline=True)
        embed.add_field(
            name="Roles", value=roles[:1024] if roles else "None", inline=False)
        embed.add_field(
            name="Join date", value=joined, inline=True)
        embed.add_field(name="Account creation date",
                        value=f"{format_dt(user.created_at, style='F')} ({format_dt(user.created_at, style='R')})", inline=True)
        await ctx.respond(embed=embed, ephemeral=ctx.whisper)

    @app_commands.command(description="Show your or another user's cases")
    @app_commands.guilds(cfg.guild_id)
    @app_commands.describe(user="Member to show cases of")
    @whisper
    @transform_context
    async def cases(self, ctx: ChromeyContext, user: discord.Member = None):
        """Show list of cases of a user (mod only)"""

        # if an invokee is not provided in command, call command on the invoker
        if user is None:
            user = ctx.author
        elif isinstance(user, str) or isinstance(user, int):
            user = await user_resolver(ctx, user)

        # users can only invoke on themselves if they aren't mods
        if not gatekeeper.has(ctx.guild, ctx.author, 2) and user.id != ctx.author.id:
            raise PermissionsFailure(
                f"You don't have permissions to check others' cases.")

        # fetch user's cases from our database
        results = user_service.get_cases(user.id)
        if len(results.cases) == 0:
            return await ctx.send_warning(f'{user.mention} has no cases.', delete_after=5)

        # filter out unmute cases because they are irrelevant
        cases = [case for case in results.cases if case._type != "UNMUTE"]
        # reverse so newest cases are first
        cases.reverse()

        ctx.case_user = user

        menu = Menu(ctx, cases, per_page=10,
                    page_formatter=format_cases_page, whisper=ctx.whisper)
        await menu.start()


async def setup(bot):
    await bot.add_cog(UserInfo(bot))
