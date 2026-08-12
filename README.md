# Discord Reaction Role Script

A small, locally-run Python script that finds users who reacted to a specified
Discord message and either adds or removes a specified role from those users.

## What it does

- Accepts/configures:
  - Discord Server ID
  - Discord Message ID
  - Discord Role ID
  - Action: `ADD` or `REMOVE`
- Reads all reactions on the target message.
- Finds unique non-bot users who reacted.
- Adds or removes the target role.
- Skips users who already have/do not have the role, as appropriate.
- Logs successful, skipped and failed operations.
- Uses environment variables for the bot token and IDs.
- Runs locally from the command line.
- Does not run as a continuously-running bot.

## Requirements

- Python 3.10+
- A Discord bot added to the target server.
- Bot permissions:
  - View Channel
  - Read Message History
  - Manage Roles
- The target role must be below the bot's highest role in the server role hierarchy.

## Setup

### 1. Create a Discord bot

Create an application/bot in the Discord Developer Portal and copy its bot token.

Do **not** put the token in this repository or share it with anyone.

Invite the bot to your server with the required permissions.

### 2. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 3. Configure environment variables

Copy `.env.example` to `.env` or export the variables directly in your shell.

Required:

```text
DISCORD_BOT_TOKEN=your_bot_token
DISCORD_SERVER_ID=123456789012345678
DISCORD_MESSAGE_ID=123456789012345678
DISCORD_ROLE_ID=123456789012345678
ACTION=ADD
```

Optional:

```text
DISCORD_CHANNEL_ID=123456789012345678
```

`DISCORD_CHANNEL_ID` is recommended for large servers because it avoids
checking multiple channels to find the message.

### 4. Run

```bash
python reaction_role.py
```

For removal:

```text
ACTION=REMOVE
```

Run the script again.

## Example

If five members reacted to the target message and `ACTION=ADD`, the script
will attempt to give the configured role to those five members.

If a member already has the role, the script logs `SKIP` rather than failing.

If `ACTION=REMOVE`, only members who currently have the role are changed.

## Security

- Bot credentials are read from environment variables.
- `.env` is ignored by Git.
- Never commit a real Discord bot token.
- Never use a normal Discord user token. Discord prohibits self-bots/
  automating normal user accounts.

## Limitations / interpretation

This implementation follows the supplied task's explicit requirements for
users who reacted to a Discord message. It processes all reactions on that
message; it does not interpret Discord Poll votes as reactions.

For a Discord Poll-specific implementation, the requirements should specify
the poll answer/options to use for selecting voters.

## GitHub submission

Create a public repository, for example:

`discord-reaction-role-script`

Upload:
- `reaction_role.py`
- `requirements.txt`
- `.env.example`
- `.gitignore`
- `README.md`

Then submit the public repository URL.

## Demo video

For the requested demo:
1. Create a temporary/test Discord server.
2. Create a role below the bot's role.
3. Post a test message.
4. Have two test accounts react.
5. Set `ACTION=ADD` and run the script.
6. Show the role being added.
7. Set `ACTION=REMOVE` and run it again.
8. Show the role being removed.
9. Show the terminal logs.

Do not show your real bot token in the recording.
