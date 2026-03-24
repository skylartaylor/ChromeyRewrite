import functools

import discord
from discord import app_commands, Interaction
from utils.context import ChromeyContext
from .permissions import gatekeeper
from utils.config import cfg


class PermissionsFailure(discord.app_commands.AppCommandError):
    def __init__(self, message):
        super().__init__(message)


def whisper(func: discord.app_commands.Command):
    """If the user is not a moderator and the invoked channel is not #offtopic, send the response ephemerally"""
    @functools.wraps(func)
    async def decorator(self, ctx: ChromeyContext, *args, **kwargs):
        if not gatekeeper.has(ctx.guild, ctx.author, 2) and ctx.channel.id != cfg.channels.offtopic:
            ctx.whisper = True
        else:
            ctx.whisper = False
        await func(self, ctx, *args, **kwargs)
    return decorator


def whisper_in_general(func: discord.app_commands.Command):
    """If the user is not a moderator and the invoked channel is #general, send the response ephemerally"""
    @functools.wraps(func)
    async def decorator(self, ctx: ChromeyContext, *args, **kwargs):
        if not gatekeeper.has(ctx.guild, ctx.author, 2) and ctx.channel.id == cfg.channels.general:
            ctx.whisper = True
        else:
            ctx.whisper = False
        await func(self, ctx, *args, **kwargs)
    return decorator


def always_whisper(func: discord.app_commands.Command):
    """Always respond ephemerally"""
    @functools.wraps(func)
    async def decorator(self, ctx: ChromeyContext, *args, **kwargs):
        ctx.whisper = True
        await func(self, ctx, *args, **kwargs)
    return decorator


def nerds_and_up():
    """If the user is not at least a Nerd, deny command access"""
    async def predicate(interaction: Interaction):
        if not gatekeeper.has(interaction.guild, interaction.user, 1):
            raise PermissionsFailure("You do not have permission to use this command.")
        return True
    return app_commands.check(predicate)


def mod_and_up():
    """If the user is not at least a Moderator, deny command access"""
    async def predicate(interaction: Interaction):
        if not gatekeeper.has(interaction.guild, interaction.user, 2):
            raise PermissionsFailure("You do not have permission to use this command.")
        return True
    return app_commands.check(predicate)


def admin_and_up():
    """If the user is not at least an Administrator, deny command access"""
    async def predicate(interaction: Interaction):
        if not gatekeeper.has(interaction.guild, interaction.user, 3):
            raise PermissionsFailure("You do not have permission to use this command.")
        return True
    return app_commands.check(predicate)


def guild_owner_and_up():
    """If the user is not the guild owner, deny command access"""
    async def predicate(interaction: Interaction):
        if not gatekeeper.has(interaction.guild, interaction.user, 4):
            raise PermissionsFailure("You do not have permission to use this command.")
        return True
    return app_commands.check(predicate)


def bot_owner_and_up():
    """If the user is not the bot owner, deny command access"""
    async def predicate(interaction: Interaction):
        if not gatekeeper.has(interaction.guild, interaction.user, 5):
            raise PermissionsFailure("You do not have permission to use this command.")
        return True
    return app_commands.check(predicate)


def ensure_invokee_role_lower_than_bot():
    """If the invokee's role is higher than the bot's, deny command access"""
    async def predicate(interaction: Interaction):
        if interaction.guild.me.top_role < interaction.user.top_role:
            raise PermissionsFailure("Your top role is higher than mine. I can't change your nickname :(")
        return True
    return app_commands.check(predicate)
