from apscheduler.jobstores.base import ConflictingIdError
import discord
from discord import app_commands
from discord.ext import commands
from discord.utils import escape_markdown, escape_mentions

import humanize
import pytimeparse
from datetime import datetime, timedelta, timezone
from data.model.case import Case
from data.services.guild_service import guild_service
from data.services.user_service import user_service
from utils import cfg, ChromeyContext, transform_context
from utils.mod.mod_logs import (prepare_editreason_log, prepare_liftwarn_log, prepare_mute_log,
                                prepare_unban_log, prepare_unmute_log)
from utils.mod.modactions_helpers import (
    add_ban_case, add_kick_case, notify_user, submit_mod_log)
from utils.mod.global_modactions import ban, warn
from utils.framework import PermissionsFailure, mod_and_up, nerds_and_up
from utils.framework.transformers import (
    mods_and_above_external_resolver, mods_and_above_member_resolver, user_resolver)
from typing import List


async def _liftwarn_autocomplete(interaction: discord.Interaction, current: str) -> List[app_commands.Choice[str]]:
    user = interaction.namespace.user
    if user is None:
        return []
    cases: list = [case for case in user_service.get_cases(user.id).cases if case._type == "WARN" and not case.lifted]
    cases.sort(key=lambda x: x._id, reverse=True)
    return [app_commands.Choice(name=f"{case._id} - {case.reason}"[:100], value=str(case._id)) for case in cases if (not current or str(case._id).startswith(str(current)))][:25]


