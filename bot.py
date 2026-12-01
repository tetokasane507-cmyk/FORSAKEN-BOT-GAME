import os
import random
import asyncio
import sqlite3
from dataclasses import dataclass, field
from typing import Optional

import discord
from discord import app_commands
from discord.ext import commands

TOKEN = os.getenv("DISCORD_BOT_TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID", "0"))
MAX_PLAYERS = 8

SURVIVORS = {
    "Noob": "Survivalist", "007n7": "Survivalist", "Veeronica": "Survivalist",
    "Shedletsky": "Sentinel", "Guest 1337": "Sentinel", "Two Time": "Sentinel",
    "Chance": "Sentinel", "Jane Doe": "Sentinel",
    "Elliot": "Support", "Dusekkar": "Support", "Builderman": "Support",
    "Taph": "Support", "Helperbot": "Support",
}
KILLERS = {
    "Slasher": "Killer", "c00lkidd": "Killer", "John Doe": "Killer",
    "Noli": "Killer", "1x1x1x1": "Killer", "Guest 666": "Killer",
    "Nosferatu": "Killer", "Azure": "Killer",
}
CHARACTER_ABILITIES = {
    "Slasher": ["Slash", "Behead", "Gashing Wound", "Raging Pace"],
    "c00lkidd": ["Tag", "Corrupt Nature", "Walkspeed Override", "Pizza Delivery"],
    "John Doe": ["Slash", "Corrupt Energy", "Digital Footprint", "404 Error"],
    "Noli": ["Stab", "Void Rush", "Nova", "Observant"],
    "1x1x1x1": ["Slash", "Mass Infection", "Entanglement", "Unstable Eye", "Rejuvenate the Rotten"],
    "Guest 666": ["Carving Slash", "Eviscerate", "Demonic Pursuit", "Infernal Cry", "Blood Rush", "Blood Hunt"],
    "Nosferatu": ["Lacerate", "Bloodhook", "Cataclysm", "Hunter's Feast", "Ascension"],
    "Azure": ["Perforating", "Seeker Bulb", "Stigmatize", "Enstrangle", "Inflorescence", "Unearthing"],
    "Noob": ["Bloxy Cola", "Slateskin Potion", "Ghostburger"],
    "007n7": ["Clone", "C00lgui", "Inject"],
    "Veeronica": ["Vandalism", "Sk8", "Sk8 Trick", "Broadcast", "Activate Battery"],
    "Shedletsky": ["Slash", "Fried Chicken"],
    "Guest 1337": ["Block", "Charge", "Punch"],
    "Two Time": ["Sacrificial Dagger", "Crouch", "Pray", "Ritual"],
    "Chance": ["Coin Flip", "One Shot", "Reroll", "Hat Fix"],
    "Jane Doe": ["Crystal Pitch", "Hatchet"],
    "Elliot": ["Pizza Throw", "Rush Hour"],
    "Dusekkar": ["Spawn Protection", "Plasma Beam"],
    "Builderman": ["Sentry Construction", "Dispenser Construction", "Carry"],
    "Taph": ["Tripwire", "Subspace Tripmine"],
    "Helperbot": ["Radar", "Pulse", "Inspire"],
}
CHARACTERS = list(SURVIVORS) + list(KILLERS)

@dataclass
class Player:
    member: discord.Member
    role: str = "waiting"
    character: Optional[str] = None
    hp: int = 100
    blocking_until: float = 0.0
    punch_until: float = 0.0
    stunned_until: float = 0.0
    cooldowns: dict = field(default_factory=dict)
    alive: bool = True

@dataclass
class Game:
    channel_id: int
    players: dict = field(default_factory=dict)
    active: bool = False
    killer_id: Optional[int] = None
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)

games: dict[int, Game] = {}

# Per-user language preferences are stored in SQLite.
DB_PATH = os.getenv("DATABASE_PATH", "forsaken_data.sqlite3")

def init_database():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS user_languages (
                user_id INTEGER PRIMARY KEY,
                language TEXT NOT NULL CHECK(language IN ('en', 'es'))
            )
        """)

def get_language(user_id: int) -> str:
    with sqlite3.connect(DB_PATH) as conn:
        row = conn.execute(
            "SELECT language FROM user_languages WHERE user_id = ?", (user_id,)
        ).fetchone()
    return row[0] if row else "en"

def set_language(user_id: int, language: str):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            INSERT INTO user_languages (user_id, language) VALUES (?, ?)
            ON CONFLICT(user_id) DO UPDATE SET language = excluded.language
        """, (user_id, language))

