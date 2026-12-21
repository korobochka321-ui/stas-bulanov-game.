import os
import logging
from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.filters import Command, CommandStart
from aiogram.types import (
    Message,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    WebAppInfo,
    MenuButtonWebApp,
    BotCommand,
)
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application

logging.basicConfig(level=logging.INFO)

BOT_TOKEN = os.getenv("BOT_TOKEN")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET")
RENDER_EXTERNAL_URL = os.getenv("RENDER_EXTERNAL_URL")
PORT = int(os.getenv("PORT", "10000"))
GAME_URL = "https://korobochka321-ui.github.io/stas-bulanov-game./"

if not BOT_TOKEN:
    raise RuntimeError("Не задана переменная BOT_TOKEN")
if not WEBHOOK_SECRET:
    raise RuntimeError("Не задана переменная WEBHOOK_SECRET")
if not RENDER_EXTERNAL_URL:
    raise RuntimeError("Не найдена переменная RENDER_EXTERNAL_URL от Render")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


def game_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🎮 Играть", web_app=WebAppInfo(url=GAME_URL))]
        ]
    )


@dp.message(CommandStart())
async def start_handler(message: Message):
    await message.answer(
        "Добро пожаловать в игру «Стас Буланов — Зима»!\n\n"
        "Нажми кнопку ниже, чтобы начать игру прямо в Telegram.",
        reply_markup=game_keyboard(),
    )


@dp.message(Command("game"))
async def game_handler(message: Message):
    await message.answer("Запускай игру!", reply_markup=game_keyboard())


@dp.message(Command("help"))
async def help_handler(message: Message):
    await message.answer(
        "Команды бота:\n/start — открыть главное меню\n/game — запустить игру\n/help — помощь",
        reply_markup=game_keyboard(),
    )


async def on_startup(bot: Bot):
    webhook_url = f"{RENDER_EXTERNAL_URL.rstrip('/')}/webhook/{WEBHOOK_SECRET}"
    await bot.set_webhook(
        url=webhook_url,
        secret_token=WEBHOOK_SECRET,
        drop_pending_updates=True,
    )
    await bot.set_chat_menu_button(
        menu_button=MenuButtonWebApp(
            text="Играть",
            web_app=WebAppInfo(url=GAME_URL),
        )
    )
    await bot.set_my_commands([
        BotCommand(command="start", description="Открыть главное меню"),
        BotCommand(command="game", description="Запустить игру"),
        BotCommand(command="help", description="Помощь"),
    ])
    logging.info("Webhook установлен: %s", webhook_url)


async def on_shutdown(bot: Bot):
    await bot.delete_webhook()
    await bot.session.close()


dp.startup.register(on_startup)
dp.shutdown.register(on_shutdown)

app = web.Application()
app.router.add_get("/", lambda request: web.json_response({"status": "ok", "service": "Stas Bulanov Telegram Bot"}))
SimpleRequestHandler(
    dispatcher=dp,
    bot=bot,
    secret_token=WEBHOOK_SECRET,
).register(app, path=f"/webhook/{WEBHOOK_SECRET}")
setup_application(app, dp, bot=bot)

if __name__ == "__main__":
    web.run_app(app, host="0.0.0.0", port=PORT)