class ModActions(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(description="Warn a user")
    @app_commands.guilds(cfg.guild_id)
    @app_commands.describe(user="User to warn", reason="Reason for warn")
    @mod_and_up()
    @transform_context
    async def warn(self, ctx: ChromeyContext, user: discord.Member, reason: str):
        """Warns a user (mod only)

        Example usage
        --------------
        /warn user:<user> reason:<reason>

        Parameters
        ----------
        user : discord.Member
            "The member to warn"
        reason : str, optional
            "Reason for warning, by default 'No reason.'"

        """
        user = await mods_and_above_external_resolver(ctx, user)

        await warn(ctx, user, reason)

    @app_commands.command(description="Kick a user")
    @app_commands.guilds(cfg.guild_id)
    @app_commands.describe(member="User to kick", reason="Reason for kick")
    @mod_and_up()
    @transform_context
    async def kick(self, ctx: ChromeyContext, member: discord.Member, reason: str) -> None:
        """Kicks a user (mod only)

        Example usage
        --------------
        /kick member:<member> reason:<reason>

        Parameters
        ----------
        user : discord.Member
            "User to kick"
        reason : str, optional
            "Reason for kick, by default 'No reason.'"

        """

        member = await mods_and_above_member_resolver(ctx, member)

        reason = escape_markdown(reason)
        reason = escape_mentions(reason)

        db_guild = guild_service.get_guild()

        log = await add_kick_case(ctx, member, reason, db_guild)
        await notify_user(member, f"You were kicked from {ctx.guild.name}", log)

        await member.kick(reason=reason)

        await ctx.respond_or_edit(embed=log)
        await submit_mod_log(ctx, db_guild, member, log)

    @app_commands.command(description="Mute a user")
    @app_commands.guilds(cfg.guild_id)
    @app_commands.describe(member="User to mute", duration="Duration for mute", reason="Reason for mute")
    @nerds_and_up()
    @transform_context
    async def mute(self, ctx: ChromeyContext, member: discord.Member, duration: str, reason: str = "No reason.") -> None:
        """Mutes a user (nerd and up only)

        Example usage
        --------------
        /mute member:<member> dur:<duration> reason:<reason>

        Parameters
        ----------
        user : discord.Member
            "Member to mute"
        dur : str
            "Duration of mute (i.e 1h, 10m, 1d)"
        reason : str, optional
            "Reason for mute, by default 'No reason.'"

        """
        await ctx.defer()
        member: discord.Member = await mods_and_above_member_resolver(ctx, member)

        reason = escape_markdown(reason)
        reason = escape_mentions(reason)

        now = datetime.now(tz=timezone.utc)
        delta = pytimeparse.parse(duration)

        if delta is None:
            raise commands.BadArgument("Please input a valid duration!")

        if member.is_timed_out():
            raise commands.BadArgument("This user is already muted.")

        time = now + timedelta(seconds=delta)
        if time > now + timedelta(days=14):
            raise commands.BadArgument("Mutes can't be longer than 14 days!")

        db_guild = guild_service.get_guild()
        case = Case(
            _id=db_guild.case_id,
            _type="MUTE",
            date=now,
            mod_id=ctx.author.id,
            mod_tag=str(ctx.author),
            reason=reason,
        )

        case.until = time
        case.punishment = humanize.naturaldelta(
            time - now, minimum_unit="seconds")

        try:
            await member.timeout(time, reason=reason)
            ctx.tasks.schedule_untimeout(member.id, time)
        except ConflictingIdError:
            raise commands.BadArgument(
                "The database thinks this user is already muted.")

        guild_service.inc_caseid()
        user_service.add_case(member.id, case)

        log = prepare_mute_log(ctx.author, member, case)
        await ctx.respond_or_edit(embed=log)

        log.remove_author()
        log.set_thumbnail(url=member.display_avatar)

        await notify_user(member, f"You have been muted in {ctx.guild.name}", log)
        await submit_mod_log(ctx, db_guild, member, log)

    @app_commands.command(description="Unmute a user")
    @app_commands.guilds(cfg.guild_id)
    @app_commands.describe(member="User to unmute", reason="Reason for unmute")
    @nerds_and_up()
    @transform_context
    async def unmute(self, ctx: ChromeyContext, member: discord.Member, reason: str) -> None:
        """Unmutes a user (nerd and up only)

        Example usage
        --------------
        /unmute member:<member> reason:<reason>

        Parameters
        ----------
        user : discord.Member
            "Member to unmute"
        reason : str, optional
            "Reason for unmute, by default 'No reason.'"

        """

        member = await mods_and_above_member_resolver(ctx, member)

        db_guild = guild_service.get_guild()

        if not member.is_timed_out():
            raise commands.BadArgument("This user is not muted.")

        await member.edit(timed_out_until=None)

        try:
            ctx.tasks.cancel_unmute(member.id)
        except Exception:
            pass

        case = Case(
            _id=db_guild.case_id,
            _type="UNMUTE",
            mod_id=ctx.author.id,
            mod_tag=str(ctx.author),
            reason=reason,
        )
        guild_service.inc_caseid()
        user_service.add_case(member.id, case)

        log = prepare_unmute_log(ctx.author, member, case)

        await ctx.respond_or_edit(embed=log)

        await notify_user(member, f"You have been unmuted in {ctx.guild.name}", log)
        await submit_mod_log(ctx, db_guild, member, log)

    @app_commands.command(description="Soft ban a user")
    @app_commands.guilds(cfg.guild_id)
    @app_commands.describe(user="User to ban")
    @mod_and_up()
    @transform_context
    async def scam(self, ctx: ChromeyContext, user: discord.Member):
        user = await mods_and_above_external_resolver(ctx, user)

        await ban(ctx, user, reason="Account hacked", extra_text="We detected that your account was hacked as it posted a scam text in our server. We have banned and unbanned you to delete all of your scam messages. Please secure your account, then you can rejon using https://discord.gg/chromeos.")
        await ctx.guild.unban(discord.Object(id=user.id))
        ctx.bot.ban_cache.unban(user.id)
        await ctx.send_success("User has been banned and unbanned.")

    @app_commands.command(description="Ban a user")
    @app_commands.guilds(cfg.guild_id)
    @app_commands.describe(user="User to ban", reason="Reason for ban")
    @mod_and_up()
    @transform_context
    async def ban(self, ctx: ChromeyContext, user: discord.Member, reason: str):
        """Bans a user (mod only)

        Example usage
        --------------
        /ban user:<user> reason:<reason>

        Parameters
        ----------
        user : discord.Member
            "The user to be banned, doesn't have to be part of the guild"
        reason : str, optional
            "Reason for ban, by default 'No reason.'"

        """

        user = await mods_and_above_external_resolver(ctx, user)

        reason = escape_markdown(reason)
        reason = escape_mentions(reason)
        db_guild = guild_service.get_guild()

        member_is_external = isinstance(user, discord.User)

        # if the ID given is of a user who isn't in the guild, try to fetch the profile
        if member_is_external:
            if self.bot.ban_cache.is_banned(user.id):
                raise commands.BadArgument("That user is already banned!")

        self.bot.ban_cache.ban(user.id)
        log = await add_ban_case(ctx, user, reason, db_guild)

        if not member_is_external:
            await notify_user(user, f"You have been banned from {ctx.guild.name}", log)
            await user.ban(reason=reason)
        else:
            # hackban for user not currently in guild
            await ctx.guild.ban(discord.Object(id=user.id))

        await ctx.respond_or_edit(embed=log)
        await submit_mod_log(ctx, db_guild, user, log)

    @app_commands.command(description="Unban a user")
    @app_commands.guilds(cfg.guild_id)
    @app_commands.describe(user="User to unban", reason="Reason for unban")
    @mod_and_up()
    @transform_context
    async def unban(self, ctx: ChromeyContext, user: discord.Member, reason: str) -> None:
        """Unbans a user (must use ID) (mod only)

        Example usage
        --------------
        /unban user:<userid> reason:<reason>

        Parameters
        ----------
        user : discord.Member
            "ID of the user to unban"
        reason : str, optional
            "Reason for unban, by default 'No reason.'"

        """

        user = await user_resolver(ctx, user)
        if ctx.guild.get_member(user.id) is not None:
            raise commands.BadArgument(
                "You can't unban someone already in the server!")

        reason = escape_markdown(reason)
        reason = escape_mentions(reason)

        if not self.bot.ban_cache.is_banned(user.id):
            raise commands.BadArgument("That user isn't banned!")

        try:
            await ctx.guild.unban(discord.Object(id=user.id), reason=reason)
        except discord.NotFound:
            raise commands.BadArgument(f"{user} is not banned.")

        self.bot.ban_cache.unban(user.id)

        db_guild = guild_service.get_guild()
        case = Case(
            _id=db_guild.case_id,
            _type="UNBAN",
            mod_id=ctx.author.id,
            mod_tag=str(ctx.author),
            reason=reason,
        )
        guild_service.inc_caseid()
        user_service.add_case(user.id, case)

        log = prepare_unban_log(ctx.author, user, case)
        await ctx.respond_or_edit(embed=log)

        await submit_mod_log(ctx, db_guild, user, log)

    @app_commands.command(description="Purge channel messages")
    @app_commands.guilds(cfg.guild_id)
    @app_commands.describe(limit="Number of messages to remove")
    @mod_and_up()
    @transform_context
    async def purge(self, ctx: ChromeyContext, limit: app_commands.Range[int, 1, 100]) -> None:
        """Purges messages from current channel (mod only)

        Example usage
        --------------
        /purge limit:<number of messages>

        Parameters
        ----------
        limit : int, optional
            "Number of messages to purge, must be > 0, by default 0 for error handling"

        """

        if limit <= 0:
            raise commands.BadArgument(
                "Number of messages to purge must be greater than 0")
        elif limit >= 100:
            limit = 100

        msgs = [msg async for msg in ctx.channel.history(limit=limit)]

        await ctx.channel.purge(limit=limit)
        await ctx.respond_or_edit(f'Purged {len(msgs)} messages.', delete_after=10)

    @app_commands.command(description="Lift a warn")
    @app_commands.guilds(cfg.guild_id)
    @app_commands.describe(user="User to lift warn of", case_id="Case ID to lift", reason="Reason for lifting warn")
    @mod_and_up()
    @transform_context
    async def liftwarn(self, ctx: ChromeyContext, user: discord.Member, case_id: str, reason: str) -> None:
        """Marks a warn as lifted. (mod only)

        Example usage
        --------------
        /liftwarn user:<user> case_id:<case ID> reason:<reason>

        Parameters
        ----------
        user : discord.Member
            "User to remove warn from"
        case_id : int
            "The ID of the case for which we want to remove points"
        reason : str, optional
            "Reason for lifting warn, by default 'No reason.'"

        """

        user = await mods_and_above_external_resolver(ctx, user)

        # retrieve user's case with given ID
        cases = user_service.get_cases(user.id)
        case = cases.cases.filter(_id=case_id).first()

        reason = escape_markdown(reason)
        reason = escape_mentions(reason)

        # sanity checks
        if case is None:
            raise commands.BadArgument(
                message=f"{user} has no case with ID {case_id}")
        elif case._type != "WARN":
            raise commands.BadArgument(
                message=f"{user}'s case with ID {case_id} is not a warn case.")
        elif case.lifted:
            raise commands.BadArgument(
                message=f"Case with ID {case_id} already lifted.")

        # passed sanity checks, so update the case in DB
        case.lifted = True
        case.lifted_reason = reason
        case.lifted_by_tag = str(ctx.author)
        case.lifted_by_id = ctx.author.id
        case.lifted_date = datetime.now()
        cases.save()

        # prepare log embed, send to #public-mod-logs, user, channel where invoked
        log = prepare_liftwarn_log(ctx.author, user, case)
        await notify_user(user, f"Your warn has been lifted in {ctx.guild}.", log)

        await ctx.respond_or_edit(embed=log)
        await submit_mod_log(ctx, guild_service.get_guild(), user, log)

    @liftwarn.autocomplete("case_id")
    async def liftwarn_case_autocomplete(self, interaction: discord.Interaction, current: str):
        return await _liftwarn_autocomplete(interaction, current)

    @app_commands.command(description="Edit case reason")
    @app_commands.guilds(cfg.guild_id)
    @app_commands.describe(user="User to edit case of", case_id="Case ID to edit", new_reason="New reason")
    @mod_and_up()
    @transform_context
    async def editreason(self, ctx: ChromeyContext, user: discord.Member, case_id: str, new_reason: str) -> None:
        """Edits a case's reason and the embed in #public-mod-logs. (mod only)

        Example usage
        --------------
        /editreason user:<user> case_id:<case ID> reason:<reason>

        Parameters
        ----------
        user : discord.Member
            "User to edit case of"
        case_id : int
            "The ID of the case for which we want to edit reason"
        new_reason : str
            "New reason"

        """

        user = await mods_and_above_external_resolver(ctx, user)

        # retrieve user's case with given ID
        cases = user_service.get_cases(user.id)
        case = cases.cases.filter(_id=case_id).first()

        new_reason = escape_markdown(new_reason)
        new_reason = escape_mentions(new_reason)

        # sanity checks
        if case is None:
            raise commands.BadArgument(
                message=f"{user} has no case with ID {case_id}")

        old_reason = case.reason
        case.reason = new_reason
        case.date = datetime.now()
        cases.save()

        log = prepare_editreason_log(ctx.author, user, case, old_reason)

        await notify_user(user, f"Your case was updated in {ctx.guild.name}.", log)

        modlogs_chan = ctx.guild.get_channel(cfg.channels.modlogs)

        found = False
        async for message in modlogs_chan.history(limit=200):
            if message.author.id != ctx.me.id:
                continue
            if len(message.embeds) == 0:
                continue
            embed = message.embeds[0]

            if embed.footer.text is None:
                continue
            if len(embed.footer.text.split(" ")) < 2:
                continue

            if f"#{case_id}" == embed.footer.text.split(" ")[1]:
                for i, field in enumerate(embed.fields):
                    if field.name == "Reason":
                        embed.set_field_at(
                            i, name="Reason", value=new_reason)
                        await message.edit(embed=embed)
                        found = True
        if found:
            await ctx.respond_or_edit(f"We updated the case and edited the embed in {modlogs_chan.mention}.", embed=log, delete_after=10)
        else:
            await ctx.respond_or_edit(f"We updated the case but weren't able to find a corresponding message in {modlogs_chan.mention}!", embed=log, delete_after=10)
            log.remove_author()
            log.set_thumbnail(url=user.display_avatar)
            await modlogs_chan.send(embed=log)

    @editreason.autocomplete("case_id")
    async def editreason_case_autocomplete(self, interaction: discord.Interaction, current: str):
        return await _liftwarn_autocomplete(interaction, current)


async def setup(bot):
    await bot.add_cog(ModActions(bot))
