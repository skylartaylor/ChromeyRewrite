"""Expected behaviors extracted from old py-cord bot (commit 3f74b60).
Each constant documents the old bot's exact behavior for conformance testing.

Permission levels (from utils/permissions/permissions.py):
    0 = Everyone
    1 = Nerds and up (role_nerds)
    2 = Moderators and up (role_moderator)
    3 = Administrators and up (role_administrator)
    4 = Guild owner
    5 = Bot owner
"""

# =============================================================================
# MODACTIONS (cogs/commands/mod/modactions.py + helpers)
# =============================================================================

# --- /warn command ---
# modactions.py:34 uses @mod_and_up() which checks permissions.has(level=2)
WARN_PERMISSION_LEVEL = 2  # mod_and_up, from modactions.py:34
# modactions.py:51 calls mods_and_above_external_resolver (rejects mods+ targets)
# modactions.py:53 delegates to utils/mod/global_modactions.py:warn()
# global_modactions.py:155-156: reason is escape_markdown'd
# global_modactions.py:158-165: creates Case(_type="WARN", punishment="WARN")
# global_modactions.py:167-170: calls guild_service.inc_caseid(), user_service.add_case()
WARN_CASE_TYPE = "WARN"
WARN_CASE_PUNISHMENT = "WARN"
# global_modactions.py:176: calls prepare_warn_log()
# mod_logs.py:16-24: embed title="Member Warned", color=discord.Color.orange()
# discord.Color.orange() = 0xe67e22
WARN_EMBED_TITLE = "Member Warned"
WARN_EMBED_COLOR = 0xe67e22  # discord.Color.orange(), from mod_logs.py:18
WARN_EMBED_FIELDS = ["Member", "Mod", "Reason"]  # from mod_logs.py:19-21
WARN_EMBED_FOOTER_FORMAT = "Case #{case_id} | {user_id}"  # from mod_logs.py:22
# global_modactions.py:179: calls notify_user_warn()
# modactions_helpers.py:83-92: sends DM "You were warned in {guild_name}." with embed
# If DM fails, falls back to channel_offtopic with mention
WARN_DM_SENT = True  # from global_modactions.py:179 -> modactions_helpers.py:83
WARN_DM_TEXT = "You were warned in {guild_name}."  # from modactions_helpers.py:86
WARN_DM_FALLBACK_TEXT = "{user_mention}, I tried to DM you this but your DMs are closed!\nYou were warned in {guild_name}."  # from modactions_helpers.py:92
# global_modactions.py:184: calls submit_mod_log() to post in channel_modlogs
WARN_DB_METHODS = [
    "guild_service.get_guild",
    "guild_service.inc_caseid",
    "user_service.add_case",
    "user_service.get_user",  # global_modactions.py:173
]

# --- /kick command ---
# modactions.py:71: @mod_and_up()
KICK_PERMISSION_LEVEL = 2  # mod_and_up, from modactions.py:71
# modactions.py:89: uses mods_and_above_member_resolver (member must be in guild)
# modactions.py:91-92: reason is escape_markdown'd and escape_mentions'd
# modactions.py:94: guild_service.get_guild()
# modactions.py:96: add_kick_case() -> creates Case(_type="KICK")
KICK_CASE_TYPE = "KICK"
# modactions_helpers.py:43: calls prepare_kick_log()
# mod_logs.py:134: embed title="Member Kicked", color=discord.Color.green()
# discord.Color.green() = 0x2ecc71
KICK_EMBED_TITLE = "Member Kicked"
KICK_EMBED_COLOR = 0x2ecc71  # discord.Color.green(), from mod_logs.py:135
KICK_EMBED_FIELDS = ["Member", "Mod", "Reason"]  # from mod_logs.py:137-139
# modactions.py:97: DM sent via notify_user() with text "You were kicked from {guild_name}"
KICK_DM_SENT = True  # from modactions.py:97
KICK_DM_TEXT = "You were kicked from {guild_name}"  # from modactions.py:97
# modactions.py:99: member.kick(reason=reason) -- kicked AFTER DM and case creation
# modactions.py:101: ctx.respond(embed=log)
# modactions.py:102: submit_mod_log()
KICK_DB_METHODS = [
    "guild_service.get_guild",
    "guild_service.inc_caseid",
    "user_service.add_case",
]

# --- /mute command ---
# modactions.py:104: @nerds_and_up() -- NOTE: nerds, not mods!
MUTE_PERMISSION_LEVEL = 1  # nerds_and_up, from modactions.py:104
# modactions.py:123: ctx.defer() called first
# modactions.py:124: mods_and_above_member_resolver
# modactions.py:126-127: reason escape_markdown + escape_mentions
# modactions.py:130: duration parsed with pytimeparse
# modactions.py:132-133: if delta is None -> "Please input a valid duration!"
MUTE_ERROR_BAD_DURATION = "Please input a valid duration!"  # from modactions.py:133
# modactions.py:135-136: if already timed_out -> "This user is already muted."
MUTE_ERROR_ALREADY_MUTED = "This user is already muted."  # from modactions.py:136
# modactions.py:139-140: if > 14 days -> "Mutes can't be longer than 14 days!"
MUTE_ERROR_TOO_LONG = "Mutes can't be longer than 14 days!"  # from modactions.py:140
MUTE_MAX_DURATION_DAYS = 14  # from modactions.py:139
# modactions.py:143-150: creates Case(_type="MUTE"), sets case.until and case.punishment
MUTE_CASE_TYPE = "MUTE"
# modactions.py:157: member.timeout(until=time, reason=reason)
# modactions.py:158: ctx.tasks.schedule_untimeout(member.id, time)
MUTE_SCHEDULER_METHOD = "schedule_untimeout"  # from modactions.py:158
# modactions.py:159-161: ConflictingIdError -> "The database thinks this user is already muted."
MUTE_ERROR_DB_CONFLICT = "The database thinks this user is already muted."  # from modactions.py:161
# modactions.py:163-164: guild_service.inc_caseid(), user_service.add_case()
# modactions.py:166: prepare_mute_log()
# mod_logs.py:157-158: embed title="Member Muted", color=discord.Color.red()
# discord.Color.red() = 0xe74c3c
MUTE_EMBED_TITLE = "Member Muted"
MUTE_EMBED_COLOR = 0xe74c3c  # discord.Color.red(), from mod_logs.py:158
MUTE_EMBED_FIELDS = ["Member", "Mod", "Duration", "Reason"]  # from mod_logs.py:160-163
# modactions.py:172: DM sent via notify_user() "You have been muted in {guild_name}"
MUTE_DM_SENT = True  # from modactions.py:172
MUTE_DM_TEXT = "You have been muted in {guild_name}"  # from modactions.py:172
MUTE_DB_METHODS = [
    "guild_service.get_guild",
    "guild_service.inc_caseid",
    "user_service.add_case",
]

