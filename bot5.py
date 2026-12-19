import asyncio
import json
import os
import random
import time
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import CommandStart
from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

TOKEN = os.getenv("TOKEN") or os.getenv("BOT_TOKEN")
DB_FILE = "pets_data.json"

ACCESSORIES = {
    "glasses": {"name": "🕶 Крутые очки", "price": 100, "bonus": "+5% шанс крита"},
    "crown": {"name": "👑 Корона", "price": 150, "bonus": "+2 к силе клика"},
    "rocket": {"name": "🚀 Ракета", "price": 300, "bonus": "+5 к силе клика"},
    "house": {"name": "🏠 Уютный домик", "price": 500, "bonus": "Восстанавливает 60 энергии"},
    "amulet": {"name": "🍀 Амулет удачи", "price": 800, "bonus": "+10% шанс крита"},
    "sword": {"name": "⚔️ Меч героя", "price": 1200, "bonus": "+10 к силе клика"},
}

POTIONS = {
    "energy_drink": {"name": "⚡ Энергетик", "price": 40, "desc": "+100 к энергии"},
    "xp_potion": {"name": "🧪 Зелье опыта", "price": 80, "desc": "+100 XP мгновенно"},
    "super_food": {"name": "🍖 Королевский пир", "price": 35, "desc": "+100 к сытости и +20 к настроению"},
}

BOSSES = [
    {"id": 0, "name": "🐀 Крысиный Король", "max_hp": 150, "reward_coins": 250, "reward_xp": 120, "min_lvl": 2},
    {"id": 1, "name": "🪨 Каменный Голем", "max_hp": 500, "reward_coins": 600, "reward_xp": 300, "min_lvl": 5},
    {"id": 2, "name": "🧙‍♂️ Тёмный Алхимик", "max_hp": 1500, "reward_coins": 1500, "reward_xp": 750, "min_lvl": 8},
    {"id": 3, "name": "🔥 Древний Ифрит", "max_hp": 4000, "reward_coins": 3500, "reward_xp": 1800, "min_lvl": 12},
    {"id": 4, "name": "👁 Повелитель Пустоты", "max_hp": 10000, "reward_coins": 10000, "reward_xp": 5000, "min_lvl": 16},
]

QUESTS = [
    {
        "title": "Глава 1: Первые шаги",
        "story": "Твой питомец только появился на свет. Погладь его 15 раз, чтобы он привык к тебе.",
        "type": "clicks",
        "target": 15,
        "reward_coins": 120,
        "reward_xp": 60,
    },
    {
        "title": "Глава 2: Время расти",
        "story": "Малыш набирается сил. Достигни 3-го уровня и вылупись из яйца!",
        "type": "level",
        "target": 3,
        "reward_coins": 200,
        "reward_xp": 100,
    },
    {
        "title": "Глава 3: Подземелье крыс",
        "story": "В подвале завелись монстры! Одолей первого босса — Крысиного Короля.",
        "type": "boss",
        "target": 1,
        "reward_coins": 350,
        "reward_xp": 200,
    },
    {
        "title": "Глава 4: Стильный герой",
        "story": "Настоящему бойцу нужна экипировка. Купи хотя бы 2 любых аксессуара в магазине.",
        "type": "acc",
        "target": 2,
        "reward_coins": 500,
        "reward_xp": 300,
    },
    {
        "title": "Глава 5: Сердце горы",
        "story": "Путь преграждает Каменный Голем. Прокачайся и сокруши второго босса!",
        "type": "boss",
        "target": 2,
        "reward_coins": 900,
        "reward_xp": 550,
    },
    {
        "title": "Глава 6: Закалённый воин",
        "story": "Впереди решающие битвы. Достигни 10-го уровня и сделай 150 кликов за всё время.",
        "type": "level",
        "target": 10,
        "reward_coins": 1800,
        "reward_xp": 1000,
    },
    {
        "title": "Глава 7: Легенда Вселенной",
        "story": "Тьма наступает. Победи всех 5 боссов, включая Повелителя Пустоты!",
        "type": "boss",
        "target": 5,
        "reward_coins": 15000,
        "reward_xp": 8000,
    },
]

