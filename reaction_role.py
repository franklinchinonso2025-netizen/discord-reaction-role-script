#!/usr/bin/env python3
"""
Discord Reaction Role Script
----------------------------
Run locally from the command line.

The script reads configuration from environment variables and can:
  - find every user who reacted to a specified Discord message
  - ADD or REMOVE one specified role for those users
  - log every successful/skipped/failed operation

Important:
  - This uses a Discord BOT account, not a normal user account/self-bot.
  - The bot must have View Channel, Read Message History and Manage Roles.
  - The target role must be lower in the server role hierarchy than the bot's
    highest role.
"""

import asyncio
import logging
import os
import sys

import discord


def required_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def parse_positive_int(name: str) -> int:
    raw = required_env(name)
    try:
        value = int(raw)
    except ValueError as exc:
        raise RuntimeError(f"{name} must be an integer.") from exc
    if value <= 0:
        raise RuntimeError(f"{name} must be greater than 0.")
    return value


def setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
    )


async def get_reacted_user_ids(message: discord.Message) -> set[int]:
    """Return unique user IDs from every reaction on the message."""
    user_ids: set[int] = set()

    for reaction in message.reactions:
        logging.info(
            "Reading reaction %s (%s users)...",
            str(reaction.emoji),
            reaction.count,
        )

        async for user in reaction.users(limit=None):
            if not user.bot:
                user_ids.add(user.id)

    return user_ids


async def process() -> None:
    token = required_env("DISCORD_BOT_TOKEN")
    guild_id = parse_positive_int("DISCORD_SERVER_ID")
    message_id = parse_positive_int("DISCORD_MESSAGE_ID")
    role_id = parse_positive_int("DISCORD_ROLE_ID")

    action = required_env("ACTION").strip().upper()
    if action not in {"ADD", "REMOVE"}:
        raise RuntimeError("ACTION must be ADD or REMOVE.")

    intents = discord.Intents.none()
    intents.guilds = True

    client = discord.Client(intents=intents)

    try:
        await client.login(token)
        guild = client.get_guild(guild_id)
        if guild is None:
            guild = await client.fetch_guild(guild_id)

        channel = await find_channel_for_message(guild, message_id)
        if channel is None:
            raise RuntimeError(
                "Could not find the message. Set the correct channel permissions "
                "and verify the message ID."
            )

        message = await channel.fetch_message(message_id)
        role = guild.get_role(role_id) or await guild.fetch_role(role_id)

        if role.is_default():
            raise RuntimeError("The @everyone role cannot be managed.")

        me = guild.me
        if me is None:
            me = await guild.fetch_member(client.user.id)

        if not me.guild_permissions.manage_roles:
            raise RuntimeError("The bot needs the Manage Roles permission.")

        if role >= me.top_role:
            raise RuntimeError(
                "The target role must be BELOW the bot's highest role in "
                "Server Settings > Roles."
            )

        user_ids = await get_reacted_user_ids(message)
        logging.info("Found %d unique non-bot reactor(s).", len(user_ids))

        success = 0
        skipped = 0
        failed = 0

        for user_id in sorted(user_ids):
            try:
                member = guild.get_member(user_id)
                if member is None:
                    member = await guild.fetch_member(user_id)

                has_role = role in member.roles

                if action == "ADD":
                    if has_role:
                        logging.info("SKIP %s (%s): already has %s",
                                     member.id, member, role.name)
                        skipped += 1
                        continue
                    await member.add_roles(role, reason="Reaction-role script")
                    logging.info("ADD  %s (%s) -> %s", member.id, member, role.name)
                else:
                    if not has_role:
                        logging.info("SKIP %s (%s): does not have %s",
                                     member.id, member, role.name)
                        skipped += 1
                        continue
                    await member.remove_roles(role, reason="Reaction-role script")
                    logging.info("REMOVE %s (%s) -> %s",
                                 member.id, member, role.name)

                success += 1

            except discord.Forbidden as exc:
                failed += 1
                logging.error("FORBIDDEN %s: %s", user_id, exc)
            except discord.HTTPException as exc:
                failed += 1
                logging.error("HTTP ERROR %s: %s", user_id, exc)
            except Exception as exc:
                failed += 1
                logging.exception("FAILED %s: %s", user_id, exc)

        logging.info(
            "Finished: action=%s | success=%d | skipped=%d | failed=%d",
            action, success, skipped, failed
        )
    finally:
        await client.close()


async def find_channel_for_message(
    guild: discord.Guild, message_id: int
) -> discord.abc.Messageable | None:
    """
    Try guild text/news/forum channels until the target message is found.

    For large servers, set DISCORD_CHANNEL_ID to avoid scanning channels.
    """
    channel_id = os.getenv("DISCORD_CHANNEL_ID")
    if channel_id:
        try:
            channel = guild.get_channel(int(channel_id))
            if channel is None:
                channel = await guild.fetch_channel(int(channel_id))
            return channel
        except (ValueError, discord.HTTPException, discord.Forbidden):
            return None

        # Fetch the channel list explicitly because fetch_guild()
    # does not necessarily populate the full channel cache.
    try:
        fetched_channels = await guild.fetch_channels()
    except (discord.Forbidden, discord.HTTPException):
        fetched_channels = guild.channels

    candidates = [
        channel for channel in fetched_channels
        if isinstance(
            channel,
            (
                discord.TextChannel,
                discord.NewsChannel,
                discord.ForumChannel,
            ),
        )
  ]

    for channel in candidates:
        try:
            await channel.fetch_message(message_id)
            return channel
        except discord.NotFound:
            continue
        except (discord.Forbidden, discord.HTTPException):
            continue

    return None


def main() -> None:
    setup_logging()
    try:
        asyncio.run(process())
    except KeyboardInterrupt:
        logging.info("Stopped by user.")
        sys.exit(130)
    except Exception as exc:
        logging.error("%s", exc)
        sys.exit(1)


if __name__ == "__main__":
    main()
