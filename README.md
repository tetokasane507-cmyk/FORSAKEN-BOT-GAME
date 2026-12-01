# FORSAKEN BOT GAME

An independent Discord bot for Forsaken-inspired multiplayer matches.

## GitHub repository secrets
- `DISCORD_BOT_TOKEN`: your Discord bot token.
- `OWNER_ID`: your numeric Discord user ID. Only this user can start or end rounds.

## Language settings
Players can use `/language` to select English or Español. The preference is saved in `forsaken_data.sqlite3` and restored after restarts when that database file is kept on persistent storage.

## Current starter build
- Lobby for up to 8 players.
- Randomly assigns one Killer and the remaining players as Survivors.
- Character selection with role validation.
- Private ability instructions and localized private responses.
- Killer `/attack` command with a Survivor target selector.
- Public attack announcements and health bars (English, shared with everyone).
- Guest 1337 `/block` and `/punch` counterattack with a 3-second Killer stun.
- Basic match status and Owner controls.

## Important limitations
This is a starter implementation, not a complete recreation yet. Unique abilities and character-specific cooldowns for the other characters, advanced combat rules, persistent match statistics, and full localization of all character-specific descriptions still need to be implemented.

The language database uses SQLite. GitHub Actions runners are temporary: the database file is lost when a runner is discarded. For language preferences to persist across restarts, host the bot on an always-on service with a persistent disk/volume. GitHub Actions is not reliable 24/7 hosting.