def load_data() -> dict:
    if not os.path.exists(DB_FILE):
        return {}
    try:
        with open(DB_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return {}

def save_data(data: dict) -> None:
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

def get_pet(user_id: int, username: str) -> dict:
    data = load_data()
    uid = str(user_id)
    default_pet = {
        "name": f"Питомец {username}" if username else "Безымянный",
        "level": 1,
        "xp": 0,
        "coins": 0,
        "click_power": 1,
        "hunger": 100,
        "mood": 100,
        "energy": 100,
        "accessories": [],
        "waiting_name": False,
        "last_bonus": 0,
        "total_clicks": 0,
        "quest_idx": 0,
        "boss_idx": 0,
        "boss_hp": BOSSES[0]["max_hp"],
    }
    if uid not in data:
        data[uid] = default_pet
        save_data(data)
    else:
        changed = False
        for k, v in default_pet.items():
            if k not in data[uid]:
                data[uid][k] = v
                changed = True
        if changed:
            save_data(data)
    return data[uid]

def update_pet(user_id: int, pet: dict) -> None:
    data = load_data()
    data[str(user_id)] = pet
    save_data(data)

def get_stage(level: int) -> str:
    if level < 3:
        return "🥚 Яйцо"
    elif level < 6:
        return "🐣 Малыш"
    elif level < 10:
        return "🦊 Подросток"
    elif level < 15:
        return "🦁 Взрослый зверь"
    elif level < 25:
        return "🐉 Легендарный дракон"
    else:
        return "🌌 Космический бог"

def get_click_power(pet: dict) -> int:
    power = pet["click_power"]
    if "crown" in pet["accessories"]:
        power += 2
    if "rocket" in pet["accessories"]:
        power += 5
    if "sword" in pet["accessories"]:
        power += 10
    return power

def get_crit_chance(pet: dict) -> float:
    chance = 0.15
    if "glasses" in pet["accessories"]:
        chance += 0.05
    if "amulet" in pet["accessories"]:
        chance += 0.10
    return chance

def check_level_up(pet: dict) -> bool:
    needed_xp = pet["level"] * 50
    leveled_up = False
    while pet["xp"] >= needed_xp:
        pet["xp"] -= needed_xp
        pet["level"] += 1
        pet["click_power"] += 1
        needed_xp = pet["level"] * 50
        leveled_up = True
    return leveled_up

def main_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="👆 Кликнуть"), KeyboardButton(text="📊 Профиль")],
            [KeyboardButton(text="📜 Сюжет и квесты"), KeyboardButton(text="👹 Битва с боссом")],
            [KeyboardButton(text="🍎 Покормить"), KeyboardButton(text="🎾 Поиграть"), KeyboardButton(text="💤 Спать")],
            [KeyboardButton(text="🛍 Магазин аксессуаров"), KeyboardButton(text="🧪 Лавка зелий")],
            [KeyboardButton(text="🎁 Ежедневный бонус"), KeyboardButton(text="🎰 Рулетка (50 💰)")],
            [KeyboardButton(text="🏆 Топ игроков"), KeyboardButton(text="✏️ Имя питомца")],
        ],
        resize_keyboard=True,
    )