# --- /unmute command ---
# modactions.py:175: @nerds_and_up()
UNMUTE_PERMISSION_LEVEL = 1  # nerds_and_up, from modactions.py:175
# modactions.py:197-198: if not timed_out -> "This user is not muted."
UNMUTE_ERROR_NOT_MUTED = "This user is not muted."  # from modactions.py:198
# modactions.py:200: member.remove_timeout()
# modactions.py:202-204: ctx.tasks.cancel_unmute(member.id) -- errors silently caught
UNMUTE_CANCEL_METHOD = "cancel_unmute"  # from modactions.py:203
# modactions.py:207-213: creates Case(_type="UNMUTE")
UNMUTE_CASE_TYPE = "UNMUTE"
# mod_logs.py:181-182: embed title="Member Unmuted", color=discord.Color.green()
UNMUTE_EMBED_TITLE = "Member Unmuted"
UNMUTE_EMBED_COLOR = 0x2ecc71  # discord.Color.green(), from mod_logs.py:182
UNMUTE_EMBED_FIELDS = ["Member", "Mod", "Reason"]  # from mod_logs.py:184-186
# modactions.py:221: DM sent "You have been unmuted in {guild_name}"
UNMUTE_DM_SENT = True  # from modactions.py:221
UNMUTE_DM_TEXT = "You have been unmuted in {guild_name}"  # from modactions.py:221
UNMUTE_DB_METHODS = [
    "guild_service.get_guild",
    "guild_service.inc_caseid",
    "user_service.add_case",
]

# --- /ban command ---
# modactions.py:234: @mod_and_up()
BAN_PERMISSION_LEVEL = 2  # mod_and_up, from modactions.py:234
# modactions.py:252: mods_and_above_external_resolver
# modactions.py:254-255: reason escape_markdown + escape_mentions
# modactions.py:258: checks isinstance(user, discord.User) for external user
# modactions.py:263-264: if ban_cache.is_banned -> "That user is already banned!"
BAN_ERROR_ALREADY_BANNED = "That user is already banned!"  # from modactions.py:264
# modactions.py:266: ban_cache.ban(user.id) -- cached BEFORE case creation
# modactions.py:267: add_ban_case() -> Case(_type="BAN", punishment="PERMANENT")
BAN_CASE_TYPE = "BAN"
BAN_CASE_PUNISHMENT = "PERMANENT"
# mod_logs.py:88-89: embed title="Member Banned", color=discord.Color.blue()
# discord.Color.blue() = 0x3498db
BAN_EMBED_TITLE = "Member Banned"
BAN_EMBED_COLOR = 0x3498db  # discord.Color.blue(), from mod_logs.py:89
BAN_EMBED_FIELDS = ["Member", "Mod", "Reason"]  # from mod_logs.py:91-93
# modactions.py:271: DM "You have been banned from {guild_name}" (only if member is in guild)
BAN_DM_SENT = True  # from modactions.py:271 (only for non-external members)
BAN_DM_TEXT = "You have been banned from {guild_name}"  # from modactions.py:271
BAN_DM_SENT_EXTERNAL = False  # external users (discord.User) do NOT get DM'd
# modactions.py:275: user.ban(reason=reason) for guild members
# modactions.py:278: ctx.guild.ban(discord.Object(id=user.id)) for external (hackban)
BAN_DB_METHODS = [
    "guild_service.get_guild",
    "guild_service.inc_caseid",
    "user_service.add_case",
    "bot.ban_cache.ban",
]

# --- /unban command ---
# modactions.py:283: @mod_and_up()
UNBAN_PERMISSION_LEVEL = 2  # mod_and_up, from modactions.py:283
# modactions.py:301: user_resolver (different from mods_and_above)
# modactions.py:302-304: if member in guild -> "You can't unban someone already in the server!"
UNBAN_ERROR_IN_SERVER = "You can't unban someone already in the server!"  # from modactions.py:304
# modactions.py:309-310: if not ban_cache.is_banned -> "That user isn't banned!"
UNBAN_ERROR_NOT_BANNED = "That user isn't banned!"  # from modactions.py:310
# modactions.py:314-315: discord.NotFound -> "{user} is not banned."
UNBAN_ERROR_NOT_FOUND = "{user} is not banned."  # from modactions.py:315
# modactions.py:317: ban_cache.unban(user.id)
# modactions.py:319-328: creates Case(_type="UNBAN")
UNBAN_CASE_TYPE = "UNBAN"
# mod_logs.py:111-112: embed title="Member Unbanned", color=discord.Color.blurple()
# discord.Color.blurple() = 0x5865F2
UNBAN_EMBED_TITLE = "Member Unbanned"
UNBAN_EMBED_COLOR = 0x5865F2  # discord.Color.blurple(), from mod_logs.py:112
UNBAN_EMBED_FIELDS = ["Member", "Mod", "Reason"]  # from mod_logs.py:114-116
# NOTE: unban embed uses user.id for Member field, not user.mention (mod_logs.py:114)
UNBAN_EMBED_MEMBER_FORMAT = "{user} ({user_id})"  # from mod_logs.py:114, unlike others which use mention
UNBAN_DM_SENT = False  # No DM is sent for unban (no notify_user call in modactions.py:283-333)
UNBAN_DB_METHODS = [
    "guild_service.get_guild",
    "guild_service.inc_caseid",
    "user_service.add_case",
    "bot.ban_cache.unban",
]

