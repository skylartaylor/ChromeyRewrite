import typing

import discord
from discord import app_commands
from discord.ext import commands

from data.services.guild_service import guild_service
from utils import cfg, ChromeyContext, transform_context
from utils.framework import PermissionsFailure, whisper
from utils.framework.permissions import gatekeeper


class Utilities(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.left_col_length = 17
        self.right_col_length = 80
        self.mod_only = ["ModUtils", "Filters", "ReactionRoles", "Admin"]
        self.nerd_only = ["ModActions", "Nerd", "Tags"]

    @app_commands.command(description="View all my cogs and commands.")
    @app_commands.guilds(cfg.guild_id)
    @app_commands.describe(commandname="Name of a specific command to get help for")
    @transform_context
    async def help(self, ctx: ChromeyContext, commandname: str = None):
        """Gets all my cogs and commands."""

        if not commandname:
            await ctx.respond('📬', ephemeral=True)
            header = "Get a detailed description for a specific command with `/help <command name>`\n"
            string = ""
            for cog_name in self.bot.cogs:
                cog = self.bot.cogs[cog_name]
                is_mod = gatekeeper.has(ctx.guild, ctx.author, 2)
                is_nerd = gatekeeper.has(ctx.guild, ctx.author, 1)

                cog_commands = cog.get_app_commands()
                if not cog_commands or (cog_name in self.mod_only and not is_mod):
                    continue
                elif not cog_commands or (cog_name in self.nerd_only and not is_nerd):
                    continue

                string += f"== {cog_name} ==\n"

                for command in cog_commands:
                    if isinstance(command, app_commands.Group):
                        spaces_left = ' ' * (self.left_col_length - len(command.name))
                        cmd_desc = command.description or "No description."
                        cmd_desc = cmd_desc[0:self.right_col_length] + "..." if len(cmd_desc) > self.right_col_length else cmd_desc
                        string += f"\t* {command.name}{spaces_left} :: {cmd_desc}\n"
                        for c in command.commands:
                            spaces_left = ' ' * (self.left_col_length - len(c.name) - 4)
                            sub_desc = c.description or "No description."
                            sub_desc = sub_desc[0:self.right_col_length] + "..." if len(sub_desc) > self.right_col_length else sub_desc
                            string += f"\t\t* {c.name}{spaces_left} :: {sub_desc}\n"
                    else:
                        spaces_left = ' ' * (self.left_col_length - len(command.name))
                        cmd_desc = command.description or "No description."
                        cmd_desc = cmd_desc[0:self.right_col_length] + "..." if len(cmd_desc) > self.right_col_length else cmd_desc
                        string += f"\t* {command.name}{spaces_left} :: {cmd_desc}\n"

                string += "\n"

            try:
                parts = string.split("\n")
                group_size = 25
                if len(parts) <= group_size:
                    await ctx.author.send(header + "\n```asciidoc\n" + "\n".join(parts[0:group_size]) + "```")
                else:
                    seen = 0
                    await ctx.author.send(header + "\n```asciidoc\n" + "\n".join(parts[seen:seen+group_size]) + "```")
                    seen += group_size
                    while seen < len(parts):
                        await ctx.author.send("```asciidoc\n" + "\n".join(parts[seen:seen+group_size]) + "```")
                        seen += group_size

            except Exception:
                raise commands.BadArgument("I tried to DM you but couldn't. Make sure your DMs are enabled.")

        else:
            command = self.bot.tree.get_command(commandname.lower(), guild=discord.Object(id=cfg.guild_id))
            if command:
                await ctx.respond('📬', ephemeral=True)
                if hasattr(command, 'cog') and command.cog:
                    if command.cog.qualified_name in self.mod_only and not gatekeeper.has(ctx.guild, ctx.author, 2):
                        raise commands.BadArgument("You don't have permission to view that command.")
                    elif command.cog.qualified_name in self.nerd_only and not gatekeeper.has(ctx.guild, ctx.author, 1):
                        raise commands.BadArgument("You don't have permission to view that command.")
                embed = await self.get_usage_embed(ctx, command)
                try:
                    await ctx.author.send(embed=embed)
                except Exception:
                    raise commands.BadArgument("I tried to DM you but couldn't. Make sure your DMs are enabled.")
            else:
                raise commands.BadArgument("Command not found.")

    @app_commands.command(description="View usage of a command")
    @app_commands.guilds(cfg.guild_id)
    @app_commands.describe(command_arg="Name of the command")
    @whisper
    @transform_context
    async def usage(self, ctx: ChromeyContext, command_arg: str):
        """Show usage of one command"""

        command_arg_split = command_arg.split()
        if len(command_arg_split) > 1:
            main_command = self.bot.tree.get_command(command_arg_split[0].lower(), guild=discord.Object(id=cfg.guild_id))
            if isinstance(main_command, app_commands.Group):
                sub_commands = [sc for sc in main_command.commands if command_arg.lower() in f"{main_command.name} {sc.name}"]
                if not sub_commands:
                    raise commands.BadArgument("Command not found.")
                command = sub_commands[0]
            else:
                raise commands.BadArgument("Command not found.")
        else:
            command = self.bot.tree.get_command(command_arg.lower(), guild=discord.Object(id=cfg.guild_id))
            if not command:
                raise commands.BadArgument("Command not found.")

        embed = await self.get_usage_embed(ctx, command)
        await ctx.respond(embed=embed, ephemeral=ctx.whisper)

    async def get_usage_embed(self, ctx: ChromeyContext, command):
        if hasattr(command, 'cog') and command.cog:
            if command.cog.qualified_name in self.mod_only and not gatekeeper.has(ctx.guild, ctx.author, 2):
                raise commands.BadArgument("You don't have permission to view that command.")
            elif command.cog.qualified_name in self.nerd_only and not gatekeeper.has(ctx.guild, ctx.author, 1):
                raise commands.BadArgument("You don't have permission to view that command.")

        if isinstance(command, app_commands.Group):
            embed = discord.Embed(title=f"/{command.name}")
            embed.description = f"{command.description or 'No description.'}\n\n**Subcommands:**\n```hs\n"
            for sub in command.commands:
                sub_args = ""
                for param in sub.parameters:
                    if not param.required:
                        sub_args += f"[{param.name}] "
                    else:
                        sub_args += f"<{param.name}> "
                embed.description += f"/{command.name} {sub.name} {sub_args}\n    \"{sub.description or 'No description.'}\"\n"
            embed.description += "```"
            embed.color = discord.Color.random()
            return embed

        args = ""
        for param in command.parameters:
            if not param.required:
                args += f"[{param.name}] "
            else:
                args += f"<{param.name}> "

        if hasattr(command, 'parent') and command.parent:
            embed = discord.Embed(title=f"/{command.parent.name} {command.name} {args}")
        else:
            embed = discord.Embed(title=f"/{command.name} {args}")

        embed.description = f"{command.description or 'No description.'}\n```hs\n"
        for param in command.parameters:
            embed.description += f"{param.name}: {param.type.name}{', optional' if not param.required else ''}\n    \"{param.description}\"\n"

        embed.description += "```"
        embed.color = discord.Color.random()
        return embed


async def setup(bot):
    await bot.add_cog(Utilities(bot))
