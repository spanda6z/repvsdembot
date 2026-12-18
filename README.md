# REP vs DEM Telegram Bot

A modular Telegram community bot for the REP vs DEM project.

## Version 1 scope

- REP and DEM buy alerts (on-chain transaction decoding is an adapter integration; configure a supported Solana indexer before enabling live alerts).
- Group moderation: anti-spam, scam-link filtering, warnings, mutes and bans.
- Two-step join verification before members receive normal group permissions.
- Keyword filters for official project information.
- Automatic deletion of Telegram join/leave service messages.
- Admin-only configuration and moderation commands.

The biggest-buy competition is intentionally deferred. No whale alerts, price alerts, or unrelated features are included.

## Requirements

- Python 3.11+
- A Telegram bot token from BotFather
- The bot added to the target group as an administrator with permission to delete messages, restrict members, and invite users/manage topics as needed.
- A public HTTPS endpoint and a Solana indexing provider for production buy-alert delivery.

## Setup

1. Create a virtual environment and install dependencies:

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. Copy `.env.example` to `.env` and set the bot token, group ID, and admin user IDs.
3. Configure the official website, Telegram invite, X URL, and token mint addresses.
4. Run:

   ```bash
   python -m app
   ```

## Verification flow

New members are restricted immediately. They must pass:
1. A simple human-check challenge.
2. An explicit rules-acceptance button.

The bot then restores the configured member permissions. Ensure Telegram privacy/admin settings allow the bot to receive membership updates.

## Buy alerts

Buy alerts must be sourced from parsed Solana swap events, not raw token transfers. The decoder must distinguish swaps from transfers, failed transactions, liquidity operations, and sells. Configure the chosen indexer adapter before turning on live buy alerts. The bot must not label unverified token transfers as buys.

## Security

- Never commit `.env`, bot tokens, RPC keys, or webhook secrets.
- Keep the bot token and indexer credentials in the hosting provider's secret manager.
- Restrict bot admin commands to the configured Telegram admin IDs.