# --- /purge command ---
# modactions.py:335: @mod_and_up()
PURGE_PERMISSION_LEVEL = 2  # mod_and_up, from modactions.py:335
# modactions.py:337: limit Option with min_value=1, max_value=100
PURGE_MIN_LIMIT = 1  # from modactions.py:337
PURGE_MAX_LIMIT = 100  # from modactions.py:337
# modactions.py:351-352: if limit <= 0 -> "Number of messages to purge must be greater than 0"
PURGE_ERROR_ZERO = "Number of messages to purge must be greater than 0"  # from modactions.py:353
# modactions.py:354-355: if limit >= 100 -> limit = 100 (clamped)
PURGE_CLAMP_AT = 100  # from modactions.py:355
# modactions.py:360: response "Purged {count} messages." with delete_after=10
PURGE_RESPONSE_FORMAT = "Purged {count} messages."  # from modactions.py:360
PURGE_RESPONSE_DELETE_AFTER = 10  # from modactions.py:360
PURGE_DM_SENT = False  # No DM sent for purge
PURGE_CASE_CREATED = False  # No case is created for purge
PURGE_DB_METHODS = []  # No DB calls

# --- /liftwarn command ---
# modactions.py:362: @mod_and_up()
LIFTWARN_PERMISSION_LEVEL = 2  # mod_and_up, from modactions.py:362
# modactions.py:382: mods_and_above_external_resolver
# modactions.py:385: user_service.get_cases(user.id)
# modactions.py:386: cases.cases.filter(_id=case_id).first()
# modactions.py:392-394: if case is None -> "{user} has no case with ID {case_id}"
LIFTWARN_ERROR_NO_CASE = "{user} has no case with ID {case_id}"  # from modactions.py:394
# modactions.py:395-397: if case._type != "WARN" -> "{user}'s case with ID {case_id} is not a warn case."
LIFTWARN_ERROR_NOT_WARN = "{user}'s case with ID {case_id} is not a warn case."  # from modactions.py:397
# modactions.py:398-400: if case.lifted -> "Case with ID {case_id} already lifted."
LIFTWARN_ERROR_ALREADY_LIFTED = "Case with ID {case_id} already lifted."  # from modactions.py:400
# modactions.py:403-408: updates case fields: lifted, lifted_reason, lifted_by_tag, lifted_by_id, lifted_date
# modactions.py:408: cases.save()
# modactions.py:411: prepare_liftwarn_log()
# mod_logs.py:39-40: embed title="Member Warn Lifted", color=discord.Color.blurple()
LIFTWARN_EMBED_TITLE = "Member Warn Lifted"
LIFTWARN_EMBED_COLOR = 0x5865F2  # discord.Color.blurple(), from mod_logs.py:41
LIFTWARN_EMBED_FIELDS = ["Member", "Mod", "Reason"]  # from mod_logs.py:42-44
# modactions.py:412: DM sent "Your warn has been lifted in {guild}."
LIFTWARN_DM_SENT = True  # from modactions.py:412
LIFTWARN_DM_TEXT = "Your warn has been lifted in {guild}."  # from modactions.py:412
LIFTWARN_DB_METHODS = [
    "user_service.get_cases",
    "cases.save",
    "guild_service.get_guild",  # in submit_mod_log
]

# --- /editreason command ---
# modactions.py:417: @mod_and_up()
EDITREASON_PERMISSION_LEVEL = 2  # mod_and_up, from modactions.py:417
# modactions.py:437: mods_and_above_external_resolver
# modactions.py:440: user_service.get_cases(user.id)
# modactions.py:441: cases.cases.filter(_id=case_id).first()
# modactions.py:443-444: new_reason escape_markdown + escape_mentions
# modactions.py:447-449: if case is None -> "{user} has no case with ID {case_id}"
EDITREASON_ERROR_NO_CASE = "{user} has no case with ID {case_id}"  # from modactions.py:449
# modactions.py:451-454: updates case.reason and case.date, then cases.save()
# modactions.py:456: prepare_editreason_log()
# mod_logs.py:64-65: embed title="Member Case Updated", color=discord.Color.blurple()
EDITREASON_EMBED_TITLE = "Member Case Updated"
EDITREASON_EMBED_COLOR = 0x5865F2  # discord.Color.blurple(), from mod_logs.py:66
EDITREASON_EMBED_FIELDS = ["Member", "Mod", "Old reason", "New Reason"]  # from mod_logs.py:68-70
# modactions.py:458: DM sent "Your case was updated in {guild_name}."
EDITREASON_DM_SENT = True  # from modactions.py:458
EDITREASON_DM_TEXT = "Your case was updated in {guild_name}."  # from modactions.py:458
# modactions.py:460-490: searches last 200 messages in modlogs channel to update embed
EDITREASON_MODLOG_SEARCH_LIMIT = 200  # from modactions.py:465
# modactions.py:485: if found -> "We updated the case and edited the embed in {modlogs_chan}." (delete_after=10)
EDITREASON_RESPONSE_FOUND = "We updated the case and edited the embed in {modlogs_chan}."  # from modactions.py:485
# modactions.py:487: if not found -> "We updated the case but weren't able to find a corresponding message in {modlogs_chan}!" (delete_after=10)
EDITREASON_RESPONSE_NOT_FOUND = "We updated the case but weren't able to find a corresponding message in {modlogs_chan}!"  # from modactions.py:487
EDITREASON_RESPONSE_DELETE_AFTER = 10  # from modactions.py:485, 487
EDITREASON_DB_METHODS = [
    "user_service.get_cases",
    "cases.save",
    "guild_service.get_guild",
]

