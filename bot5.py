@dp.message(F.text == "👹 Битва с боссом")
async def boss_menu(message: types.Message):
    pet = get_pet(message.from_user.id, message.from_user.first_name)
    b_idx = pet.get("boss_idx", 0)
    if b_idx >= len(BOSSES):
        await message.answer("🏆 <b>Все сюжетные боссы повержены!</b>\n<i>Ты стал абсолютным чемпионом!</i>", parse_mode="HTML")
        return
    boss = BOSSES[b_idx]
    hp = pet.get("boss_hp")
    if hp is None or hp <= 0 or hp > boss["max_hp"]:
        hp = boss["max_hp"]
        pet["boss_hp"] = hp
        update_pet(message.from_user.id, pet)

    hp_bar = make_bar(hp, boss["max_hp"], 12, "🟥", "⬜")
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⚔️ Атаковать босса (-10 ⚡)", callback_data="hit_boss")]])
    await message.answer(
        f"👹 <b>БОСС #{b_idx + 1}: {boss['name'].upper()}</b>\n<i>«{boss['desc']}»</i>\n━━━━━━━━━━━━━━━━━━━━━━\n❤️ <b>HP:</b> <code>[{hp_bar}]</code> {hp}/{boss['max_hp']}\n⭐ <b>Мин. уровень:</b> {boss['min_lvl']}  |  ⚔️ <b>Твой урон:</b> {get_click_power(pet)}\n🎁 <b>Добыча:</b> {boss['reward_coins']} 💰  |  {boss['reward_xp']} XP",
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

    current_hp = pet.get("boss_hp")
    if current_hp is None or current_hp <= 0 or current_hp > boss["max_hp"]:
        current_hp = boss["max_hp"]

    power = get_click_power(pet)
    is_crit = random.random() < get_crit_chance(pet)
    damage = power * (3 if is_crit else 1)

    pet["energy"] = max(0, pet["energy"] - 10)
    pet["hunger"] = max(0, pet["hunger"] - 5)
    new_hp = current_hp - damage

    if new_hp <= 0:
        pet["coins"] += boss["reward_coins"]
        pet["xp"] += boss["reward_xp"]
        pet["boss_idx"] = b_idx + 1
        pet["boss_hp"] = BOSSES[pet["boss_idx"]]["max_hp"] if pet["boss_idx"] < len(BOSSES) else 0
        leveled = check_level_up(pet)
        update_pet(callback.from_user.id, pet)
        lvl_txt = f"\n🎉 <b>НОВЫЙ УРОВЕНЬ: {pet['level']}!</b>" if leveled else ""
        await callback.answer("БОСС ПОВЕРЖЕН!", show_alert=True)
        await callback.message.edit_text(
            f"🏆 <b>ПОБЕДА! {boss['name']} ПОВЕРЖЕН!</b>\n━━━━━━━━━━━━━━━━━━━━━━\n💥 <b>Сокрушительный удар:</b> {damage} урона\n🎁 <b>Трофеи:</b> +{boss['reward_coins']} 💰  |  +{boss['reward_xp']} XP{lvl_txt}",
            parse_mode="HTML",
        )
        return

    pet["boss_hp"] = new_hp
    update_pet(callback.from_user.id, pet)
    await callback.answer(f"{'💥 КРИТ x3! ' if is_crit else ''}-{damage} HP!")
    hp_bar = make_bar(new_hp, boss["max_hp"], 12, "🟥", "⬜")
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⚔️ Атаковать босса (-10 ⚡)", callback_data="hit_boss")]])
    await callback.message.edit_text(
        f"👹 <b>БОСС #{b_idx + 1}: {boss['name'].upper()}</b>\n━━━━━━━━━━━━━━━━━━━━━━\n❤️ <b>HP:</b> <code>[{hp_bar}]</code> {new_hp}/{boss['max_hp']}\n💥 <b>Удар:</b> -{damage} HP {'🔥 <b>(КРИТ x3!)</b>' if is_crit else ''}\n🔋 <b>Твоя энергия:</b> {pet['energy']}/100",
        reply_markup=kb,
        parse_mode="HTML",
    )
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
    acc_text = ", ".join(acc_list) if acc_list else "<i>пусто</i>"

    xp_bar = make_bar(pet["xp"], needed_xp, 10)
    hunger_bar = make_bar(pet["hunger"], 100, 10)
    mood_bar = make_bar(pet["mood"], 100, 10)
    energy_bar = make_bar(pet["energy"], 100, 10)

    return (
        f"╔══════════════════════╗\n"
        f"  🐾 <b>{pet['name'].upper()}</b>\n"
        f"╚══════════════════════╝\n"
        f"🧬 <b>Стадия:</b> {stage}\n"
        f"⭐ <b>Уровень:</b> {pet['level']}  <code>[{xp_bar}]</code> ({pet['xp']}/{needed_xp} XP)\n\n"
        f"💰 <b>Казна:</b> {pet['coins']} монет\n"
        f"⚔️ <b>Сила атаки:</b> {power}  |  💥 <b>Крит x3:</b> {crit}%\n"
        f"👹 <b>Боссы:</b> {pet.get('boss_idx', 0)}/{len(BOSSES)}  |  👆 <b>Клики:</b> {pet.get('total_clicks', 0)}\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"🍗 <b>Сытость:</b>    <code>{hunger_bar}</code> {pet['hunger']}%\n"
        f"😊 <b>Настроение:</b> <code>{mood_bar}</code> {pet['mood']}%\n"
        f"🔋 <b>Энергия:</b>    <code>{energy_bar}</code> {pet['energy']}%\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"🎒 <b>Экипировка:</b> {acc_text}"
    )

bot = Bot(token=TOKEN)
dp = Dispatcher()

@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    pet = get_pet(message.from_user.id, message.from_user.first_name)
    pet["waiting_name"] = False
    update_pet(message.from_user.id, pet)
    await message.answer(
        "╔══════════════════════╗\n"
        "  🐉 <b>CHRONICLES OF TAMAGOTCHI</b>\n"
        "╚══════════════════════╝\n"
        "<i>Древнее пророчество гласит: лишь тот, кто воспитает своего зверя от хрупкого яйца до Космического Бога, сможет одолеть Повелителя Пустоты!</i>\n\n"
        "✨ <b>Что тебя ждёт:</b>\n"
        "• 🐾 Эволюция питомца и прокачка силы удара\n"
        "• 📜 Сюжетная кампания из 7 глав с наградами\n"
        "• 👹 Битвы с 5 могущественными боссами\n"
        "• 🛍 Экипировка, алхимия, рулетка и Зал Славы\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "👇 <b>Твой герой уже ждёт тебя:</b>\n\n"
        f"{format_profile(pet)}",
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
        await message.answer("👑 <b>СЮЖЕТ ПРОЙДЕН НА 100%!</b>\n<i>Твой питомец стал Легендой Вселенной!</i>", parse_mode="HTML")
        return
    q = QUESTS[q_idx]
    q_type = q["type"]
    target = q["target"]
    current = pet.get("total_clicks", 0) if q_type == "clicks" else (pet.get("level", 1) if q_type == "level" else (pet.get("boss_idx", 0) if q_type == "boss" else len(pet.get("accessories", []))))
    done = current >= target
    bar = make_bar(min(current, target), target, 10)
    status = "✅ <b>Задание выполнено! Жми кнопку ниже!</b>" if done else f"⏳ <b>Прогресс:</b> <code>[{bar}]</code> {min(current, target)}/{target}"
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🎁 Забрать награду за главу", callback_data="claim_quest")]]) if done else None
    await message.answer(
        f"📜 <b>{q['title']}</b>\n━━━━━━━━━━━━━━━━━━━━━━\n<i>«{q['story']}»</i>\n━━━━━━━━━━━━━━━━━━━━━━\n{status}\n🏆 <b>Награда:</b> +{q['reward_coins']} 💰  |  +{q['reward_xp']} XP",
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
    current = pet.get("total_clicks", 0) if q_type == "clicks" else (pet.get("level", 1) if q_type == "level" else (pet.get("boss_idx", 0) if q_type == "boss" else len(pet.get("accessories", []))))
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
        f"🎉 <b>{q['title']} — ЗАВЕРШЕНА!</b>\n━━━━━━━━━━━━━━━━━━━━━━\n🎁 <b>Получено:</b> +{q['reward_coins']} 💰 и +{q['reward_xp']} XP{lvl_msg}\n\n<i>Нажми «📜 Сюжет и квесты», чтобы открыть следующую главу!</i>",
        parse_mode="HTML",
    )
@dp.message(F.text == "👹 Битва с боссом")
async def boss_menu(message: types.Message):
    pet = get_pet(message.from_user.id, message.from_user.first_name)
    b_idx = pet.get("boss_idx", 0)
    if b_idx >= len(BOSSES):
        await message.answer("🏆 <b>Все сюжетные боссы повержены!</b>\n<i>Ты стал абсолютным чемпионом!</i>", parse_mode="HTML")
        return
    boss = BOSSES[b_idx]
    hp = pet.get("boss_hp")
    if hp is None or hp <= 0 or hp > boss["max_hp"]:
        hp = boss["max_hp"]
        pet["boss_hp"] = hp
        update_pet(message.from_user.id, pet)

    hp_bar = make_bar(hp, boss["max_hp"], 12, "🟥", "⬜")
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⚔️ Атаковать босса (-10 ⚡)", callback_data="hit_boss")]])
    await message.answer(
        f"👹 <b>БОСС #{b_idx + 1}: {boss['name'].upper()}</b>\n<i>«{boss['desc']}»</i>\n━━━━━━━━━━━━━━━━━━━━━━\n❤️ <b>HP:</b> <code>[{hp_bar}]</code> {hp}/{boss['max_hp']}\n⭐ <b>Мин. уровень:</b> {boss['min_lvl']}  |  ⚔️ <b>Твой урон:</b> {get_click_power(pet)}\n🎁 <b>Добыча:</b> {boss['reward_coins']} 💰  |  {boss['reward_xp']} XP",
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

    current_hp = pet.get("boss_hp")
    if current_hp is None or current_hp <= 0 or current_hp > boss["max_hp"]:
        current_hp = boss["max_hp"]

    power = get_click_power(pet)
    is_crit = random.random() < get_crit_chance(pet)
    damage = power * (3 if is_crit else 1)

    pet["energy"] = max(0, pet["energy"] - 10)
    pet["hunger"] = max(0, pet["hunger"] - 5)
    new_hp = current_hp - damage

    if new_hp <= 0:
        pet["coins"] += boss["reward_coins"]
        pet["xp"] += boss["reward_xp"]
        pet["boss_idx"] = b_idx + 1
        pet["boss_hp"] = BOSSES[pet["boss_idx"]]["max_hp"] if pet["boss_idx"] < len(BOSSES) else 0
        leveled = check_level_up(pet)
        update_pet(callback.from_user.id, pet)
        lvl_txt = f"\n🎉 <b>НОВЫЙ УРОВЕНЬ: {pet['level']}!</b>" if leveled else ""
        await callback.answer("БОСС ПОВЕРЖЕН!", show_alert=True)
        await callback.message.edit_text(
            f"🏆 <b>ПОБЕДА! {boss['name']} ПОВЕРЖЕН!</b>\n━━━━━━━━━━━━━━━━━━━━━━\n💥 <b>Сокрушительный удар:</b> {damage} урона\n🎁 <b>Трофеи:</b> +{boss['reward_coins']} 💰  |  +{boss['reward_xp']} XP{lvl_txt}",
            parse_mode="HTML",
        )
        return

    pet["boss_hp"] = new_hp
    update_pet(callback.from_user.id, pet)
    await callback.answer(f"{'💥 КРИТ x3! ' if is_crit else ''}-{damage} HP!")
    hp_bar = make_bar(new_hp, boss["max_hp"], 12, "🟥", "⬜")
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⚔️ Атаковать босса (-10 ⚡)", callback_data="hit_boss")]])
    await callback.message.edit_text(
        f"👹 <b>БОСС #{b_idx + 1}: {boss['name'].upper()}</b>\n━━━━━━━━━━━━━━━━━━━━━━\n❤️ <b>HP:</b> <code>[{hp_bar}]</code> {new_hp}/{boss['max_hp']}\n💥 <b>Удар:</b> -{damage} HP {'🔥 <b>(КРИТ x3!)</b>' if is_crit else ''}\n🔋 <b>Твоя энергия:</b> {pet['energy']}/100",
        reply_markup=kb,
        parse_mode="HTML",
    )

@dp.message(F.text == "👆 Кликнуть")
async def handle_click(message: types.Message):
    pet = get_pet(message.from_user.id, message.from_user.first_name)
    if pet["energy"] < 5:
        await message.answer("😴 <b>Питомец выбился из сил!</b>\n<i>Уложи его спать или купи энергетик в лавке.</i>", parse_mode="HTML")
        return
    if pet["hunger"] < 5:
        await message.answer("🍽 <b>Животик урчит!</b>\n<i>Питомец голоден — сначала покорми его.</i>", parse_mode="HTML")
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
    header = "💥 <b>КРИТИЧЕСКИЙ УДАР x3!</b> ⚡\n" if is_crit else f"🐾 <b>{pet['name']}</b>\n"
    lvl_text = f"\n━━━━━━━━━━━━━━━━━━━━━━\n🎉 <b>НОВЫЙ УРОВЕНЬ: {pet['level']}!</b> ({get_stage(pet['level'])})" if leveled_up else ""
    await message.answer(
        f"{header}<i>«{random.choice(PET_PHRASES)}»</i>\n\n💰 <b>+{coins_earned}</b> монет   |   ✨ <b>+{xp_earned}</b> XP\n🔋 Энергия: <b>{pet['energy']}%</b>   |   🍗 Сытость: <b>{pet['hunger']}%</b>{lvl_text}",
        parse_mode="HTML",
    )

@dp.message(F.text == "🍎 Покормить")
async def feed_pet(message: types.Message):
    pet = get_pet(message.from_user.id, message.from_user.first_name)
    if pet["hunger"] >= 100:
        await message.answer("🍏 <b>Питомец уже сыт и доволен!</b>", parse_mode="HTML")
        return
    if pet["coins"] < 10:
        await message.answer("❌ <b>Не хватает монет!</b> Для обеда нужно <b>10 💰</b>.", parse_mode="HTML")
        return
    pet["coins"] -= 10
    pet["hunger"] = min(100, pet["hunger"] + 35)
    pet["mood"] = min(100, pet["mood"] + 5)
    update_pet(message.from_user.id, pet)
    await message.answer(f"🍎 <b>Вкусный обед!</b> (-10 💰)\n<i>Питомец с аппетитом уплетает угощение.</i>\n\n🍗 Сытость: <b>{pet['hunger']}%</b>   |   😊 Настроение: <b>{pet['mood']}%</b>", parse_mode="HTML")

@dp.message(F.text == "🎾 Поиграть")
async def play_pet(message: types.Message):
    pet = get_pet(message.from_user.id, message.from_user.first_name)
    if pet["energy"] < 15:
        await message.answer("😴 <b>Слишком мало энергии для игр!</b> Пора немного поспать.", parse_mode="HTML")
        return
    pet["mood"] = min(100, pet["mood"] + 30)
    pet["energy"] = max(0, pet["energy"] - 15)
    pet["hunger"] = max(0, pet["hunger"] - 10)
    pet["xp"] += 15
    leveled_up = check_level_up(pet)
    update_pet(message.from_user.id, pet)
    lvl_text = f"\n🎉 <b>НОВЫЙ УРОВЕНЬ: {pet['level']}!</b>" if leveled_up else ""
    await message.answer(f"🎾 <b>Весёлая тренировка!</b> (+15 XP)\n<i>Питомец носится за мячиком и заряжается позитивом.</i>\n\n😊 Настроение: <b>{pet['mood']}%</b>   |   🔋 Энергия: <b>{pet['energy']}%</b>{lvl_text}", parse_mode="HTML")

@dp.message(F.text == "💤 Спать")
async def sleep_pet(message: types.Message):
    pet = get_pet(message.from_user.id, message.from_user.first_name)
    if pet["energy"] >= 100:
        await message.answer("⚡ <b>Питомец полон сил и не хочет спать!</b>", parse_mode="HTML")
        return
    restore = 60 if "house" in pet["accessories"] else 40
    pet["energy"] = min(100, pet["energy"] + restore)
    pet["hunger"] = max(0, pet["hunger"] - 10)
    update_pet(message.from_user.id, pet)
    bonus_note = "\n🏠 <i>Уютный домик восстановил больше сил!</i>" if "house" in pet["accessories"] else ""
    await message.answer(f"💤 <b>Сладкий сон...</b>{bonus_note}\n\n🔋 Энергия: <b>{pet['energy']}%</b>   |   🍗 Сытость: <b>{pet['hunger']}%</b>", parse_mode="HTML")
@dp.message(F.text == "🛍 Магазин аксессуаров")
async def open_shop(message: types.Message):
    pet = get_pet(message.from_user.id, message.from_user.first_name)
    await message.answer(f"🛍 <b>МАГАЗИН АКСЕССУАРОВ</b>\n<i>Экипировка навсегда усиливает твоего питомца!</i>\n━━━━━━━━━━━━━━━━━━━━━━\n💰 <b>Твой баланс:</b> {pet['coins']} монет", reply_markup=shop_keyboard(pet), parse_mode="HTML")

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
    await callback.message.edit_text(f"🛍 <b>МАГАЗИН АКСЕССУАРОВ</b>\n<i>Экипировка навсегда усиливает твоего питомца!</i>\n━━━━━━━━━━━━━━━━━━━━━━\n💰 <b>Твой баланс:</b> {pet['coins']} монет", reply_markup=shop_keyboard(pet), parse_mode="HTML")

@dp.message(F.text == "🧪 Лавка зелий")
async def open_potions(message: types.Message):
    pet = get_pet(message.from_user.id, message.from_user.first_name)
    await message.answer(f"🧪 <b>ЛАВКА АЛХИМИКА</b>\n<i>Магические эликсиры срабатывают мгновенно!</i>\n━━━━━━━━━━━━━━━━━━━━━━\n💰 <b>Твой баланс:</b> {pet['coins']} монет", reply_markup=potions_keyboard(), parse_mode="HTML")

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
    await callback.message.edit_text(f"🧪 <b>ЛАВКА АЛХИМИКА</b>\n<i>Магические эликсиры срабатывают мгновенно!</i>\n━━━━━━━━━━━━━━━━━━━━━━\n💰 <b>Твой баланс:</b> {pet['coins']} монет", reply_markup=potions_keyboard(), parse_mode="HTML")

@dp.message(F.text == "🎁 Ежедневный бонус")
async def daily_bonus(message: types.Message):
    pet = get_pet(message.from_user.id, message.from_user.first_name)
    now = int(time.time())
    passed = now - pet.get("last_bonus", 0)
    if passed < 86400:
        left = 86400 - passed
        await message.answer(f"⏳ <b>Сундук дня ещё закрыт!</b>\nВозвращайся через <b>{left // 3600} ч. {(left % 3600) // 60} мин.</b>", parse_mode="HTML")
        return
    bonus_coins = 100 + pet["level"] * 25
    bonus_xp = 40 + pet["level"] * 10
    pet["coins"] += bonus_coins
    pet["xp"] += bonus_xp
    pet["last_bonus"] = now
    leveled_up = check_level_up(pet)
    update_pet(message.from_user.id, pet)
    lvl_text = f"\n🎉 <b>НОВЫЙ УРОВЕНЬ: {pet['level']}!</b>" if leveled_up else ""
    await message.answer(f"🎁 <b>ЕЖЕДНЕВНЫЙ СУНДУК ОТКРЫТ!</b>\n━━━━━━━━━━━━━━━━━━━━━━\n💰 <b>+{bonus_coins}</b> монет   |   ✨ <b>+{bonus_xp}</b> XP{lvl_text}", parse_mode="HTML")

@dp.message(F.text == "🎰 Рулетка (50 💰)")
async def play_roulette(message: types.Message):
    pet = get_pet(message.from_user.id, message.from_user.first_name)
    if pet["coins"] < 50:
        await message.answer("❌ <b>Недостаточно золота!</b> Для ставки нужно <b>50 💰</b>.", parse_mode="HTML")
        return
    pet["coins"] -= 50
    roll = random.randint(1, 100)
    if roll <= 45:
        result_text = "💨 <i>Увы, шарик упал мимо...</i> Ставка сгорела (-50 💰)."
    elif roll <= 80:
        pet["coins"] += 100
        result_text = "🎉 <b>Победа!</b> Ты выиграл <b>100 💰</b> (чистый плюс +50 💰)!"
    elif roll <= 95:
        pet["xp"] += 75
        lvl = " 🎊 <b>Новый уровень!</b>" if check_level_up(pet) else ""
        result_text = f"🔮 <b>Редкий приз!</b> Выпал кристалл знаний: <b>+75 XP</b>!{lvl}"
    else:
        pet["coins"] += 250
        result_text = "💎 <b>ДЖЕКПОТ x5!</b> Невероятная удача: <b>+250 💰</b>!"
    update_pet(message.from_user.id, pet)
    await message.answer(f"🎰 <b>КОЛЕСО ФОРТУНЫ</b>\n━━━━━━━━━━━━━━━━━━━━━━\n{result_text}\n\n💰 <b>Баланс:</b> {pet['coins']} монет", parse_mode="HTML")

@dp.message(F.text == "🏆 Топ игроков")
async def leaderboard(message: types.Message):
    data = load_data()
    if not data:
        await message.answer("Пока нет ни одного питомца в рейтинге.")
        return
    sorted_pets = sorted(data.values(), key=lambda p: (p.get("boss_idx", 0), p.get("level", 1), p.get("coins", 0)), reverse=True)[:10]
    lines = ["🏆 <b>ЗАЛ СЛАВЫ (ТОП-10)</b>", "━━━━━━━━━━━━━━━━━━━━━━"]
    medals = ["🥇", "🥈", "🥉"]
    for idx, p in enumerate(sorted_pets, start=1):
        prefix = medals[idx - 1] if idx <= 3 else f"<b>{idx}.</b>"
        stage = get_stage(p.get("level", 1)).split()[0]
        lines.append(f"{prefix} {stage} <b>{p.get('name', 'Питомец')}</b> — Ур. <b>{p.get('level', 1)}</b> | 👹 {p.get('boss_idx', 0)}/5 ({p.get('coins', 0)} 💰)")
    await message.answer("\n".join(lines), parse_mode="HTML")

@dp.message(F.text == "✏️ Имя питомца")
async def ask_name(message: types.Message):
    pet = get_pet(message.from_user.id, message.from_user.first_name)
    pet["waiting_name"] = True
    update_pet(message.from_user.id, pet)
    await message.answer("✍️ <b>Введи новое имя для своего питомца</b> (до 20 символов):", parse_mode="HTML")

@dp.message()
async def handle_text(message: types.Message):
    pet = get_pet(message.from_user.id, message.from_user.first_name)
    if pet.get("waiting_name"):
        new_name = message.text.strip()[:20]
        if new_name:
            pet["name"] = new_name
            pet["waiting_name"] = False
            update_pet(message.from_user.id, pet)
            await message.answer(f"✅ <b>Имя изменено!</b> Теперь твоего героя зовут <b>{new_name}</b>.", reply_markup=main_keyboard(), parse_mode="HTML")
    else:
        await message.answer("Используй кнопки меню ниже 👇", reply_markup=main_keyboard())

async def setup_bot_profile():
    await bot.set_my_description(
        "🐉 ТАМАГОЧИ RPG: ЭВОЛЮЦИЯ И БОССЫ\n\n"
        "Вырасти собственного питомца от хрупкого яйца до Космического Бога!\n\n"
        "⚔️ Сражайся с 5 легендарными боссами\n"
        "📜 Проходи сюжетные главы и забирай награды\n"
        "🛍 Покупай мечи, короны, ракеты и магические зелья\n"
        "🏆 Соревнуйся с друзьями в Зале Славы\n\n"
        "👇 Нажми «ЗАПУСТИТЬ», чтобы начать приключение!"
    )
    await bot.set_my_short_description(
        "🐉 𝐓𝐀𝐌𝐀𝐆𝐎𝐓𝐂𝐇𝐈 𝐑𝐏𝐆 ⚔️\n"
        "🥚 Яйцо ➔ 🐉 Дракон ➔ 🌌 Бог\n"
        "📜 Сюжет • 👹 Боссы • 🛍 Шмот • 🏆 Топ"
    )
    await bot.set_my_commands([types.BotCommand(command="start", description="🐉 Начать игру / Главное меню")])

async def main():
    if not TOKEN:
        raise ValueError("Не задана переменная окружения TOKEN или BOT_TOKEN!")
    await setup_bot_profile()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