TRANSLATIONS = {
    "This target menu belongs to the Killer.": "Este menú de objetivos pertenece al Killer.",
    "That Survivor is no longer in the match. You lost your attack.": "Ese Survivor ya no está en la partida. Perdiste tu ataque.",
    "Attack resolved.": "Ataque resuelto.",
    "Block successful! Quickly use `/punch` to counterattack.": "¡Bloqueo exitoso! Usa `/punch` rápidamente para contraatacar.",
    "A round is already in progress.": "Ya hay una ronda en curso.",
    "You are already in the lobby.": "Ya estás en la sala.",
    "The lobby is full. Maximum 8 players.": "La sala está llena. Máximo 8 jugadores.",
    "You are not in the lobby.": "No estás en la sala.",
    "You left the lobby/match.": "Saliste de la sala/partida.",
    "Only the Owner can start the round.": "Solo el Owner puede iniciar la ronda.",
    "A round is already active.": "Ya hay una ronda activa.",
    "At least 2 players are required to start.": "Se necesitan al menos 2 jugadores para iniciar.",
    "You are not in an active match.": "No estás en una partida activa.",
    "That character does not match your role.": "Ese personaje no corresponde a tu rol.",
    "That character has already been selected.": "Ese personaje ya fue elegido.",
    "Only the Killer in an active round can use this.": "Solo el Killer de una ronda activa puede usar esto.",
    "Choose your Killer first using `/select`.": "Primero elige tu Killer con `/select`.",
    "There are no Survivors available.": "No quedan Survivors disponibles.",
    "Only Guest 1337 can use `/block` during a round.": "Solo Guest 1337 puede usar `/block` durante una ronda.",
    "Only Guest 1337 can use `/punch`.": "Solo Guest 1337 puede usar `/punch`.",
    "You do not have an active counterattack window. Use `/block` first.": "No tienes una oportunidad de contraataque activa. Usa `/block` primero.",
    "There is no available Killer.": "No hay un Killer disponible.",
    "You do not have a character selected in an active round.": "No tienes un personaje seleccionado en una ronda activa.",
    "There is no active round.": "No hay una ronda activa.",
    "Only the Owner can end the round.": "Solo el Owner puede finalizar la ronda.",
    "The round was ended by the Owner.": "El Owner finalizó la ronda.",
    "Your language has been changed to **English**.": "Tu idioma se cambió a **English**.",
    "Your language has been changed to **Spanish**.": "Tu idioma se cambió a **Español**.",
}

def localize(user_id: int, text: str) -> str:
    if get_language(user_id) != "es":
        return text
    if text in TRANSLATIONS:
        return TRANSLATIONS[text]
    fragments = sorted(TRANSLATIONS.items(), key=lambda item: len(item[0]), reverse=True)
    for english, spanish in fragments:
        text = text.replace(english, spanish)
    text = text.replace(" seconds.", " seconds.")
    text = text.replace("You are stunned for", "Estás stuneado durante")
    text = text.replace("Your attack is on cooldown:", "Tu ataque está en cooldown:")
    text = text.replace("Attack is on cooldown:", "El ataque está en cooldown:")
    text = text.replace("Block is on cooldown:", "El bloqueo está en cooldown:")
    text = text.replace("You are blocking for", "Estás bloqueando durante")
    text = text.replace("If the Killer attacks you, quickly use", "Si el Killer te ataca, usa rápidamente")
    text = text.replace("Select your target:", "Select your target:")
    text = text.replace("You selected", "Elegiste")
    text = text.replace("Your commands:", "Your commands:")
    text = text.replace("Ability reminders will only be visible to you.", "Los recordatorios de habilidades solo serán visibles para ti.")
    text = text.replace("Ability command reminders are private to you.", "Los recordatorios de comandos de habilidades son privados para ti.")
    text = text.replace("your abilities", "tus habilidades")
    text = text.replace("Match status", "Estado de la partida")
    text = text.replace("Active round:", "Ronda activa:")
    text = text.replace("Players:", "Jugadores:")
    text = text.replace("Yes", "Sí")
    text = text.replace("Killer not selected", "Killer not selected")
    text = text.replace("Survivor not selected", "Survivor not selected")
    return text

