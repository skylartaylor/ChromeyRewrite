import discord
from discord import app_commands
from discord.ext import commands

from data.services import guild_service
from utils import cfg, ChromeyContext, transform_context
from utils.framework import admin_and_up


class AutoMod(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    automod = app_commands.Group(name="automod", description="Manage Discord AutoMod integration", guild_ids=[cfg.guild_id])

    @automod.command(description="Show current AutoMod rules")
    @admin_and_up()
    @transform_context
    async def status(self, ctx: ChromeyContext):
        """Show current AutoMod rules"""
        await ctx.defer(ephemeral=True)
        rules = await ctx.guild.fetch_auto_moderation_rules()
        if not rules:
            await ctx.respond_or_edit(content="No AutoMod rules configured.", ephemeral=True)
            return

        embed = discord.Embed(title="AutoMod Rules", color=discord.Color.blurple())
        for rule in rules:
            status = "Enabled" if rule.enabled else "Disabled"
            trigger_type = str(rule.trigger.type).replace("AutoModRuleTriggerType.", "")
            keyword_count = 0
            if rule.trigger.keyword_filter:
                keyword_count = len(rule.trigger.keyword_filter)
            embed.add_field(
                name=f"{rule.name} ({status})",
                value=f"Type: {trigger_type}\nKeywords: {keyword_count}",
                inline=False
            )
        await ctx.respond_or_edit(embed=embed, ephemeral=True)

    @automod.command(description="Sync bot filter words to Discord AutoMod")
    @admin_and_up()
    @transform_context
    async def sync(self, ctx: ChromeyContext):
        """Push the bot's filter word list to Discord AutoMod as a keyword filter rule"""
        await ctx.defer(ephemeral=True)

        # Get all filter words from the bot's database
        db_guild = guild_service.get_guild()
        filter_words = [fw.word for fw in db_guild.filter_words if not fw.silent_filter]

        if not filter_words:
            await ctx.respond_or_edit(content="No filter words to sync.", ephemeral=True)
            return

        # Discord AutoMod has a limit of 1000 keywords per rule
        # and each keyword max 60 chars
        filter_words = [w[:60] for w in filter_words[:1000]]

        # Check if we already have a rule named "Bloo Filter Sync"
        rules = await ctx.guild.fetch_auto_moderation_rules()
        existing_rule = None
        for rule in rules:
            if rule.name == "Bloo Filter Sync":
                existing_rule = rule
                break

        trigger = discord.AutoModTrigger(
            type=discord.AutoModRuleTriggerType.keyword,
            keyword_filter=filter_words,
        )

        actions = [
            discord.AutoModRuleAction(
                type=discord.AutoModRuleActionType.block_message,
            ),
        ]

        if existing_rule:
            await existing_rule.edit(
                trigger=trigger,
                actions=actions,
                enabled=True,
                reason="Synced from Bloo filter list"
            )
            await ctx.send_success(
                f"Updated AutoMod rule with {len(filter_words)} keywords.",
                delete_after=10
            )
        else:
            await ctx.guild.create_auto_moderation_rule(
                name="Bloo Filter Sync",
                event_type=discord.AutoModRuleEventType.message_send,
                trigger=trigger,
                actions=actions,
                enabled=True,
                reason="Synced from Bloo filter list"
            )
            await ctx.send_success(
                f"Created AutoMod rule with {len(filter_words)} keywords.",
                delete_after=10
            )


async def setup(bot):
    await bot.add_cog(AutoMod(bot))
