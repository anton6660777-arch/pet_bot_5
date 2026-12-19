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

TOKEN = os.getenv("9115983422:AAGq7_FN52Cvl9-yk7nYlvKnpR9y99bmn48")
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
        f"⚡ Сила клика: <b>{power}</b> (Крит x3: {crit}%)\n"
        f"👆 Всего кликов: <b>{pet.get('total_clicks', 0)}</b>\n\n"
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
        f"Добро пожаловать в обновлённый Тамагочи!\n\n{format_profile(pet)}",
        reply_markup=main_keyboard(),
        parse_mode="HTML",
    )

@dp.message(F.text == "📊 Профиль")
async def show_profile(message: types.Message):
    pet = get_pet(message.from_user.id, message.from_user.first_name)
    await message.answer(format_profile(pet), reply_markup=main_keyboard(), parse_mode="HTML")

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
        key=lambda p: (p.get("level", 1), p.get("xp", 0), p.get("coins", 0)),
        reverse=True,
    )[:10]

    lines = ["🏆 <b>ТОП-10 ПИТОМЦЕВ</b>\n"]
    medals = ["🥇", "🥈", "🥉"]
    for idx, p in enumerate(sorted_pets, start=1):
        prefix = medals[idx - 1] if idx <= 3 else f"{idx}."
        stage = get_stage(p.get("level", 1)).split()[0]
        lines.append(
            f"{prefix} {stage} <b>{p.get('name', 'Питомец')}</b> — Ур. <b>{p.get('level', 1)}</b> ({p.get('coins', 0)} 💰)"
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
        raise ValueError("Не задана переменная окружения TOKEN!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