# --- /scam command (soft ban) ---
# modactions.py:224: @mod_and_up()
SCAM_PERMISSION_LEVEL = 2  # mod_and_up, from modactions.py:224
SCAM_BAN_REASON = "Account hacked"  # from modactions.py:229
SCAM_EXTRA_TEXT = "We detected that your account was hacked as it posted a scam text in our server. We have banned and unbanned you to delete all of your scam messages. Please secure your account, then you can rejon using https://discord.gg/chromeos."  # from modactions.py:229
# modactions.py:230: ctx.guild.unban() immediately after ban
# modactions.py:231: ban_cache.unban()
# modactions.py:232: ctx.send_success("User has been banned and unbanned.")
SCAM_SUCCESS_MESSAGE = "User has been banned and unbanned."  # from modactions.py:232

# --- Shared error handler ---
# modactions.py:504-520: info_error catches these exception types and sends ctx.send_error(error)
MODACTIONS_HANDLED_ERRORS = [
    "MissingRequiredArgument",
    "PermissionsFailure",
    "BadArgument",
    "BadUnionArgument",
    "MissingPermissions",
    "BotMissingPermissions",
    "MaxConcurrencyReached",
    "HTTPException",
    "NoPrivateMessage",
]
# modactions.py:519: fallback -> "A fatal error occured. Tell <@109705860275539968> about this."
MODACTIONS_FATAL_ERROR = "A fatal error occured. Tell <@109705860275539968> about this."  # from modactions.py:519 (note: "occured" is misspelled in original)


# =============================================================================
# NERD COMMANDS (cogs/commands/misc/nerd.py)
# =============================================================================

# --- /rules command ---
# nerd.py:69: @nerds_and_up()
RULES_PERMISSION_LEVEL = 1  # nerds_and_up, from nerd.py:69
# nerd.py:84-85: self-target check -> "You can't call that on yourself."
RULES_ERROR_SELF = "You can't call that on yourself."  # from nerd.py:86
# nerd.py:87-88: bot-target check -> "You can't call that on me :("
RULES_ERROR_BOT = "You can't call that on me :("  # from nerd.py:89
# nerd.py:91: uses guild_service.get_guild().role_rules
RULES_ROLE_ATTRIBUTE = "role_rules"  # from nerd.py:91
# nerd.py:93-94: if role is None -> "rules role not found!"
RULES_ERROR_NO_ROLE = "rules role not found!"  # from nerd.py:94
# nerd.py:97: ctx.tasks.schedule_unrules(member.id, now + 15 minutes)
RULES_SCHEDULER_METHOD = "schedule_unrules"  # from nerd.py:97
RULES_DURATION_MINUTES = 15  # from nerd.py:97
# nerd.py:98-99: exception -> "This user is probably already on timeout."
RULES_ERROR_ALREADY_TIMEOUT = "This user is probably already on timeout."  # from nerd.py:99
# nerd.py:101: DM embed
RULES_DM_EMBED_TITLE = "You have been put in timeout."  # from nerd.py:101
RULES_DM_EMBED_COLOR = 0xebde34  # from nerd.py:101
RULES_DM_EMBED_DESCRIPTION = "{author_name} thinks you need to review the rules. You've been placed on timeout for 15 minutes. During this time, you won't be able to interact with the server"  # from nerd.py:101
# nerd.py:104-106: if DM fails, sends to channel_offtopic with 10 second delay
RULES_DM_FALLBACK_TEXT = "{member_mention} I tried to DM this to you, but your DMs are closed! You'll be timed out in 10 seconds."  # from nerd.py:106
RULES_DM_FALLBACK_DELAY = 10  # from nerd.py:108
# nerd.py:110: member.add_roles(role) -- role added AFTER DM
# nerd.py:112: success embed
RULES_SUCCESS_EMBED_TITLE = "Done!"  # from nerd.py:112
RULES_SUCCESS_EMBED_COLOR = 0x37b83b  # from nerd.py:112
RULES_SUCCESS_EMBED_DESCRIPTION = "Gave {member_mention} the rules role. We'll let them know and remove it in 15 minutes."  # from nerd.py:112

# --- /timeout command --- THE BABY JAIL BUG ---
# nerd.py:114: @nerds_and_up()
TIMEOUT_PERMISSION_LEVEL = 1  # nerds_and_up, from nerd.py:114
# nerd.py:129-130: self-target check -> "You can't call that on yourself."
TIMEOUT_ERROR_SELF = "You can't call that on yourself."  # from nerd.py:131
# nerd.py:132-133: bot-target check -> "You can't call that on me :("
TIMEOUT_ERROR_BOT = "You can't call that on me :("  # from nerd.py:134
# nerd.py:136: uses guild_service.get_guild().role_timeout
TIMEOUT_ROLE_ATTRIBUTE = "role_timeout"  # from nerd.py:136
# nerd.py:138-139: if role is None -> "timeout role not found!"
TIMEOUT_ERROR_NO_ROLE = "timeout role not found!"  # from nerd.py:139