def shop_keyboard(pet: dict) -> InlineKeyboardMarkup:
    buttons = []
    for key, item in ACCESSORIES.items():
        if key in pet["accessories"]:
            text = f"✅ {item['name']} (Куплено)"
        else:
            text = f"{item['name']} — {item['price']} 💰 ({item['bonus']})"
        buttons.append([InlineKeyboardButton(text=text, callback_data=f"buy_{key}")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def potions_keyboard() -> InlineKeyboardMarkup:
    buttons = []
    for key, item in POTIONS.items():
        text = f"{item['name']} — {item['price']} 💰 ({item['desc']})"
        buttons.append([InlineKeyboardButton(text=text, callback_data=f"potion_{key}")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def format_profile(pet: dict) -> str:
    stage = get_stage(pet["level"])
    needed_xp = pet["level"] * 50
    power = get_click_power(pet)
    crit = int(get_crit_chance(pet) * 100)
    acc_list = [ACCESSORIES[k]["name"] for k in pet["accessories"] if k in ACCESSORIES]
    acc_text = ", ".join(acc_list) if acc_list else "Нет"

    return (
        f"🐾 <b>{pet['name']}</b>\n"
        f"🧬 Стадия: <b>{stage}</b>\n"
        f"⭐ Уровень: <b>{pet['level']}</b> ({pet['xp']}/{needed_xp} XP)\n"
        f"💰 Монеты: <b>{pet['coins']}</b>\n"
        f"⚔️ Сила удара/клика: <b>{power}</b> (Крит x3: {crit}%)\n"
        f"👹 Побеждено боссов: <b>{pet.get('boss_idx', 0)}/{len(BOSSES)}</b>\n\n"
        f"🍗 Сытость: <b>{pet['hunger']}/100</b>\n"
        f"😊 Настроение: <b>{pet['mood']}/100</b>\n"
        f"🔋 Энергия: <b>{pet['energy']}/100</b>\n\n"
        f"🎒 Аксессуары: <b>{acc_text}</b>"
    )
bot = Bot(token=TOKEN)
dp = Dispatcher()

@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    pet = get_pet(message.from_user.id, message.from_user.first_name)
    pet["waiting_name"] = False
    update_pet(message.from_user.id, pet)
    await message.answer(
        f"Добро пожаловать в сюжетный Тамагочи!\n\n{format_profile(pet)}",
        reply_markup=main_keyboard(),
        parse_mode="HTML",
    )

@dp.message(F.text == "📊 Профиль")
async def show_profile(message: types.Message):
    pet = get_pet(message.from_user.id, message.from_user.first_name)
    await message.answer(format_profile(pet), reply_markup=main_keyboard(), parse_mode="HTML")

@dp.message(F.text == "📜 Сюжет и квесты")
async def show_story(message: types.Message):
    pet = get_pet(message.from_user.id, message.from_user.first_name)
    q_idx = pet.get("quest_idx", 0)

    if q_idx >= len(QUESTS):
        await message.answer(
            "👑 <b>СЮЖЕТ ПРОЙДЕН НА 100%!</b>\n\n"
            "Твой питомец стал Легендой Вселенной и одолел всех древних боссов!",
            parse_mode="HTML",
        )
        return

    q = QUESTS[q_idx]
    q_type = q["type"]
    target = q["target"]

    if q_type == "clicks":
        current = pet.get("total_clicks", 0)
    elif q_type == "level":
        current = pet.get("level", 1)
    elif q_type == "boss":
        current = pet.get("boss_idx", 0)
    else:
        current = len(pet.get("accessories", []))

    done = current >= target
    status = "✅ <b>Выполнено! Жми кнопку ниже!</b>" if done else f"⏳ Прогресс: <b>{min(current, target)}/{target}</b>"

    kb = None
    if done:
        kb = InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="🎁 Забрать награду за главу", callback_data="claim_quest")]]
        )

    await message.answer(
        f"📜 <b>{q['title']}</b>\n\n"
        f"<i>{q['story']}</i>\n\n"
        f"{status}\n"
        f"🏆 Награда: <b>+{q['reward_coins']} 💰</b> и <b>+{q['reward_xp']} XP</b>",
        reply_markup=kb,
        parse_mode="HTML",
    )

@dp.callback_query(F.data == "claim_quest")
async def claim_quest(callback: types.CallbackQuery):
    pet = get_pet(callback.from_user.id, callback.from_user.first_name)
    q_idx = pet.get("quest_idx", 0)

    if q_idx >= len(QUESTS):
        await callback.answer("Все главы уже пройдены!", show_alert=True)
        return

    q = QUESTS[q_idx]
    q_type = q["type"]
    target = q["target"]

    if q_type == "clicks":
        current = pet.get("total_clicks", 0)
    elif q_type == "level":
        current = pet.get("level", 1)
    elif q_type == "boss":
        current = pet.get("boss_idx", 0)
    else:
        current = len(pet.get("accessories", []))

    if current < target:
        await callback.answer("Условия главы ещё не выполнены!", show_alert=True)
        return

    pet["coins"] += q["reward_coins"]
    pet["xp"] += q["reward_xp"]
    pet["quest_idx"] = q_idx + 1
    leveled = check_level_up(pet)
    update_pet(callback.from_user.id, pet)

    lvl_msg = f"\n🎉 <b>НОВЫЙ УРОВЕНЬ: {pet['level']}!</b>" if leveled else ""
    await callback.answer("Награда получена!", show_alert=True)
    await callback.message.edit_text(
        f"🎉 <b>{q['title']} завершена!</b>\n"
        f"Получено: <b>+{q['reward_coins']} 💰</b> и <b>+{q['reward_xp']} XP</b>{lvl_msg}\n\n"
        f"Нажми <b>«📜 Сюжет и квесты»</b>, чтобы открыть следующую главу!",
        parse_mode="HTML",
    )

