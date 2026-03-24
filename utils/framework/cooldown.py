from discord.ext import commands


class MessageTextBucket(commands.BucketType):
    custom = 7

    def get_key(self, text):
        return text

    def __call__(self, msg):
        return self.get_key(msg)
