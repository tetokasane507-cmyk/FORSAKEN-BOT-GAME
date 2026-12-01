# FORSAKEN BOT GAME

Character selector and `/myabilities` now display character-specific ability names for all 8 Killers and 13 Survivors, replacing generic ability1/ability2/ability3 labels.

**Important:** the named abilities are currently displayed as reminders/labels, not fully implemented slash-command actions. Their gameplay effects, cooldowns, damage/healing, status effects and target logic still need implementation. Guest 1337's `/block` and `/punch` remain the only character-specific ability actions currently implemented.

Other starter features: 8-player lobby, random Killer assignment, role-checked character selection, `/attack` selector, public health display, `/language` English/Spanish and Owner-only round controls.

Secrets: `DISCORD_BOT_TOKEN` and `OWNER_ID`. GitHub Actions is not 24/7 hosting and temporary runner storage does not preserve SQLite between discarded runs.
