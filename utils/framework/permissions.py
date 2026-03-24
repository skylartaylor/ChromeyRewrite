import discord
from utils.config import cfg


class Permissions:
    """A way of calculating a user's permissions.
    Level 0 is everyone.
    Level 1 is people with Nerds role
    Level 2 is people with Moderator role
    Level 3 is Admins
    Level 4 is the Guild owner
    Level 5 is the bot owner
    """

    def __init__(self):
        roles_to_check = ["nerds", "moderator", "administrator"]
        for role in roles_to_check:
            try:
                getattr(cfg.roles, role)
            except AttributeError:
                raise AttributeError(
                    f"Config is not set up properly! Role '{role}' is missing. Please refer to README.md.")

        self._permission_mapping = {
            1: cfg.roles.nerds,
            2: cfg.roles.moderator,
            3: cfg.roles.administrator,
        }

        self._permissions = {
            0: lambda x, y: True,

            1: (lambda guild, m: self.has(guild, m, 2) or (guild.id == cfg.guild_id
                and guild.get_role(cfg.roles.nerds) in m.roles)),

            2: (lambda guild, m: self.has(guild, m, 3) or (guild.id == cfg.guild_id
                and guild.get_role(cfg.roles.moderator) in m.roles)),

            3: (lambda guild, m: self.has(guild, m, 4) or (guild.id == cfg.guild_id
                and guild.get_role(cfg.roles.administrator) in m.roles)),

            4: (lambda guild, m: self.has(guild, m, 5) or (guild.id == cfg.guild_id
                and m == guild.owner)),

            5: (lambda guild, m: guild.id == cfg.guild_id
                and m.id == cfg.guild_owner_id),
        }

        self._permission_names = {
            0: "Everyone and up",
            1: "Nerds and up",
            2: "Moderators and up",
            3: "Administrators and up",
            4: "Guild owner and up",
            5: "Bot owner",
        }

    @property
    def lowest_level(self) -> int:
        return list(sorted(self._permission_names.keys()))[0]

    @property
    def highest_level(self) -> int:
        return list(sorted(self._permission_names.keys()))[-1]

    def has(self, guild: discord.Guild, member: discord.Member, level: int) -> bool:
        if self._permissions.get(level) is None:
            raise AttributeError(f"Undefined permission level {level}")
        return self._permissions[level](guild, member)

    def level_info(self, level: int) -> str:
        return self._permission_names[level]


gatekeeper = Permissions()