@dp.message(F.text == "👹 Битва с боссом")
async def boss_menu(message: types.Message):
    pet = get_pet(message.from_user.id, message.from_user.first_name)
    b_idx = pet.get("boss_idx", 0)

    if b_idx >= len(BOSSES):
        await message.answer(
            "🏆 <b>Все сюжетные боссы повержены!</b>\n"
            "Ты очистил мир от зла и стал абсолютным чемпионом.",
            parse_mode="HTML",
        )
        return

    boss = BOSSES[b_idx]
    hp = pet.get("boss_hp", boss["max_hp"])
    kb = InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="⚔️ Атаковать босса (-10 ⚡)", callback_data="hit_boss")]]
    )

    await message.answer(
        f"👹 <b>Босс #{b_idx + 1}: {boss['name']}</b>\n"
        f"❤️ Здоровье: <b>{hp} / {boss['max_hp']} HP</b>\n"
        f"⭐ Рекомендуемый уровень: <b>{boss['min_lvl']}</b>\n"
        f"🎁 Награда за победу: <b>{boss['reward_coins']} 💰</b> и <b>{boss['reward_xp']} XP</b>\n\n"
        f"⚔️ Твой урон за удар: <b>{get_click_power(pet)}</b>",
        reply_markup=kb,
        parse_mode="HTML",
    )

@dp.callback_query(F.data == "hit_boss")
async def hit_boss(callback: types.CallbackQuery):
    pet = get_pet(callback.from_user.id, callback.from_user.first_name)
    b_idx = pet.get("boss_idx", 0)

    if b_idx >= len(BOSSES):
        await callback.answer("Все боссы уже побеждены!", show_alert=True)
        return

    boss = BOSSES[b_idx]
    if pet["level"] < boss["min_lvl"]:
        await callback.answer(f"Нужен минимум {boss['min_lvl']}-й уровень питомца!", show_alert=True)
        return
    if pet["energy"] < 10:
        await callback.answer("Не хватает энергии! Нужно минимум 10 ⚡.", show_alert=True)
        return

    power = get_click_power(pet)
    is_crit = random.random() < get_crit_chance(pet)
    damage = power * (3 if is_crit else 1)

    pet["energy"] = max(0, pet["energy"] - 10)
    pet["hunger"] = max(0, pet["hunger"] - 5)
    hp = pet.get("boss_hp", boss["max_hp"]) - damage

    if hp <= 0:
        pet["coins"] += boss["reward_coins"]
        pet["xp"] += boss["reward_xp"]
        pet["boss_idx"] = b_idx + 1
        if pet["boss_idx"] < len(BOSSES):
            pet["boss_hp"] = BOSSES[pet["boss_idx"]]["max_hp"]
        else:
            pet["boss_hp"] = 0

        leveled = check_level_up(pet)
        update_pet(callback.from_user.id, pet)
        lvl_txt = f"\n🎉 <b>НОВЫЙ УРОВЕНЬ: {pet['level']}!</b>" if leveled else ""

        await callback.answer("БОСС ПОВЕРЖЕН!", show_alert=True)
        await callback.message.edit_text(
            f"🏆 <b>ПОБЕДА! {boss['name']} повержен!</b>\n"
            f"💥 Финальный удар: <b>{damage} урона</b>\n\n"
            f"🎁 Добыча: <b>+{boss['reward_coins']} 💰</b> и <b>+{boss['reward_xp']} XP</b>{lvl_txt}",
            parse_mode="HTML",
        )
        return

    pet["boss_hp"] = hp
    update_pet(callback.from_user.id, pet)
    crit_note = "💥 КРИТ x3! " if is_crit else ""
    await callback.answer(f"{crit_note}-{damage} HP!")

    kb = InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="⚔️ Атаковать босса (-10 ⚡)", callback_data="hit_boss")]]
    )
    await callback.message.edit_text(
        f"👹 <b>Босс #{b_idx + 1}: {boss['name']}</b>\n"
        f"❤️ Здоровье: <b>{hp} / {boss['max_hp']} HP</b>\n"
        f"💥 Последний удар: <b>-{damage} HP</b> {'(КРИТ x3!)' if is_crit else ''}\n"
        f"🔋 Твоя энергия: <b>{pet['energy']}/100</b>",
        reply_markup=kb,
        parse_mode="HTML",
    )