# *** THE BABY JAIL BUG ***
# nerd.py:142: ctx.tasks.schedule_untimeout(member.id, now + 15 minutes)
#
# BUG: The /timeout command ADDS the "timeout ROLE" (role_timeout) at nerd.py:156,
# but schedules "schedule_untimeout" at nerd.py:142. The "schedule_untimeout" task
# removes the DISCORD API TIMEOUT (the native Discord timeout), NOT the timeout ROLE.
# This means the role is never automatically removed -- the user stays in "baby jail"
# forever (or until a mod manually removes the role).
#
# The correct method should be something like "schedule_remove_timeout_role" or
# "schedule_untimeout_role" to remove the ROLE, not the API timeout.
TIMEOUT_OLD_SCHEDULER_METHOD = "schedule_untimeout"  # BUG at nerd.py:142 -- removes Discord API timeout, NOT the role
TIMEOUT_DURATION_MINUTES = 15  # from nerd.py:142

# nerd.py:143-145: exception -> "This user is probably already on timeout."
TIMEOUT_ERROR_ALREADY = "This user is probably already on timeout."  # from nerd.py:145
# nerd.py:147: DM embed
TIMEOUT_DM_EMBED_TITLE = "You have been put in timeout."  # from nerd.py:147
TIMEOUT_DM_EMBED_COLOR = 0xebde34  # from nerd.py:147
TIMEOUT_DM_EMBED_DESCRIPTION = "{author_name} gave you the timeout role. We'll remove it in 15 minutes. Please read the message in the timeout channel and review the rules."  # from nerd.py:147
# nerd.py:150-154: if DM fails, sends to channel_offtopic with 10 second delay
TIMEOUT_DM_FALLBACK_TEXT = "{member_mention} I tried to DM this to you, but your DMs are closed! You'll be timed out in 10 seconds."  # from nerd.py:152
TIMEOUT_DM_FALLBACK_DELAY = 10  # from nerd.py:154
# nerd.py:156: member.add_roles(role) -- adds the role_timeout role
# nerd.py:158: success embed
TIMEOUT_SUCCESS_EMBED_TITLE = "Done!"  # from nerd.py:158
TIMEOUT_SUCCESS_EMBED_COLOR = 0x37b83b  # from nerd.py:158
TIMEOUT_SUCCESS_EMBED_DESCRIPTION = "Gave {member_mention} the timeout role. We'll let them know and remove it in 15 minutes."  # from nerd.py:158

# --- /postembed command ---
POSTEMBED_PERMISSION_LEVEL = 1  # nerds_and_up, from nerd.py:20

# --- /poll command ---
POLL_PERMISSION_LEVEL = 1  # nerds_and_up, from nerd.py:161
POLL_REACTIONS = ["\U0001f44d", "\U0001f44e"]  # thumbsup, thumbsdown from nerd.py:178-179

# --- Nerd error handler ---
# nerd.py:201: same fatal error message as modactions
NERD_FATAL_ERROR = "A fatal error occured. Tell <@109705860275539968> about this."  # from nerd.py:201


# =============================================================================
# KARMA (cogs/commands/misc/karma.py)
# =============================================================================

# --- /karma give command ---
# karma.py:135: @nerds_and_up()
KARMA_GIVE_PERMISSION_LEVEL = 1  # nerds_and_up, from karma.py:135
# karma.py:155-157: val < 1 or val > 3 -> error
KARMA_GIVE_MIN_VALUE = 1  # from karma.py:155
KARMA_GIVE_MAX_VALUE = 3  # from karma.py:155
KARMA_GIVE_ERROR_RANGE = "You can give 1-3 karma in a command!\nExample usage `!karma give @member 3 reason blah blah blah`"  # from karma.py:157
# karma.py:159-161: if member.bot -> "You can't give a bot karma"
KARMA_GIVE_ERROR_BOT = "You can't give a bot karma"  # from karma.py:161
# karma.py:163-165: if self-give (and not guild_owner_id) -> "You can't give yourself karma"
KARMA_GIVE_ERROR_SELF = "You can't give yourself karma"  # from karma.py:165
KARMA_GIVE_SELF_EXCEPTION_USER = "cfg.guild_owner_id"  # guild owner CAN self-give, from karma.py:163
# karma.py:167-176: receiver gets karma added, receive_action appended to karma_received_history
# karma.py:178-186: giver gets give_action appended to karma_given_history
# karma.py:188-197: embed response
KARMA_GIVE_EMBED_TITLE = "Updated {member_name}#{member_discriminator}'s karma!"  # from karma.py:188
KARMA_GIVE_EMBED_COLOR = 0x37b83b  # from karma.py:189
KARMA_GIVE_EMBED_FIELDS_TEXT = [
    "**Karma given**: {val}",
    "**Current karma**: {receiver_karma}",
    "**Reason**: {reason}",
]  # from karma.py:192-194
# karma.py:197: response pings the member (member.mention as first arg to ctx.respond)
KARMA_GIVE_PINGS_MEMBER = True  # from karma.py:197
KARMA_GIVE_DEFAULT_REASON = "No reason."  # from karma.py:137
KARMA_GIVE_DB_METHODS = [
    "user_service.get_user",  # twice: receiver and giver
    "receiver.save",
    "giver.save",
]

