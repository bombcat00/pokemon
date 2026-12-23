from random import randint, random
import json
import os
import time
import requests
from datetime import datetime, timedelta

SAVE_FILE = "pokemon_save.json"

RARITY_WEIGHTS = {
    "dragon": 0.04, "ghost": 0.05, "psychic": 0.06,
    "fairy": 0.06, "steel": 0.07, "ice": 0.05,
}

RARITY_EXP_MULT = {"legendary": 3.0, "rare": 1.7, "common": 1.0}

COMMANDS = {
    "кормить": "feed", "играть": "play", "статус": "info",
    "картинка": "show_img", "достижения": "show_achievements",
    "атака": "attack_cmd",
}

FEED_INTERVAL_SEC = 60
FIGHTER_FEED_INTERVAL_SEC = 30
WIZARD_HP_GAIN = 40
BASE_HP_GAIN = 25


class Pokemon:
    pokemons = {}

    def __init__(self, pokemon_trainer):
        self.pokemon_trainer = pokemon_trainer
        self.pokemon_number = randint(1, 1000)

        data = self._fetch_pokemon_data()
        self.img = data["img"]
        self.name = data["name"]
        self.types = data["types"]
        self.base_experience = data["base_experience"] or 40
        self.is_legendary = data["is_legendary"]

        self.level = 1
        self.exp = 0
        self.hunger = 100
        self.achievements = []
        self.rarity = "common"

        self.hp = randint(50, 100)
        self.power = randint(10, 25)

        self.last_feed_dt = datetime.now()
        self.feed_interval_sec = FEED_INTERVAL_SEC
        self.last_play_ts = 0
        self.cooldown_sec = 60

        self._roll_rarity()
        Pokemon.pokemons[pokemon_trainer] = self

    def _fetch_pokemon_data(self):
        url = f"https://pokeapi.co/api/v2/pokemon/{self.pokemon_number}"
        try:
            r = requests.get(url, timeout=5)
            r.raise_for_status()
            data = r.json()
        except Exception:
            return self._fallback()

        img = data["sprites"]["other"]["home"]["front_default"] or ""
        name = data["forms"][0]["name"]
        types = [t["type"]["name"] for t in data["types"]]
        base_exp = data.get("base_experience") or 40

        is_legendary = False
        try:
            sr = requests.get(data["species"]["url"], timeout=5)
            sr.raise_for_status()
            j = sr.json()
            is_legendary = j.get("is_legendary", False) or j.get("is_mythical", False)
        except Exception:
            pass

        return {
            "img": img or self._fallback()["img"],
            "name": name, "types": types,
            "base_experience": base_exp, "is_legendary": is_legendary,
        }

    def _fallback(self):
        fb = ("https://encrypted-tbn0.gstatic.com/"
              "images?q=tbn:ANd9GcT5Eh0rFW04quLr4JBvSl5XdZKPEXRWq"
              "Pi1rGG-jHskArWBrdN0unjDjD6GWKIyhdjVHwndv64Qk5oVo"
              "ETA5rKBZWHgy_ssvC1DgHKbWQ&s=10")
        return {"img": fb, "name": "Pikachu", "types": ["normal"],
                "base_experience": 40, "is_legendary": False}

    def _roll_rarity(self):
        if self.is_legendary:
            self.rarity = "legendary"
            self.level += 5
            self.achievements.append("Легендарная поимка")
            return
        for t in self.types:
            if random() < RARITY_WEIGHTS.get(t, 0.15):
                self.rarity = "rare"
                self.level += 2
                self.achievements.append("Редкая поимка")
                return
        self.rarity = "common"

    def _exp_mult(self):
        return RARITY_EXP_MULT[self.rarity]

    def _cooldown_ok(self, last_ts):
        return time.time() - last_ts >= self.cooldown_sec

    def _level_up_check(self):
        while self.exp >= 100:
            self.exp -= 100
            self.level += 1
            self.hunger = max(0, self.hunger - 30)
            self.achievements.append(f"Уровень {self.level}")

    def feed(self):
        now = datetime.now()
        next_feed = self.last_feed_dt + timedelta(seconds=self.feed_interval_sec)

        if now < next_feed:
            return (f"{self.name} ещё не проголодался. "
                    f"Следующее кормление: {next_feed:%H:%M:%S}")

        self.last_feed_dt = now
        self.hp = min(100, self.hp + BASE_HP_GAIN)
        self.exp += int(10 * self._exp_mult())
        self._level_up_check()
        return (f"{self.name} покормлен! HP {self.hp}, "
                f"опыт {self.exp}/100, редкость {self.rarity}")

    def play(self):
        if not self._cooldown_ok(self.last_play_ts):
            return "Покемон устал. Подожди минуту."
        if self.hunger < 15:
            return "Покемон слишком голоден, чтобы играть. Покорми его!"
        self.last_play_ts = time.time()
        self.hunger -= 15
        self.exp += int(15 * self._exp_mult())
        self._level_up_check()
        return (f"{self.name} поиграл! Сытость {self.hunger}, "
                f"опыт {self.exp}/100, редкость {self.rarity}")

    def attack(self, enemy):
        if isinstance(enemy, Wizard):
            if randint(1, 5) == 1:
                return "Покемон-волшебник применил щит в сражении"

        if enemy.hp > self.power:
            enemy.hp -= self.power
            return (f"Сражение @{self.pokemon_trainer} "
                    f"с @{enemy.pokemon_trainer}\n"
                    f"Здоровье @{enemy.pokemon_trainer} теперь {enemy.hp}")
        else:
            enemy.hp = 0
            self._on_victory()
            return f"Победа @{self.pokemon_trainer} над @{enemy.pokemon_trainer}!"

    def _on_victory(self):
        self.level += 1
        self.power += 10
        self.achievements.append(f"Победа — уровень {self.level}")

    def heal(self):
        if self.hunger < 20:
            return "Слишком голоден, чтобы лечиться. Покорми покемона."
        self.hunger -= 20
        self.hp = min(100, self.hp + 30)
        return f"{self.name} восстановил здоровье! HP {self.hp}, сытость {self.hunger}"

    def info(self):
        ach = "\n".join(self.achievements) or "пока нет"
        return (f"Имя: {self.name}\n"
                f"Уровень: {self.level}\n"
                f"Опыт: {self.exp}/100\n"
                f"Сытость: {self.hunger}\n"
                f"HP: {self.hp}\n"
                f"Сила: {self.power}\n"
                f"Типы: {', '.join(self.types)}\n"
                f"Редкость: {self.rarity}\n"
                f"Достижения:\n{ach}")

    def show_img(self):
        return self.img

    def show_achievements(self):
        return "\n".join(self.achievements) or "Достижений пока нет"

    def attack_cmd(self):
        others = [t for t in Pokemon.pokemons if t != self.pokemon_trainer]
        if not others:
            return "Нет других тренеров для сражения."
        return f"Доступные цели: {', '.join(others)}. Напиши: атака <имя>"