@dp.message(F.text == "👆 Кликнуть")
async def handle_click(message: types.Message):
    pet = get_pet(message.from_user.id, message.from_user.first_name)

    if pet["energy"] < 5:
        await message.answer("😴 Питомец слишком устал! Уложи его спать или выпей энергетик.")
        return
    if pet["hunger"] < 5:
        await message.answer("🍽 Питомец голоден! Сначала покорми его.")
        return

    power = get_click_power(pet)
    is_crit = random.random() < get_crit_chance(pet)
    multiplier = 3 if is_crit else 1

    coins_earned = power * multiplier
    xp_earned = (2 + pet["level"]) * multiplier

    pet["coins"] += coins_earned
    pet["xp"] += xp_earned
    pet["total_clicks"] = pet.get("total_clicks", 0) + 1
    pet["energy"] = max(0, pet["energy"] - 5)
    pet["hunger"] = max(0, pet["hunger"] - 4)
    pet["mood"] = max(0, pet["mood"] - 2)

    leveled_up = check_level_up(pet)
    update_pet(message.from_user.id, pet)

    crit_text = "💥 <b>КРИТ-УДАР x3!</b>\n" if is_crit else ""
    lvl_text = f"\n🎉 <b>НОВЫЙ УРОВЕНЬ: {pet['level']}!</b> ({get_stage(pet['level'])})" if leveled_up else ""

    await message.answer(
        f"{crit_text}👆 Ты погладил питомца!\n"
        f"💰 +{coins_earned} монет | ✨ +{xp_earned} XP\n"
        f"🔋 Энергия: {pet['energy']}/100 | 🍗 Сытость: {pet['hunger']}/100{lvl_text}",
        parse_mode="HTML",
    )

@dp.message(F.text == "🍎 Покормить")
async def feed_pet(message: types.Message):
    pet = get_pet(message.from_user.id, message.from_user.first_name)
    cost = 10
    if pet["hunger"] >= 100:
        await message.answer("🍏 Питомец уже сыт!")
        return
    if pet["coins"] < cost:
        await message.answer(f"❌ Не хватает монет! Нужно {cost} 💰.")
        return

    pet["coins"] -= cost
    pet["hunger"] = min(100, pet["hunger"] + 35)
    pet["mood"] = min(100, pet["mood"] + 5)
    update_pet(message.from_user.id, pet)

    await message.answer(
        f"🍎 Питомец вкусно поел (-{cost} 💰)!\n"
        f"🍗 Сытость: {pet['hunger']}/100 | 😊 Настроение: {pet['mood']}/100"
    )

@dp.message(F.text == "🎾 Поиграть")
async def play_pet(message: types.Message):
    pet = get_pet(message.from_user.id, message.from_user.first_name)
    if pet["energy"] < 15:
        await message.answer("😴 Слишком мало энергии для игр! Пора спать.")
        return

    pet["mood"] = min(100, pet["mood"] + 30)
    pet["energy"] = max(0, pet["energy"] - 15)
    pet["hunger"] = max(0, pet["hunger"] - 10)
    pet["xp"] += 15
    leveled_up = check_level_up(pet)
    update_pet(message.from_user.id, pet)

    lvl_text = f"\n🎉 <b>НОВЫЙ УРОВЕНЬ: {pet['level']}!</b>" if leveled_up else ""
    await message.answer(
        f"🎾 Вы весело поиграли! (+15 XP)\n"
        f"😊 Настроение: {pet['mood']}/100 | 🔋 Энергия: {pet['energy']}/100{lvl_text}",
        parse_mode="HTML",
    )

@dp.message(F.text == "💤 Спать")
async def sleep_pet(message: types.Message):
    pet = get_pet(message.from_user.id, message.from_user.first_name)
    if pet["energy"] >= 100:
        await message.answer("⚡ Питомец полон сил и не хочет спать!")
        return

    restore = 60 if "house" in pet["accessories"] else 40
    pet["energy"] = min(100, pet["energy"] + restore)
    pet["hunger"] = max(0, pet["hunger"] - 10)
    update_pet(message.from_user.id, pet)

    bonus_note = " (Бонус уютного домика!)" if "house" in pet["accessories"] else ""
    await message.answer(
        f"💤 Питомец хорошо поспал{bonus_note}!\n"
        f"🔋 Энергия: {pet['energy']}/100 | 🍗 Сытость: {pet['hunger']}/100"
    )