# --- /karma take command ---
# karma.py:199: @nerds_and_up()
KARMA_TAKE_PERMISSION_LEVEL = 1  # nerds_and_up, from karma.py:199
# karma.py:219-221: val < 1 or val > 3 -> same error as give (copy-paste)
KARMA_TAKE_MIN_VALUE = 1  # from karma.py:219
KARMA_TAKE_MAX_VALUE = 3  # from karma.py:219
KARMA_TAKE_ERROR_RANGE = "You can give 1-3 karma in a command!\nExample usage `!karma give @member 3 reason blah blah blah`"  # from karma.py:221 (note: says "give" not "take" -- copy-paste bug)
# karma.py:223-225: bot check same as give (says "give" not "take")
KARMA_TAKE_ERROR_BOT = "You can't give a bot karma"  # from karma.py:225 (copy-paste: says "give")
# karma.py:227-229: self check same as give (says "give" not "take")
KARMA_TAKE_ERROR_SELF = "You can't give yourself karma"  # from karma.py:229 (copy-paste: says "give")
# karma.py:231: val = (-1) * val -- negated
KARMA_TAKE_NEGATES_VALUE = True  # from karma.py:231
# karma.py:254-263: embed response
KARMA_TAKE_EMBED_TITLE = "Updated {member_name}#{member_discriminator}'s karma!"  # from karma.py:254
KARMA_TAKE_EMBED_COLOR = 0x37b83b  # from karma.py:255
KARMA_TAKE_EMBED_FIELDS_TEXT = [
    "**Karma taken**: {abs_val}",  # note: uses (-1) * val to show positive, from karma.py:258
    "**Current karma**: {receiver_karma}",
    "**Reason**: {reason}",
]  # from karma.py:258-260
KARMA_TAKE_PINGS_MEMBER = True  # from karma.py:263
KARMA_TAKE_DEFAULT_REASON = "No reason."  # from karma.py:201

# --- /karma get command ---
KARMA_GET_PERMISSION_LEVEL = 1  # nerds_and_up, from karma.py:71
KARMA_GET_EMBED_TITLE = "Karma results"  # from karma.py:96
KARMA_GET_EMBED_COLOR = 0x37b83b  # from karma.py:96

# --- /karmaset command ---
KARMA_SET_PERMISSION_LEVEL = 2  # mod_and_up, from karma.py:106
KARMA_SET_EMBED_COLOR = 0x37b83b  # from karma.py:128

# --- /karma history ---
KARMA_HISTORY_PERMISSION_LEVEL = 1  # nerds_and_up, from karma.py:265
KARMA_HISTORY_PER_PAGE = 10  # from karma.py:286
KARMA_HISTORY_EMBED_COLOR = 0xfcba03  # from karma.py:19

# --- /leaderboard ---
KARMA_LEADERBOARD_PERMISSION_LEVEL = 0  # no permission check, from karma.py:313 (no decorator)
KARMA_LEADERBOARD_PER_PAGE = 10  # from karma.py:333
KARMA_LEADERBOARD_EMBED_COLOR = 0xfcba03  # from karma.py:51


# =============================================================================
# FILTER MONITOR (cogs/monitors/filter.py)
# =============================================================================

# --- Permission bypass levels ---
# filter.py:40-41: permissions.has(level=3) bypasses ALL filters (bad word + invite)
FILTER_FULL_BYPASS_LEVEL = 3  # Admin and up bypass everything, from filter.py:40
# filter.py:48-49: permissions.has(level=2) bypasses invite filter only
FILTER_INVITE_BYPASS_LEVEL = 2  # Mod and up bypass invite filter, from filter.py:48
# Note: bad word filter runs for levels 0-2 (everyone, nerds, mods)
# Note: invite filter runs for levels 0-1 (everyone, nerds)
# Note: individual filter words have their own bypass level (word.bypass) checked in find_triggered_filters

# --- Filter flow ---
# filter.py:33-51: run_filter() execution order:
#   1. Skip if not guild, wrong guild, bot, or admin+
#   2. Run bad_word_filter (if message.content)
#   3. If user is mod+, skip remaining filters
#   4. Run invite_filter (if message.content)
FILTER_CHECKS_ORDER = ["bad_word_filter", "invite_filter"]

# --- Bad word filter behavior (filter.py:70-93) ---
# filter.py:77-84: if word.notify is True:
#   - delete message
#   - run ratelimit check
#   - send filter notify DM
#   - call report() to reports channel
#   - return immediately (only first notify word triggers)
FILTER_NOTIFY_WORD_DELETES = True
FILTER_NOTIFY_WORD_REPORTS = True  # report() called, from filter.py:83
FILTER_NOTIFY_WORD_DMS = True
# filter.py:88-91: for non-notify triggered words:
#   - delete message
#   - run ratelimit check
#   - send filter notify DM
#   - NO report() call
FILTER_NORMAL_WORD_DELETES = True
FILTER_NORMAL_WORD_REPORTS = False  # no report() for non-notify words
FILTER_NORMAL_WORD_DMS = True

# --- Filter DM content (filter.py:162-186) ---
FILTER_DM_MESSAGE = "Your message contained a word you aren't allowed to say in {guild_name}. This could be either hate speech or the name of a piracy tool/source. Please refrain from saying it!"  # from filter.py:165
FILTER_DM_FOOTER = "Repeatedly triggering the filter will automatically result in a mute."  # from filter.py:166
FILTER_DM_EMBED_COLOR_MEMBER = 0xe67e22  # discord.Color.orange(), from filter.py:169 (approximation; orange() = 0xe67e22)
# filter.py:173-176: if DM fails, sends in channel with delete_after=10
FILTER_DM_FALLBACK_DELETE_AFTER = 10  # from filter.py:176
# filter.py:178-186: log embed sent to channel_private
FILTER_LOG_EMBED_TITLE = "Filter Triggered"  # from filter.py:178
FILTER_LOG_EMBED_COLOR = 0xe74c3c  # discord.Color.red(), from filter.py:179
FILTER_LOG_EMBED_FIELDS = ["Member", "Word", "Message"]  # from filter.py:180-182
FILTER_LOG_CHANNEL = "channel_private"  # from filter.py:184