def game_for(interaction: discord.Interaction) -> Game:
    return games.setdefault(interaction.guild_id, Game(channel_id=interaction.channel_id))

def hp_bar(hp: int) -> str:
    filled = max(0, min(10, round(hp / 10)))
    return "🟥" * filled + "⬛" * (10 - filled)

def remaining(until: float) -> float:
    return max(0.0, until - asyncio.get_running_loop().time())

async def public(interaction: discord.Interaction, content: str):
    await interaction.channel.send(content)

async def private(interaction: discord.Interaction, content: str):
    content = localize(interaction.user.id, content)
    if interaction.response.is_done():
        await interaction.followup.send(content, ephemeral=True)
    else:
        await interaction.response.send_message(content, ephemeral=True)

class SurvivorTargetSelect(discord.ui.Select):
    def __init__(self, game: Game, killer_id: int):
        options = []
        for uid, p in game.players.items():
            if p.role == "survivor" and p.alive:
                label = p.character or p.member.display_name
                options.append(discord.SelectOption(label=label[:100], value=str(uid),
                                                    description=f"{p.member.display_name} · {p.hp}/100 HP"[:100]))
        super().__init__(placeholder="Select the Survivor you want to attack", min_values=1,
                         max_values=1, options=options[:25])
        self.game = game
        self.killer_id = killer_id

    async def callback(self, interaction: discord.Interaction):
        if interaction.user.id != self.killer_id:
            return await private(interaction, "This target menu belongs to the Killer.")
        game = self.game
        killer = game.players.get(self.killer_id)
        target = game.players.get(int(self.values[0]))
        if not game.active or not killer or not target or not target.alive or target.role != "survivor":
            return await private(interaction, "That Survivor is no longer in the match. You lost your attack.")
        now = asyncio.get_running_loop().time()
        if remaining(killer.stunned_until) > 0:
            return await private(interaction, f"You are stunned for {remaining(killer.stunned_until):.1f} seconds.")
        if remaining(killer.cooldowns.get("attack", 0)) > 0:
            return await private(interaction, f"Your attack is on cooldown: {remaining(killer.cooldowns['attack']):.1f} seconds.")
        killer.cooldowns["attack"] = now + 3
        if target.character == "Guest 1337" and remaining(target.blocking_until) > 0:
            target.blocking_until = 0
            target.punch_until = now + 3
            await interaction.response.edit_message(content="Attack resolved.", view=None)
            await interaction.channel.send(
                f"🛡️ **{target.member.display_name} blocked the Killer's attack.**"
            )
            await interaction.followup.send(
                localize(interaction.user.id, "Block successful! Quickly use `/punch` to counterattack."),
                ephemeral=True
            )
            return
        damage = 25
        target.hp = max(0, target.hp - damage)
        if target.hp == 0:
            target.alive = False
        await interaction.response.edit_message(content="Attack resolved.", view=None)
        await interaction.channel.send(
            f"⚔️ **The Killer attacked {target.member.display_name}.**\n"
            f"HP: **{target.hp}/100**\n{hp_bar(target.hp)}"
        )
        await check_winner(interaction.channel, game)

class AttackView(discord.ui.View):
    def __init__(self, game: Game, killer_id: int):
        super().__init__(timeout=30)
        self.add_item(SurvivorTargetSelect(game, killer_id))

async def check_winner(channel, game: Game):
    survivors = [p for p in game.players.values() if p.role == "survivor" and p.alive]
    if not survivors:
        game.active = False
        await channel.send("🏆 **The Killer won the round.**")
    elif game.killer_id not in game.players or not game.players[game.killer_id].alive:
        game.active = False
        await channel.send("🏆 **The Survivors won the round!**")

class ForsakenBot(commands.Bot):
    async def setup_hook(self):
        await self.tree.sync()

intents = discord.Intents.default()
intents.members = True
bot = ForsakenBot(command_prefix="!", intents=intents)

@bot.event
async def on_ready():
    print(f"Connected as {bot.user}.")

@bot.tree.command(name="language", description="Change your language")
@app_commands.choices(language=[
    app_commands.Choice(name="English", value="en"),
    app_commands.Choice(name="Español", value="es"),
])
async def language(interaction: discord.Interaction, language: app_commands.Choice[str]):
    set_language(interaction.user.id, language.value)
    if language.value == "es":
        await private(interaction, "Your language has been changed to **Spanish**.")
    else:
        await private(interaction, "Your language has been changed to **English**.")