@dp.message(F.text == "🛍 Магазин аксессуаров")
async def open_shop(message: types.Message):
    pet = get_pet(message.from_user.id, message.from_user.first_name)
    await message.answer(
        f"🛍 <b>Магазин аксессуаров</b>\nТвой баланс: <b>{pet['coins']} 💰</b>\n\nВыбери предмет для покупки:",
        reply_markup=shop_keyboard(pet),
        parse_mode="HTML",
    )

@dp.callback_query(F.data.startswith("buy_"))
async def buy_accessory(callback: types.CallbackQuery):
    item_key = callback.data.split("_", 1)[1]
    if item_key not in ACCESSORIES:
        await callback.answer("Товар не найден.", show_alert=True)
        return

    pet = get_pet(callback.from_user.id, callback.from_user.first_name)
    item = ACCESSORIES[item_key]

    if item_key in pet["accessories"]:
        await callback.answer("Этот аксессуар уже куплен!", show_alert=True)
        return

    if pet["coins"] < item["price"]:
        await callback.answer(f"Недостаточно монет! Нужно {item['price']} 💰.", show_alert=True)
        return

    pet["coins"] -= item["price"]
    pet["accessories"].append(item_key)
    update_pet(callback.from_user.id, pet)

    await callback.answer(f"Куплено: {item['name']}!", show_alert=True)
    await callback.message.edit_text(
        f"🛍 <b>Магазин аксессуаров</b>\nТвой баланс: <b>{pet['coins']} 💰</b>\n\nВыбери предмет для покупки:",
        reply_markup=shop_keyboard(pet),
        parse_mode="HTML",
    )

@dp.message(F.text == "🧪 Лавка зелий")
async def open_potions(message: types.Message):
    pet = get_pet(message.from_user.id, message.from_user.first_name)
    await message.answer(
        f"🧪 <b>Лавка зелий</b>\nТвой баланс: <b>{pet['coins']} 💰</b>\n\nЗелья применяются мгновенно при покупке:",
        reply_markup=potions_keyboard(),
        parse_mode="HTML",
    )

@dp.callback_query(F.data.startswith("potion_"))
async def buy_potion(callback: types.CallbackQuery):
    potion_key = callback.data.split("_", 1)[1]
    if potion_key not in POTIONS:
        await callback.answer("Зелье не найдено.", show_alert=True)
        return

    pet = get_pet(callback.from_user.id, callback.from_user.first_name)
    potion = POTIONS[potion_key]

    if pet["coins"] < potion["price"]:
        await callback.answer(f"Недостаточно монет! Нужно {potion['price']} 💰.", show_alert=True)
        return

    pet["coins"] -= potion["price"]
    lvl_note = ""

    if potion_key == "energy_drink":
        pet["energy"] = 100
    elif potion_key == "xp_potion":
        pet["xp"] += 100
        if check_level_up(pet):
            lvl_note = f" Новый уровень: {pet['level']}!"
    elif potion_key == "super_food":
        pet["hunger"] = 100
        pet["mood"] = min(100, pet["mood"] + 20)

    update_pet(callback.from_user.id, pet)
    await callback.answer(f"Использовано: {potion['name']}!{lvl_note}", show_alert=True)
    await callback.message.edit_text(
        f"🧪 <b>Лавка зелий</b>\nТвой баланс: <b>{pet['coins']} 💰</b>\n\nЗелья применяются мгновенно при покупке:",
        reply_markup=potions_keyboard(),
        parse_mode="HTML",
    )

