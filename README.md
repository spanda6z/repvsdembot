# REP vs DEM Telegram Bot

Telegram community management bot for the REP vs DEM project.

## Version 1 scope

- REP and DEM buy alerts with the shared REP vs DEM banner attached to every alert.
- Group moderation: anti-spam rate limiting, scam-phrase and untrusted-link filtering, warnings, temporary mutes, bans and unbans.
- Two-step join verification: human-check challenge followed by explicit acceptance of group rules.
- Admin-created keyword replies, saved persistently in SQLite.
- Automatic deletion of Telegram join and leave service messages.
- Admin-only commands.

The biggest-buy competition is deferred. There are no whale alerts, price alerts, or unrelated monitoring features.

## Requirements

- Python 3.11+
- Telegram bot token from BotFather
- Bot added to the target group as an administrator with permission to delete messages and restrict members
- A persistent disk for SQLite if hosted on a platform with ephemeral filesystems
- A Solana indexing provider for live buy-alert detection

## Local setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Set BOT_TOKEN, GROUP_ID, and ADMIN_IDS in .env, then start with `python -m app`.

Never commit .env or expose the bot token.

## Required buy-alert banner asset

Place the supplied banner image in the repository at `assets/buy-alert-banner.png`.

The bot sends that image as a Telegram photo with each verified REP or DEM buy alert as its caption. The file must be committed to the repository so it is included in the Railway deployment. If the image is missing, the alert sender raises a clear file-not-found error rather than silently sending a text-only alert.

## Admin commands

Use these in the configured group. Most commands act on the message you reply to.

- `/id` — show group and your Telegram user ID
- `/warn` — issue a warning; the third warning triggers a 10-minute mute (warning counts reset when the bot restarts)
- `/mute [minutes]` — mute a replied-to member
- `/unmute` — restore normal group messaging permissions
- `/ban` — ban a replied-to member
- `/unban USER_ID` — unban a member
- `/filter_add keyword | response` — save or replace a keyword reply
- `/filter_remove keyword` — remove a saved keyword reply
- `/filter_list` — list custom keyword replies

Custom keyword filters are created by admins (not hardcoded) and stored in SQLite. Admins can manage them in a private DM; replies trigger in the configured group when a member sends the exact keyword as their message. Alert and group settings are also stored in SQLite.

## Join verification

New members are restricted, then must pass a simple math challenge and accept the group rules. Members who do not finish before the configured timeout are removed. Telegram join/leave service messages are deleted.

The bot must be an administrator with the required permissions. Test verification in a private test group before using it in the main community.

## Buy alerts: integration status

The buy-alert publisher validates the REP/DEM event details and attaches `assets/buy-alert-banner.png` to every alert it sends. Live buy detection is not active until a Solana indexing provider and its credentials are selected and connected.

The provider integration must decode successful swap transactions and verify that the swap acquired the configured REP or DEM mint. Raw SPL token transfers, failed transactions, sells, and liquidity operations must not be reported as buys. Do not manually fabricate buy events.

## Deployment notes

- Set all environment variables in the host's secret/environment settings.
- Mount persistent storage for DATABASE_PATH or use a managed database before running multiple replicas.
- Run one polling instance per bot token.
- Verify that the bot can delete messages and restrict members before enabling moderation in the production group.