@bot.tree.command(name="join", description="Join the Forsaken lobby")
async def join(interaction: discord.Interaction):
    game = game_for(interaction)
    if game.active:
        return await private(interaction, "A round is already in progress.")
    if interaction.user.id in game.players:
        return await private(interaction, "You are already in the lobby.")
    if len(game.players) >= MAX_PLAYERS:
        return await private(interaction, "The lobby is full. Maximum 8 players.")
    game.players[interaction.user.id] = Player(member=interaction.user)
    await private(interaction, f"You joined the lobby. Players: {len(game.players)}/8.")

@bot.tree.command(name="leave", description="Leave the lobby or match")
async def leave(interaction: discord.Interaction):
    game = game_for(interaction)
    if interaction.user.id not in game.players:
        return await private(interaction, "You are not in the lobby.")
    del game.players[interaction.user.id]
    await private(interaction, "You left the lobby/match.")
    if game.active:
        await check_winner(interaction.channel, game)

@bot.tree.command(name="start_round", description="Start a round (Owner only)")
async def start_round(interaction: discord.Interaction):
    game = game_for(interaction)
    if interaction.user.id != OWNER_ID:
        return await private(interaction, "Only the Owner can start the round.")
    if game.active:
        return await private(interaction, "A round is already active.")
    if len(game.players) < 2:
        return await private(interaction, "At least 2 players are required to start.")
    ids = list(game.players)
    game.killer_id = random.choice(ids)
    for uid, p in game.players.items():
        p.role = "killer" if uid == game.killer_id else "survivor"
        p.character = None
        p.hp = 100
        p.alive = True
        p.blocking_until = p.punch_until = p.stunned_until = 0
        p.cooldowns.clear()
    game.active = True
    await interaction.response.send_message(
        f"🔪 **The round has started!**\nKiller selected: {game.players[game.killer_id].member.mention}\n"
        f"Players must choose a character using `/select`."
    )
    for uid, p in game.players.items():
        role_text = "KILLER" if p.role == "killer" else "SURVIVOR"
        try:
            await interaction.channel.send(
                f"**{p.member.display_name}**, your role is **{role_text}**. "
                f"Choose your character using `/select`."
            )
        except discord.HTTPException:
            pass

@bot.tree.command(name="select", description="Choose your character for this round")
@app_commands.choices(character=[app_commands.Choice(name=n, value=n) for n in CHARACTERS])
async def select_character(interaction: discord.Interaction, character: app_commands.Choice[str]):
    game = game_for(interaction)
    p = game.players.get(interaction.user.id)
    if not game.active or not p:
        return await private(interaction, "You are not in an active match.")
    valid = KILLERS if p.role == "killer" else SURVIVORS
    if character.value not in valid:
        return await private(interaction, "That character does not match your role.")
    if any(x.character == character.value and x.alive for x in game.players.values()):
        return await private(interaction, "That character has already been selected.")
    p.character = character.value
    desc = valid[character.value]
    ability_commands = "\\n".join(
        f"`/{ability.lower().replace(' ', '_').replace('-', '_').replace(chr(39), '')}`"
        for ability in CHARACTER_ABILITIES.get(character.value, [])
    )
    commands_text = ("/attack\\n" + ability_commands + "\\n/myabilities"
                     if p.role == "killer" else ability_commands + "\\n/myabilities")
    await private(interaction, f"You selected **{character.value}**.\\n{desc}\\n\\n**Your ability commands:**\\n{commands_text}\\n\\n"
                               "Ability reminders will only be visible to you.")

@bot.tree.command(name="attack", description="Attack a Survivor (Killer)")
async def attack(interaction: discord.Interaction):
    game = game_for(interaction)
    p = game.players.get(interaction.user.id)
    if not game.active or not p or p.role != "killer":
        return await private(interaction, "Only the Killer in an active round can use this.")
    if not p.character:
        return await private(interaction, "Choose your Killer first using `/select`.")
    if remaining(p.stunned_until) > 0:
        return await private(interaction, f"You are stunned for {remaining(p.stunned_until):.1f} seconds.")
    if remaining(p.cooldowns.get("attack", 0)) > 0:
        return await private(interaction, f"Attack is on cooldown: {remaining(p.cooldowns['attack']):.1f} seconds.")
    if not any(x.role == "survivor" and x.alive for x in game.players.values()):
        return await private(interaction, "There are no Survivors available.")
    await interaction.response.send_message("Select your target:", view=AttackView(game, interaction.user.id), ephemeral=True)

