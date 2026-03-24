"""Mock Discord objects for testing.

These mocks simulate discord.py objects without connecting to Discord.
All async methods use AsyncMock for proper await support.
"""
import discord
from unittest.mock import MagicMock, AsyncMock, PropertyMock


def make_mock_bot():
    """Create a mock Bot with all needed attributes."""
    bot = MagicMock(spec=discord.Client)
    bot.user = MagicMock(spec=discord.User)
    bot.user.id = 999999999
    bot.user.name = "Bloo"
    bot.user.__str__ = lambda self: "Bloo#0001"
    bot.get_guild = MagicMock()
    bot.wait_for = AsyncMock()
    bot.loop = MagicMock()

    # Caches
    bot.ban_cache = MagicMock()
    bot.ban_cache.is_banned = MagicMock(return_value=False)
    bot.ban_cache.ban = MagicMock()
    bot.ban_cache.unban = MagicMock()

    bot.issue_cache = MagicMock()
    bot.rule_cache = MagicMock()

    # Task scheduler
    bot.tasks = MagicMock()
    bot.tasks.schedule_untimeout = MagicMock()
    bot.tasks.schedule_untimeout_role = MagicMock()
    bot.tasks.schedule_unrules = MagicMock()
    bot.tasks.cancel_unmute = MagicMock()
    bot.tasks.cancel_untimeout_role = MagicMock()
    bot.tasks.schedule_remove_bday = MagicMock()
    bot.tasks.schedule_end_giveaway = MagicMock()
    bot.tasks.schedule_reminder = MagicMock()

    return bot


def make_mock_role(id, name, position=0):
    """Create a mock Role."""
    role = MagicMock(spec=discord.Role)
    role.id = id
    role.name = name
    role.position = position
    role.mention = f"<@&{id}>"
    return role


def make_mock_member(id=100, name="TestUser", roles=None, top_role_position=0, is_bot=False):
    """Create a mock Member with common attributes."""
    member = MagicMock(spec=discord.Member)
    member.id = id
    member.name = name
    member.display_name = name
    member.mention = f"<@{id}>"
    member.bot = is_bot
    member.display_avatar = MagicMock()
    member.display_avatar.url = f"https://cdn.discordapp.com/avatars/{id}/test.png"
    member.__str__ = lambda self: f"{name}#0001"

    if roles is None:
        roles = []
    member.roles = roles

    # Top role
    top_role = MagicMock(spec=discord.Role)
    top_role.position = top_role_position
    top_role.__ge__ = lambda self, other: self.position >= other.position
    top_role.__lt__ = lambda self, other: self.position < other.position
    top_role.__le__ = lambda self, other: self.position <= other.position
    top_role.__gt__ = lambda self, other: self.position > other.position
    member.top_role = top_role

    # Async methods
    member.timeout = AsyncMock()
    member.edit = AsyncMock()
    member.ban = AsyncMock()
    member.kick = AsyncMock()
    member.unban = AsyncMock()
    member.add_roles = AsyncMock()
    member.remove_roles = AsyncMock()
    member.send = AsyncMock()

    # Timeout state
    member.is_timed_out = MagicMock(return_value=False)
    member.timed_out_until = None

    return member


def make_mock_guild(id=123456789, members=None, roles=None, channels=None, owner=None):
    """Create a mock Guild."""
    guild = MagicMock(spec=discord.Guild)
    guild.id = id
    guild.name = "Test Guild"

    if members is None:
        members = []
    if roles is None:
        roles = []
    if channels is None:
        channels = []

    guild.members = members
    guild.roles = roles

    def get_member(mid):
        return next((m for m in members if m.id == mid), None)
    guild.get_member = MagicMock(side_effect=get_member)

    def get_role(rid):
        return next((r for r in roles if r.id == rid), None)
    guild.get_role = MagicMock(side_effect=get_role)

    def get_channel(cid):
        return next((c for c in channels if c.id == cid), None)
    guild.get_channel = MagicMock(side_effect=get_channel)

    if owner:
        guild.owner = owner

    # Bot as member
    bot_member = make_mock_member(id=999999999, name="Bloo", top_role_position=100)
    guild.me = bot_member

    # Bans
    guild.bans = AsyncMock()
    guild.ban = AsyncMock()
    guild.unban = AsyncMock()
    guild.fetch_auto_moderation_rules = AsyncMock(return_value=[])
    guild.create_auto_moderation_rule = AsyncMock()

    return guild


def make_mock_channel(id=111111111, name="test-channel"):
    """Create a mock TextChannel."""
    channel = MagicMock(spec=discord.TextChannel)
    channel.id = id
    channel.name = name
    channel.mention = f"<#{id}>"
    channel.send = AsyncMock()
    channel.purge = AsyncMock()

    # History returns async iterator
    async def mock_history(**kwargs):
        return []
    channel.history = MagicMock(return_value=mock_history())

    return channel


def make_mock_interaction(user, guild, channel, bot=None):
    """Create a mock Interaction for testing slash commands via ChromeyContext."""
    interaction = MagicMock(spec=discord.Interaction)
    interaction.user = user
    interaction.guild = guild
    interaction.guild_id = guild.id
    interaction.channel = channel
    interaction.client = bot or make_mock_bot()

    # Response tracking
    interaction.response = MagicMock()
    interaction.response.is_done = MagicMock(return_value=False)
    interaction.response.send_message = AsyncMock()
    interaction.response.defer = AsyncMock()

    interaction.followup = MagicMock()
    interaction.followup.send = AsyncMock()

    interaction.edit_original_response = AsyncMock()
    interaction.delete_original_response = AsyncMock()

    interaction.type = discord.InteractionType.application_command
    interaction.data = {}

    return interaction


def make_mock_message(author, content="", channel=None, guild=None):
    """Create a mock Message for testing event handlers."""
    message = MagicMock(spec=discord.Message)
    message.author = author
    message.content = content
    message.channel = channel or make_mock_channel()
    message.guild = guild
    message.id = 888888888
    message.mentions = []
    message.role_mentions = []
    message.embeds = []
    message.attachments = []

    message.delete = AsyncMock()
    message.add_reaction = AsyncMock()
    message.clear_reactions = AsyncMock()
    message.edit = AsyncMock()

    return message