class Wizard(Pokemon):
    def __init__(self, pokemon_trainer):
        super().__init__(pokemon_trainer)
        self.hp = randint(90, 130)
        self.power = randint(8, 18)

    def info(self):
        return f"У тебя покемон-волшебник\n{super().info()}"

    def feed(self):
        now = datetime.now()
        next_feed = self.last_feed_dt + timedelta(seconds=self.feed_interval_sec)

        if now < next_feed:
            return (f"{self.name} ещё не проголодался. "
                    f"Следующее кормление: {next_feed:%H:%M:%S}")

        self.last_feed_dt = now
        self.hp = min(100, self.hp + WIZARD_HP_GAIN)
        self.exp += int(10 * self._exp_mult())
        self._level_up_check()
        return (f"{self.name} покормлен! HP {self.hp}, "
                f"опыт {self.exp}/100, редкость {self.rarity}")

    def attack(self, enemy):
        return super().attack(enemy)


class Fighter(Pokemon):
    def __init__(self, pokemon_trainer):
        super().__init__(pokemon_trainer)
        self.hp = randint(50, 80)
        self.power = randint(20, 35)
        self.feed_interval_sec = FIGHTER_FEED_INTERVAL_SEC

    def info(self):
        return f"У тебя покемон-боец\n{super().info()}"

    def attack(self, enemy):
        super_boost = randint(5, 15)
        self.power += super_boost
        result = super().attack(enemy)
        self.power -= super_boost
        return result + f"\nБоец применил супер-атаку силой: {super_boost}"


def save_state():
    data = {}
    for trainer, p in Pokemon.pokemons.items():
        data[trainer] = {
            "class": type(p).__name__,
            "pokemon_number": p.pokemon_number,
            "level": p.level,
            "exp": p.exp,
            "hunger": p.hunger,
            "hp": p.hp,
            "power": p.power,
            "achievements": p.achievements,
            "rarity": p.rarity,
            "last_feed_ts": p.last_feed_dt.timestamp(),
            "feed_interval_sec": p.feed_interval_sec,
        }
    with open(SAVE_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_state():
    if not os.path.exists(SAVE_FILE):
        return
    with open(SAVE_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    for trainer, st in data.items():
        cls = {"Wizard": Wizard, "Fighter": Fighter}.get(st.get("class"), Pokemon)
        p = cls(trainer)
        p.level = st.get("level", 1)
        p.exp = st.get("exp", 0)
        p.hunger = st.get("hunger", 100)
        p.hp = st.get("hp", randint(50, 100))
        p.power = st.get("power", randint(10, 25))
        p.achievements = st.get("achievements", [])
        p.rarity = st.get("rarity", "common")
        ts = st.get("last_feed_ts", 0)
        p.last_feed_dt = datetime.fromtimestamp(ts) if ts else datetime.now()
        p.feed_interval_sec = st.get("feed_interval_sec", FEED_INTERVAL_SEC)


def handle_command(trainer, command_text):
    parts = command_text.strip().lower().split()
    cmd = parts[0]
    arg = parts[1] if len(parts) > 1 else None

    method_name = COMMANDS.get(cmd)
    if not method_name:
        return f"Неизвестная команда. Доступно: {', '.join(COMMANDS)}"
    if trainer not in Pokemon.pokemons:
        Pokemon(trainer)
    pokemon = Pokemon.pokemons[trainer]

    if method_name == "attack_cmd" and arg:
        target = arg.lstrip("@")
        if target not in Pokemon.pokemons:
            return f"Тренер @{target} не найден."
        enemy = Pokemon.pokemons[target]
        result = pokemon.attack(enemy)
        save_state()
        return result
    if method_name == "attack_cmd":
        return pokemon.attack_cmd()

    result = getattr(pokemon, method_name)()
    save_state()
    return result


def info_handler(message):
    if message.from_user.username not in Pokemon.pokemons:
        return "У тебя ещё нет покемона. Напиши /start, чтобы поймать его."
    return Pokemon.pokemons[message.from_user.username].info()


if __name__ == "__main__":
    load_state()
    w = Wizard("Маша")
    f = Fighter("Петя")
    print(w.info())
    print(f.info())
    print(f.attack(w))
    print(w.attack(f))
    print(f.heal())
    print(f.feed())
    print(w.feed())
    print(f.feed())
    save_state()