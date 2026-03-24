import asyncio
import os
import random
from datetime import datetime, timedelta

import discord
from apscheduler.executors.pool import ThreadPoolExecutor
from apscheduler.jobstores.mongodb import MongoDBJobStore
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from data.model import Case
from data.services import guild_service, user_service

from pytz import utc
from utils.config import cfg

executors = {
    'default': ThreadPoolExecutor(20)
}

job_defaults = {}

BOT_GLOBAL = None


class Tasks:
    """Job scheduler for unmute, using APScheduler"""

    def __init__(self, bot: discord.Client):
        global BOT_GLOBAL
        BOT_GLOBAL = bot

        if os.environ.get("DB_CONNECTION_STRING") is None:
            jobstores = {
                'default': MongoDBJobStore(database="chromey", collection="jobs", host=os.environ.get("DB_HOST"), port=int(os.environ.get("DB_PORT"))),
            }
        else:
            jobstores = {
                'default': MongoDBJobStore(database="chromey", collection="jobs", host=os.environ.get("DB_CONNECTION_STRING")),
            }

        self.tasks = AsyncIOScheduler(
            jobstores=jobstores, executors=executors, job_defaults=job_defaults, timezone=utc)
        self.tasks.start()

    def schedule_untimeout(self, _id: int, date: datetime) -> None:
        self.tasks.add_job(untimeout_callback, 'date', id=str(
            _id), next_run_time=date, args=[_id], misfire_grace_time=3600)

    def schedule_untimeout_role(self, _id: int, date: datetime) -> None:
        """Schedule removal of the timeout ROLE (not Discord API timeout).
        Uses a different job ID scheme to avoid conflicts with mute timeout jobs.
        """
        self.tasks.add_job(untimeout_role_callback, 'date', id=str(
            _id) + "_role", next_run_time=date, args=[_id], misfire_grace_time=3600)

    def schedule_remove_bday(self, _id: int, date: datetime) -> None:
        self.tasks.add_job(remove_bday_callback, 'date', id=str(
            _id + 1), next_run_time=date, args=[_id], misfire_grace_time=3600)

    def cancel_unmute(self, _id: int) -> None:
        self.tasks.remove_job(str(_id), 'default')

    def cancel_untimeout_role(self, _id: int) -> None:
        self.tasks.remove_job(str(_id) + "_role", 'default')

    def cancel_unbirthday(self, _id: int) -> None:
        self.tasks.remove_job(str(_id + 1), 'default')

    def schedule_end_giveaway(self, channel_id: int, message_id: int, date: datetime, winners: int) -> None:
        self.tasks.add_job(end_giveaway_callback, 'date', id=str(
            message_id + 2), next_run_time=date, args=[channel_id, message_id, winners], misfire_grace_time=3600)

    def schedule_reminder(self, _id: int, reminder: str, date: datetime) -> None:
        self.tasks.add_job(reminder_callback, 'date', id=str(
            _id + random.randint(5, 100000)), next_run_time=date, args=[_id, reminder], misfire_grace_time=3600)

    def schedule_unrules(self, _id: int, date: datetime) -> None:
        """Schedule removal of the rules role from a user."""
        self.tasks.add_job(unrules_callback, 'date', id=str(
            _id + 3), next_run_time=date, args=[_id], misfire_grace_time=3600)


def untimeout_callback(_id: int) -> None:
    asyncio.get_event_loop().create_task(remove_timeout(_id))


async def remove_timeout(_id: int) -> None:
    """Remove the Discord API timeout from a user"""
    db_guild = guild_service.get_guild()
    case = Case(
        _id=db_guild.case_id,
        _type="UNMUTE",
        mod_id=BOT_GLOBAL.user.id,
        mod_tag=str(BOT_GLOBAL.user),
        reason="Temporary mute expired.",
    )
    guild_service.inc_caseid()
    user_service.add_case(_id, case)

    guild = BOT_GLOBAL.get_guild(cfg.guild_id)
    user: discord.Member = guild.get_member(_id)
    if user is None:
        return

    await user.edit(timed_out_until=None)

    from utils.mod.mod_logs import prepare_unmute_log
    log = prepare_unmute_log(BOT_GLOBAL.user, user, case)
    log.remove_author()
    log.set_thumbnail(url=user.display_avatar)

    public_chan = guild.get_channel(cfg.channels.public_logs)

    dmed = True
    try:
        await user.send(embed=log)
    except Exception:
        dmed = False

    await public_chan.send(user.mention if not dmed else "", embed=log)


def untimeout_role_callback(_id: int) -> None:
    """Callback for removing timeout ROLE (baby jail fix)"""
    asyncio.get_event_loop().create_task(remove_timeout_role(_id))


