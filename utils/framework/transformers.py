from typing import Union

import discord
import pytimeparse
from discord import AppCommandOptionType, app_commands
from utils.framework.checks import PermissionsFailure


class Duration(app_commands.Transformer):
    async def transform(self, _: discord.Interaction, value: str):
        try:
            value = pytimeparse.parse(value)
        except ValueError:
            raise app_commands.TransformerError(f"Could not parse {value} as a duration.")
        return value


class ModsAndAboveMember(app_commands.Transformer):
    type: AppCommandOptionType = AppCommandOptionType.user

    async def transform(self, interaction: discord.Interaction, value: str) -> discord.Member:
        await check_invokee(interaction, value)
        return value


class ModsAndAboveMemberOrUser(app_commands.Transformer):
    type: AppCommandOptionType = AppCommandOptionType.user

    async def transform(self, interaction: discord.Interaction, value: str) -> Union[discord.Member, discord.User]:
        await check_invokee(interaction, value)
        return value


class UserOnly(app_commands.Transformer):
    type: AppCommandOptionType = AppCommandOptionType.user

    async def transform(self, interaction: discord.Interaction, value: str) -> discord.User:
        if isinstance(value, discord.Member):
            raise PermissionsFailure("You can't call this command on guild members!")
        return value


async def check_invokee(interaction: discord.Interaction, user: discord.Member):
    if isinstance(user, discord.Member):
        if user.id == interaction.user.id:
            raise PermissionsFailure("You can't call that on yourself.")
        if user.id == interaction.client.user.id:
            raise PermissionsFailure("You can't call that on me :(")
        if user:
            if user.top_role >= interaction.user.top_role:
                raise PermissionsFailure(
                    message=f"{user.mention}'s top role is the same or higher than yours!")


# Legacy resolver functions for imperative use in hybrid/prefix commands.
# These mirror the old utils/permissions/converters.py API.

async def _check_invokee_ctx(ctx, user):
    """check_invokee variant that takes a Context instead of Interaction."""
    if isinstance(user, discord.Member):
        if user.id == ctx.author.id:
            raise PermissionsFailure("You can't call that on yourself.")
        if user.id == ctx.bot.user.id:
            raise PermissionsFailure("You can't call that on me :(")
        if user:
            if user.top_role >= ctx.author.top_role:
                raise PermissionsFailure(
                    message=f"{user.mention}'s top role is the same or higher than yours!")


async def mods_and_above_member_resolver(ctx, argument):
    if not isinstance(argument, discord.Member):
        from discord.ext.commands.errors import BadArgument
        raise BadArgument("User must be in the guild.")
    await _check_invokee_ctx(ctx, argument)
    return argument


async def mods_and_above_external_resolver(ctx, argument):
    if isinstance(argument, (discord.Member, discord.User)):
        user = argument
    else:
        try:
            argument = int(argument)
            user = await ctx.bot.fetch_user(argument)
        except discord.NotFound:
            raise PermissionsFailure(f"Couldn't find user with ID {argument}")
        except Exception:
            raise PermissionsFailure("Could not parse argument \"user\".")
    await _check_invokee_ctx(ctx, user)
    return user


async def user_resolver(ctx, argument):
    if isinstance(argument, discord.User):
        return argument
    try:
        argument = int(argument)
        user = await ctx.bot.fetch_user(argument)
    except discord.NotFound:
        raise PermissionsFailure(f"Couldn't find user with ID {argument}")
    except Exception:
        raise PermissionsFailure("Could not parse argument \"user\".")
    return user


class ImageAttachment(app_commands.Transformer):
    type: AppCommandOptionType = AppCommandOptionType.attachment

    async def transform(self, interaction: discord.Interaction, value: discord.Attachment) -> discord.Attachment:
        if value is None:
            return
        _type = value.content_type
        if _type not in ["image/png", "image/jpeg", "image/gif", "image/webp"]:
            raise app_commands.TransformerError("Attached file was not an image.")
        return value