@bot.tree.command(name="block", description="Guest 1337: prepare to block")
async def block(interaction: discord.Interaction):
    game = game_for(interaction)
    p = game.players.get(interaction.user.id)
    if not game.active or not p or p.role != "survivor" or p.character != "Guest 1337":
        return await private(interaction, "Only Guest 1337 can use `/block` during a round.")
    now = asyncio.get_running_loop().time()
    if remaining(p.cooldowns.get("block", 0)) > 0:
        return await private(interaction, f"Block is on cooldown: {remaining(p.cooldowns['block']):.1f} seconds.")
    p.blocking_until = now + 4
    p.cooldowns["block"] = now + 8
    await private(interaction, localize(interaction.user.id, "You are blocking for 4 seconds. If the Killer attacks you, quickly use `/punch`."))

@bot.tree.command(name="punch", description="Guest 1337: counterattack after blocking")
async def punch(interaction: discord.Interaction):
    game = game_for(interaction)
    p = game.players.get(interaction.user.id)
    if not game.active or not p or p.role != "survivor" or p.character != "Guest 1337":
        return await private(interaction, "Only Guest 1337 can use `/punch`.")
    now = asyncio.get_running_loop().time()
    if remaining(p.punch_until) <= 0:
        return await private(interaction, "You do not have an active counterattack window. Use `/block` first.")
    killer = game.players.get(game.killer_id)
    if not killer or not killer.alive:
        return await private(interaction, "There is no available Killer.")
    p.punch_until = 0
    killer.stunned_until = now + 3
    await interaction.response.send_message(
        f"🥊 **{p.member.display_name} hit the Killer. The Killer is stunned for 3 seconds!**"
    )
    await interaction.followup.send(localize(interaction.user.id, "Counterattack successful! The Killer cannot attack or use abilities for 3 seconds."), ephemeral=True)

@bot.tree.command(name="myabilities", description="View your commands and abilities (private)")
async def myabilities(interaction: discord.Interaction):
    game = game_for(interaction)
    p = game.players.get(interaction.user.id)
    if not game.active or not p or not p.character:
        return await private(interaction, "You do not have a character selected in an active round.")
    ability_commands = ", ".join(
        f"`/{ability.lower().replace(' ', '_').replace('-', '_').replace(chr(39), '')}`"
        for ability in CHARACTER_ABILITIES.get(p.character, [])
    )
    base_commands = "`/attack`, " if p.role == "killer" else ""
    cmds = base_commands + ability_commands + ", `/myabilities`"
    await private(interaction, f"**{p.character} — your abilities**\\n{cmds}\\n"
                               "Ability command reminders are private to you.")

@bot.tree.command(name="status", description="View the round status")
async def status(interaction: discord.Interaction):
    game = game_for(interaction)
    if not game.active:
        return await private(interaction, "There is no active round.")
    lines = ["**Match status**"]
    for p in game.players.values():
        if p.role in ("killer", "survivor"):
            label = p.character or ("Killer not selected" if p.role == "killer" else "Survivor not selected")
            lines.append(f"{p.member.display_name} — {label} — {p.hp}/100 HP {'(out)' if not p.alive else ''}\n{hp_bar(p.hp)}")
    await interaction.response.send_message("\n".join(lines))

@bot.tree.command(name="round", description="View round information")
async def round_info(interaction: discord.Interaction):
    game = game_for(interaction)
    await private(interaction, f"Active round: **{'Yes' if game.active else 'No'}** · Players: **{len(game.players)}/8**")

@bot.tree.command(name="end_round", description="End the round (Owner only)")
async def end_round(interaction: discord.Interaction):
    game = game_for(interaction)
    if interaction.user.id != OWNER_ID:
        return await private(interaction, "Only the Owner can end the round.")
    if not game.active:
        return await private(interaction, "There is no active round.")
    game.active = False
    await interaction.response.send_message("The round was ended by the Owner.")
    game.players.clear()
    game.killer_id = None

init_database()

if not TOKEN:
    raise RuntimeError("DISCORD_BOT_TOKEN is not configured.")
if OWNER_ID == 0:
    raise RuntimeError("OWNER_ID must be configured with your Discord user ID.")
bot.run(TOKEN)