# --- Rate limiting / auto-mute (filter.py:18-19, 151-159) ---
# filter.py:18-19: CooldownMapping(rate=2, per=10.0, BucketType.member)
# Meaning: 2 filter triggers within 10 seconds per member triggers auto-mute
FILTER_SPAM_COOLDOWN_RATE = 2  # from filter.py:19
FILTER_SPAM_COOLDOWN_PER = 10.0  # from filter.py:19
FILTER_SPAM_COOLDOWN_TYPE = "member"  # BucketType.member, from filter.py:19
# filter.py:156-158: when ratelimited, calls global mute() with dur_seconds=15*60, reason="Filter spam"
FILTER_SPAM_MUTE_DURATION_SECONDS = 15 * 60  # 900 seconds = 15 minutes, from filter.py:158
FILTER_SPAM_MUTE_REASON = "Filter spam"  # from filter.py:158

# --- Invite filter (filter.py:16, 95-126) ---
FILTER_INVITE_REGEX = r'(?:https?://)?discord(?:(?:app)?\.com/invite|\.gg)\/{1,}[a-zA-Z0-9]+/?'  # from filter.py:16
# filter.py:100: checks db_guild.filter_excluded_guilds whitelist
# filter.py:114-118: if invite guild not in whitelist -> delete, ratelimit, report
# filter.py:120-124: discord.NotFound (invalid invite) -> delete, ratelimit, report
FILTER_INVITE_DELETES = True
FILTER_INVITE_REPORTS = True  # report() called for invites
FILTER_INVITE_DMS = False  # no do_filter_notify for invites

# --- Nick filter (filter.py:55-68) ---
FILTER_NICK_REPLACEMENT = "change name pls"  # from filter.py:62
FILTER_NICK_DM_TITLE = "Nickname changed"  # from filter.py:63
FILTER_NICK_DM_COLOR = 0xe67e22  # discord.Color.orange(), from filter.py:63

# --- Spoiler/newline filter (DISABLED in old code) ---
# filter.py:52-53: commented out with "# if await self.do_spoiler_newline_filter..."
FILTER_SPOILER_ENABLED = False  # commented out at filter.py:52


# =============================================================================
# ANTIRAID MONITOR (cogs/monitors/antiraid.py)
# =============================================================================

# --- Permission bypass ---
# antiraid.py:169: permissions.has(level=2) bypasses on_message antiraid
ANTIRAID_MESSAGE_BYPASS_LEVEL = 2  # Mods and up, from antiraid.py:169
# antiraid.py:73-76: on_member_join skips bots only, no permission check for joins

# --- Join raid detection (antiraid.py:34) ---
# More than 10 users join within 8 seconds -> ban all joiners
ANTIRAID_JOIN_RATE = 10  # from antiraid.py:34
ANTIRAID_JOIN_PER = 8  # seconds, from antiraid.py:34
ANTIRAID_JOIN_TYPE = "guild"  # BucketType.guild, from antiraid.py:34

# --- Message spam detection (antiraid.py:36) ---
# 7 messages within 6 seconds per member (comment says "8 within 6" but code says rate=7)
ANTIRAID_MESSAGE_SPAM_RATE = 7  # from antiraid.py:36 (NOTE: comment at line 35 says "8 within 6 seconds" but code uses rate=7)
ANTIRAID_MESSAGE_SPAM_PER = 6.0  # seconds, from antiraid.py:36
ANTIRAID_MESSAGE_SPAM_TYPE = "member"  # BucketType.member, from antiraid.py:36

# --- Join-over-time detection (antiraid.py:39) ---
# 4 accounts created on same date joining within 2700 seconds (45 minutes)
# (comment says "5 accounts" but code uses rate=4)
ANTIRAID_JOIN_OVERTIME_RATE = 4  # from antiraid.py:39 (NOTE: comment says "5 accounts" but code uses rate=4)
ANTIRAID_JOIN_OVERTIME_PER = 2700  # seconds = 45 minutes, from antiraid.py:39
ANTIRAID_JOIN_OVERTIME_TYPE = "custom"  # MessageTextBucket.custom, from antiraid.py:39
# antiraid.py:108: skip accounts created < 15 min ago
ANTIRAID_JOIN_OVERTIME_SKIP_NEW_ACCOUNT_MINUTES = 15  # from antiraid.py:108
# antiraid.py:117: skip accounts created before May 1, 2021
ANTIRAID_JOIN_OVERTIME_SKIP_BEFORE_DATE = "01/05/21 00:00:00"  # from antiraid.py:117 (d/m/y format)

# --- Raid escalation threshold (antiraid.py:42) ---
# 4 antiraid triggers within 15 seconds -> lockdown (comment says "5 triggers" but rate=4)
ANTIRAID_ESCALATION_RATE = 4  # from antiraid.py:42 (NOTE: comment says "5 triggers per 15 seconds" but code uses rate=4)
ANTIRAID_ESCALATION_PER = 15.0  # seconds, from antiraid.py:42
ANTIRAID_ESCALATION_TYPE = "guild"  # BucketType.guild, from antiraid.py:42

# --- Raid alert cooldown (antiraid.py:44) ---
# Only one raid alert per 10 minutes (600 seconds)
ANTIRAID_ALERT_COOLDOWN_RATE = 1  # from antiraid.py:44
ANTIRAID_ALERT_COOLDOWN_PER = 600.0  # seconds = 10 minutes, from antiraid.py:44

# --- Spam report cooldown (antiraid.py:46) ---
# One report per spamming member per 10 seconds
ANTIRAID_SPAM_REPORT_COOLDOWN_RATE = 1  # from antiraid.py:46
ANTIRAID_SPAM_REPORT_COOLDOWN_PER = 10.0  # seconds, from antiraid.py:46

