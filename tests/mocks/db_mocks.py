"""In-memory mock database services for testing.

These replace guild_service and user_service with in-memory implementations
so tests don't need MongoDB.
"""
from unittest.mock import MagicMock
from data.model.filterword import FilterWord


class MockUser:
    """In-memory user document."""
    def __init__(self, _id):
        self._id = _id
        self.is_muted = False
        self.karma = 0
        self.karma_received_history = []
        self.karma_given_history = []
        self.command_bans = {}
        self.sticky_roles = []
        self.raid_verified = False
        self.offline_report_ping = False

    def save(self):
        pass


class MockGuild:
    """In-memory guild document."""
    def __init__(self):
        self._id = 123456789
        self.case_id = 1
        self.filter_words = []
        self.raid_phrases = []
        self.tags = []
        self.filter_excluded_channels = []
        self.filter_excluded_guilds = [253908290105376768]
        self.logging_excluded_channels = []
        self.locked_channels = []
        self.ban_today_spam_accounts = False
        self.reaction_role_mapping = {}

    def save(self):
        pass


class MockGuildService:
    """In-memory guild service replacing MongoDB operations."""

    def __init__(self):
        self._guild = MockGuild()

    def get_guild(self):
        return self._guild

    async def get_filtered_words(self):
        return self._guild.filter_words

    async def get_raid_phrases(self):
        return self._guild.raid_phrases

    def inc_caseid(self):
        self._guild.case_id += 1

    def add_filtered_word(self, word, notify=False, bypass=0):
        fw = FilterWord(word=word, notify=notify, bypass=bypass)
        self._guild.filter_words.append(fw)
        return fw

    def remove_filtered_word(self, word):
        self._guild.filter_words = [fw for fw in self._guild.filter_words if fw.word != word]

    def get_tag(self, name):
        return next((t for t in self._guild.tags if t.name == name), None)

    def add_tag(self, tag):
        self._guild.tags.append(tag)


class MockUserService:
    """In-memory user service replacing MongoDB operations."""

    def __init__(self):
        self._users = {}
        self._cases = {}

    def get_user(self, _id):
        if _id not in self._users:
            self._users[_id] = MockUser(_id)
        return self._users[_id]

    def add_case(self, _id, case):
        if _id not in self._cases:
            self._cases[_id] = []
        self._cases[_id].append(case)

    def get_cases(self, _id):
        return self._cases.get(_id, [])

    def set_karma(self, _id, val):
        user = self.get_user(_id)
        user.karma = val

    def inc_karma(self, _id, val):
        user = self.get_user(_id)
        user.karma += val

    def karma_rank(self, _id):
        user = self.get_user(_id)
        karma = user.karma
        all_users = list(self._users.values())
        overall = len(all_users) if all_users else 1
        rank = sum(1 for u in all_users if u.karma >= karma)
        if rank == 0:
            rank = 1
        return karma, rank, overall

    def leaderboard(self):
        users = sorted(self._users.values(), key=lambda u: u.karma, reverse=True)
        return users[:30]