@dp.message(F.text == "🎁 Ежедневный бонус")
async def daily_bonus(message: types.Message):
    pet = get_pet(message.from_user.id, message.from_user.first_name)
    now = int(time.time())
    cooldown = 86400
    passed = now - pet.get("last_bonus", 0)

    if passed < cooldown:
        left = cooldown - passed
        hours = left // 3600
        minutes = (left % 3600) // 60
        await message.answer(f"⏳ Бонус уже получен! Следующий через <b>{hours} ч. {minutes} мин.</b>", parse_mode="HTML")
        return

    bonus_coins = 100 + pet["level"] * 25
    bonus_xp = 40 + pet["level"] * 10
    pet["coins"] += bonus_coins
    pet["xp"] += bonus_xp
    pet["last_bonus"] = now
    leveled_up = check_level_up(pet)
    update_pet(message.from_user.id, pet)

    lvl_text = f"\n🎉 <b>НОВЫЙ УРОВЕНЬ: {pet['level']}!</b>" if leveled_up else ""
    await message.answer(
        f"🎁 <b>Ежедневный бонус получен!</b>\n"
        f"💰 +{bonus_coins} монет | ✨ +{bonus_xp} XP{lvl_text}",
        parse_mode="HTML",
    )

@dp.message(F.text == "🎰 Рулетка (50 💰)")
async def play_roulette(message: types.Message):
    pet = get_pet(message.from_user.id, message.from_user.first_name)
    bet = 50
    if pet["coins"] < bet:
        await message.answer(f"❌ Для игры в рулетку нужно минимум <b>{bet} 💰</b>!", parse_mode="HTML")
        return

    pet["coins"] -= bet
    roll = random.randint(1, 100)

    if roll <= 45:
        result_text = "💨 Увы, не повезло! Ставка сгорела (-50 💰)."
    elif roll <= 80:
        win = 100
        pet["coins"] += win
        result_text = f"🎉 Победа! Ты выиграл <b>{win} 💰</b> (чистый плюс +50 💰)!"
    elif roll <= 95:
        xp_win = 75
        pet["xp"] += xp_win
        lvl = " 🎊 Новый уровень!" if check_level_up(pet) else ""
        result_text = f"🔮 Выпал кристалл знаний! Ты получил <b>+{xp_win} XP</b>!{lvl}"
    else:
        jackpot = 250
        pet["coins"] += jackpot
        result_text = f"💎 <b>ДЖЕКПОТ x5!</b> Ты сорвал куш: <b>+{jackpot} 💰</b>!"

    update_pet(message.from_user.id, pet)
    await message.answer(
        f"🎰 <b>Рулетка крутится...</b>\n{result_text}\n\n💰 Баланс: <b>{pet['coins']}</b>",
        parse_mode="HTML",
    )

@dp.message(F.text == "🏆 Топ игроков")
async def leaderboard(message: types.Message):
    data = load_data()
    if not data:
        await message.answer("Пока нет ни одного питомца в рейтинге.")
        return

    sorted_pets = sorted(
        data.values(),
        key=lambda p: (p.get("boss_idx", 0), p.get("level", 1), p.get("coins", 0)),
        reverse=True,
    )[:10]

    lines = ["🏆 <b>ТОП-10 ПИТОМЦЕВ</b>\n"]
    medals = ["🥇", "🥈", "🥉"]
    for idx, p in enumerate(sorted_pets, start=1):
        prefix = medals[idx - 1] if idx <= 3 else f"{idx}."
        stage = get_stage(p.get("level", 1)).split()[0]
        lines.append(
            f"{prefix} {stage} <b>{p.get('name', 'Питомец')}</b> — Ур. <b>{p.get('level', 1)}</b> | Боссы: {p.get('boss_idx', 0)}/5 ({p.get('coins', 0)} 💰)"
        )

    await message.answer("\n".join(lines), parse_mode="HTML")

@dp.message(F.text == "✏️ Имя питомца")
async def ask_name(message: types.Message):
    pet = get_pet(message.from_user.id, message.from_user.first_name)
    pet["waiting_name"] = True
    update_pet(message.from_user.id, pet)
    await message.answer("✍️ Введи новое имя для своего питомца (до 20 символов):")

@dp.message()
async def handle_text(message: types.Message):
    pet = get_pet(message.from_user.id, message.from_user.first_name)
    if pet.get("waiting_name"):
        new_name = message.text.strip()[:20]
        if new_name:
            pet["name"] = new_name
            pet["waiting_name"] = False
            update_pet(message.from_user.id, pet)
            await message.answer(
                f"✅ Отлично! Теперь питомца зовут <b>{new_name}</b>.",
                reply_markup=main_keyboard(),
                parse_mode="HTML",
            )
    else:
        await message.answer("Используй кнопки меню ниже 👇", reply_markup=main_keyboard())

async def main():
    if not TOKEN:
        raise ValueError("Не задана переменная окружения TOKEN или BOT_TOKEN!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