# --- Ping spam threshold (antiraid.py:252-257) ---
# More than 4 unique user mentions OR more than 2 unique role mentions
ANTIRAID_PING_SPAM_USER_MENTIONS = 4  # > 4 means 5+, from antiraid.py:257
ANTIRAID_PING_SPAM_ROLE_MENTIONS = 2  # > 2 means 3+, from antiraid.py:257
# antiraid.py:264: auto-mutes with reason="Ping spam"
ANTIRAID_PING_SPAM_MUTE_REASON = "Ping spam"  # from antiraid.py:264

# --- Message spam in antiraid (antiraid.py:270-292) ---
# antiraid.py:275: permissions.has(level=1) bypasses message spam detection
ANTIRAID_MESSAGE_SPAM_BYPASS_LEVEL = 1  # Nerds and up, from antiraid.py:275
# antiraid.py:288: auto-mutes with reason="Message spam"
ANTIRAID_MESSAGE_SPAM_MUTE_REASON = "Message spam"  # from antiraid.py:288

# --- Raid ban behavior (antiraid.py:346-394) ---
# antiraid.py:358-366: creates Case(_type="BAN", punishment="PERMANENT")
ANTIRAID_BAN_CASE_TYPE = "BAN"
ANTIRAID_BAN_CASE_PUNISHMENT = "PERMANENT"
# antiraid.py:375-376: if reason == "Raid phrase detected" -> DM with scam/hacked message
ANTIRAID_RAID_PHRASE_DM = "We detected that your account was hacked as it posted a scam text in our server. We have banned and unbanned you to delete all of your scam messages. Please secure your account, then you can rejon using https://discord.gg/chromeos."  # from antiraid.py:376 (note: "rejon" typo in original)
# antiraid.py:378: otherwise DM with generic ban message
ANTIRAID_GENERIC_BAN_DM = "You were banned from {guild_name}.\n\nThis action was performed automatically. If you think this was a mistake, please send a message here: https://www.reddit.com/message/compose?to=%2Fr%2chromeos"  # from antiraid.py:378 (note: malformed URL in original)
# antiraid.py:387-388: if reason == "Raid phrase detected" -> unban immediately after ban (soft ban to clear messages)
ANTIRAID_RAID_PHRASE_SOFTBAN = True  # from antiraid.py:387-388
# antiraid.py:390-394: log posted to channel_modlogs
ANTIRAID_LOG_CHANNEL = "channel_modlogs"  # from antiraid.py:390

# --- Scam link detection (antiraid.py:181-202) ---
# antiraid.py:183-185: triggers on @everyone/@here, or "take it"/"airdrop"/"nitro" in content
ANTIRAID_SCAM_KEYWORDS = ["@everyone", "@here", "take it", "airdrop", "nitro"]  # from antiraid.py:183-184
# antiraid.py:193: must be whitename (not permissions level 1+)
ANTIRAID_SCAM_LINK_BYPASS_LEVEL = 1  # from antiraid.py:193
# antiraid.py:340: scam link -> mute with reason "Possible new raid phrase detected"
ANTIRAID_SCAM_LINK_MUTE_REASON = "Possible new raid phrase detected"  # from antiraid.py:340

# --- Raid phrase detection (antiraid.py:294-323) ---
# antiraid.py:299: permissions.has(level=2) bypasses raid phrase detection
ANTIRAID_RAID_PHRASE_BYPASS_LEVEL = 2  # from antiraid.py:299
# antiraid.py:322: auto-bans (raid_ban) with dm_user=True
ANTIRAID_RAID_PHRASE_DM_USER = True  # from antiraid.py:322

# --- Freeze server (antiraid.py:396-419) ---
# antiraid.py:402: iterates db_guild.locked_channels
# NOTE: BUG at antiraid.py:407 - the for loop at line 402 sets `channel` in each iteration,
# but the code that uses `channel` (lines 407-419) is OUTSIDE the loop due to incorrect
# indentation. This means only the LAST channel in the list gets its permissions checked,
# and the freeze likely doesn't work correctly for multiple channels.
ANTIRAID_FREEZE_CHANNEL_SOURCE = "db_guild.locked_channels"  # from antiraid.py:402
ANTIRAID_FREEZE_INDENTATION_BUG = True  # lines 407-419 are outside the for loop at line 402


# =============================================================================
# GLOBAL MODACTIONS HELPER (utils/mod/global_modactions.py)
# =============================================================================

# --- Global mute() function (used by filter and antiraid) ---
# global_modactions.py:17-72: standalone mute function
# global_modactions.py:37-38: clamps to 14 days max
GLOBAL_MUTE_MAX_DAYS = 14  # from global_modactions.py:37-38
# global_modactions.py:40: if no dur_seconds, defaults to 14 days
GLOBAL_MUTE_DEFAULT_DURATION_DAYS = 14  # from global_modactions.py:40
# global_modactions.py:57: ctx.bot.tasks.schedule_untimeout()
GLOBAL_MUTE_SCHEDULER_METHOD = "schedule_untimeout"  # from global_modactions.py:57
# global_modactions.py:56: member.timeout(until=time, reason=reason)
GLOBAL_MUTE_USES_DISCORD_TIMEOUT = True

# --- Global ban() function ---
# global_modactions.py:118-149
# global_modactions.py:147: ban_cache.ban() called AFTER case creation (unlike modactions.py:266)
GLOBAL_BAN_CACHE_ORDER = "after_case"  # global_modactions.py:147
# Compare: modactions.py ban command caches BEFORE case (modactions.py:266)
MODACTION_BAN_CACHE_ORDER = "before_case"  # modactions.py:266
