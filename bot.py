import asyncio
import json
import logging
import os
import random
from datetime import datetime

from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command
from aiogram.types import Message, ChatMemberUpdated
from aiogram.filters import ChatMemberUpdatedFilter, IS_NOT_MEMBER, MEMBER

logging.basicConfig(level=logging.INFO)

# ===================== НАСТРОЙКИ =====================
BOT_TOKEN = "8972817831:AAHWVZxTgKFRtqlfi9ntgwI8fu_D7XkE3BU"

# Интервал в минутах (можно поменять на любое число)
INTERVAL_MINUTES = 30

# Приветственное сообщение при добавлении в группу
WELCOME_TEXT = "Привет! Долбаебы!"

# Файл для хранения участников по чатам
DATA_FILE = "chats.json"
# =====================================================

bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()


# ------- Работа с хранилищем участников -------
def load_data() -> dict:
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def save_data(data: dict):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def add_user(chat_id: int, user_id: int, name: str):
    data = load_data()
    chat_key = str(chat_id)
    if chat_key not in data:
        data[chat_key] = {}
    data[chat_key][str(user_id)] = name
    save_data(data)


# ------- Бота добавили в группу -------
@dp.my_chat_member()
async def on_added_to_group(event: ChatMemberUpdated):
    new_status = event.new_chat_member.status
    if new_status in ("member", "administrator"):
        try:
            await bot.send_message(event.chat.id, WELCOME_TEXT)
        except Exception as e:
            logging.error(f"Не смог написать в чат: {e}")


# ------- Запоминаем всех, кто пишет в чат -------
@dp.message(F.chat.type.in_({"group", "supergroup"}))
async def collect_users(message: Message):
    if message.from_user and not message.from_user.is_bot:
        name = message.from_user.full_name or message.from_user.username or "Человек"
        add_user(message.chat.id, message.from_user.id, name)


# ------- Команды управления -------
@dp.message(Command("start"))
async def cmd_start(message: Message):
    await message.answer(
        "Я бот.\n"
        f"Каждые {INTERVAL_MINUTES} минут выбираю случайного человека.\n"
        "Команды:\n"
        "/poke — выбрать жертву прямо сейчас"
    )


@dp.message(Command("poke"))
async def cmd_poke(message: Message):
    await pick_random_and_send(message.chat.id)


# ------- Выбор случайного человека -------
async def pick_random_and_send(chat_id: int):
    data = load_data()
    chat_users = data.get(str(chat_id), {})
    if not chat_users:
        try:
            await bot.send_message(chat_id, "Пока никого не знаю. Пусть кто-нибудь напишет в чат 😏")
        except Exception:
            pass
        return

    user_id, name = random.choice(list(chat_users.items()))
    text = f'<a href="tg://user?id={user_id}">{name}</a>, ты долдоеб!'
    try:
        await bot.send_message(chat_id, text)
    except Exception as e:
        logging.error(f"Ошибка отправки: {e}")


# ------- Фоновая задача по таймеру -------
async def scheduler():
    while True:
        await asyncio.sleep(INTERVAL_MINUTES * 60)
        data = load_data()
        for chat_id in list(data.keys()):
            await pick_random_and_send(int(chat_id))


async def main():
    asyncio.create_task(scheduler())
    logging.info("Бот запущен")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
