import json
import os

from dotenv.main import load_dotenv

from .logging import logger


class Features:
    disable_member_join_logging: bool = False
    disable_role_add_logging_for_recent_joiners: bool = False


class Roles:
    administrator: int
    moderator: int
    nerds: int
    birthday: int
    helpers: int
    rules: int
    timeout: int
    mute: int
    deals: int

    def __getitem__(self, key):
        return getattr(self, key)


class Channels:
    offtopic: int
    modlogs: int
    private_logs: int
    public_logs: int
    reaction_roles: int
    reports: int
    support: int
    deals: int
    rules: int
    general: int

    def __getitem__(self, key):
        return getattr(self, key)


class Config:
    def __init__(self):
        load_dotenv()

        self.guild_id = int(os.environ.get("MAIN_GUILD_ID"))
        self.guild_owner_id = int(os.environ.get("GUILD_OWNER_ID"))

        if self.guild_id is None:
            self.setup_error("MAIN_GUILD_ID")

        if self.guild_owner_id is None:
            self.setup_error("GUILD_OWNER_ID")

        if os.environ.get("LOGGING_WEBHOOK_URL") is not None:
            logger.info("Discord webhook logging is ENABLED!")
        else:
            logger.info("Discord webhook logging is DISABLED!")

        self.dev = os.environ.get("DEV") is not None

        self.roles = Roles()
        self.channels = Channels()
        self.features = Features()

        with open('config.json') as f:
            data = json.load(f)
            for k, v in data['roles'].items():
                setattr(self.roles, k, v)
            for k, v in data['channels'].items():
                setattr(self.channels, k, v)
            for k, v in data['features'].items():
                setattr(self.features, k, v)

        logger.info(
            f"Bloo will be running in: {self.guild_id} in \033[1m{'DEVELOPMENT' if self.dev else 'PRODUCTION'}\033[0m mode")
        logger.info(f"Bot owned by: {self.guild_owner_id}")

    def setup_warning(self, k: str):
        logger.warn(
            '.env file does not have key {}. Some features may not function as intended.'.format(k))

    def setup_error(self, k: str):
        logger.error(
            '.env file is not correctly set up! Missing key {}'.format(k))
        exit(1)


cfg = Config()