async def remove_timeout_role(_id: int) -> None:
    """Remove the timeout role from a user — fixes the 'baby jail never releases' bug"""
    guild = BOT_GLOBAL.get_guild(cfg.guild_id)
    if guild is None:
        return

    timeout_role = guild.get_role(cfg.roles.timeout)
    if timeout_role is None:
        return

    user = guild.get_member(_id)
    if user is None:
        return

    await user.remove_roles(timeout_role)


def unrules_callback(_id: int) -> None:
    asyncio.get_event_loop().create_task(remove_rules(_id))


async def remove_rules(_id: int) -> None:
    """Remove the rules role from a user."""
    guild = BOT_GLOBAL.get_guild(cfg.guild_id)
    if guild is None:
        return

    member = guild.get_member(_id)
    if member is None:
        return

    rules_role = guild.get_role(cfg.roles.rules)
    if rules_role is None:
        return

    embed = discord.Embed(title="Timeout finished.", color=discord.Color(value=0x37b83b),
                          description='Removed your timeout role. Please behave, or we will have to take further action.')
    try:
        await member.send(embed=embed)
        await member.remove_roles(rules_role)
    except discord.Forbidden:
        channel = guild.get_channel(cfg.channels.offtopic)
        await channel.send(f'{member.mention} I tried to DM this to you, but your DMs are closed!', embed=embed)
        await member.remove_roles(rules_role)


def reminder_callback(id: int, reminder: str):
    asyncio.get_event_loop().create_task(remind(id, reminder))


async def remind(_id, reminder):
    guild = BOT_GLOBAL.get_guild(cfg.guild_id)
    if guild is None:
        return
    member = guild.get_member(_id)
    if member is None:
        return
    embed = discord.Embed(
        title="Reminder!", description=f"*You wanted me to remind you something... What was it... Oh right*:\n\n{reminder}", color=discord.Color.random())
    try:
        await member.send(embed=embed)
    except Exception:
        channel = guild.get_channel(cfg.channels.offtopic)
        await channel.send(member.mention, embed=embed)


def remove_bday_callback(_id: int) -> None:
    asyncio.get_event_loop().create_task(remove_bday(_id))


async def remove_bday(_id: int) -> None:
    guild = BOT_GLOBAL.get_guild(cfg.guild_id)
    if guild is None:
        return
    bday_role = cfg.roles.birthday
    bday_role = guild.get_role(bday_role)
    if bday_role is None:
        return
    user = guild.get_member(_id)
    if user is not None:
        await user.remove_roles(bday_role)


def end_giveaway_callback(channel_id: int, message_id: int, winners: int) -> None:
    asyncio.get_event_loop().create_task(end_giveaway(channel_id, message_id, winners))


async def end_giveaway(channel_id: int, message_id: int, winners: int) -> None:
    guild = BOT_GLOBAL.get_guild(cfg.guild_id)
    channel = guild.get_channel(channel_id)
    if channel is None:
        return
    try:
        message = await channel.fetch_message(message_id)
    except Exception:
        return

    embed = message.embeds[0]
    embed.set_footer(text="Ended")
    embed.set_field_at(0, name="Time remaining", value="This giveaway has ended.")
    embed.timestamp = datetime.now()
    embed.color = discord.Color.default()

    reaction = message.reactions[0]
    reacted_ids = [user.id async for user in reaction.users()]
    reacted_ids.remove(BOT_GLOBAL.user.id)

    if len(reacted_ids) < winners:
        winners = len(reacted_ids)

    rand_ids = random.sample(reacted_ids, winners)
    winner_ids = []
    mentions = []
    tries = 0
    for user_id in rand_ids:
        tries += 1
        member = guild.get_member(user_id)
        while member is None or member.mention in mentions:
            tries += 1
            if tries > winners + 20:
                member = None
                break
            member = guild.get_member(random.choice(reacted_ids))
        if member is not None:
            mentions.append(member.mention)
            winner_ids.append(member.id)

    g = guild_service.get_giveaway(_id=message.id)
    g.entries = reacted_ids
    g.is_ended = True
    g.previous_winners = winner_ids
    g.save()

    await message.edit(embed=embed)
    await message.clear_reactions()

    if not mentions:
        await channel.send(f"No winner was selected for the giveaway of **{g.name}** because nobody entered.")
        return

    if winners == 1:
        await channel.send(f"Congratulations {mentions[0]}! You won the giveaway of **{g.name}**! Please DM or contact <@{g.sponsor}> to collect.")
    else:
        await channel.send(f"Congratulations {', '.join(mentions)}! You won the giveaway of **{g.name}**! Please DM or contact <@{g.sponsor}> to collect.")
