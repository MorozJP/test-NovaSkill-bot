import asyncio
import json
import logging
import os
import re
from pathlib import Path

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import SimpleEventIsolation
from aiogram.types import Message
from aiogram.utils.token import TokenValidationError
from dotenv import load_dotenv
from email_validator import EmailNotValidError, validate_email
from google.oauth2 import service_account

from sheets import GoogleSheets, SHEETS_SCOPE

BOT_USERNAME = "iloyouma_bot"
logger = logging.getLogger(__name__)


class ConfigurationError(Exception):
    pass


class EmailForm(StatesGroup):
    waiting_for_email = State()


def is_valid_email(value: str) -> bool:
    try:
        validate_email(value, check_deliverability=False)
    except EmailNotValidError:
        return False
    return True


def create_router(sheets: GoogleSheets) -> Router:
    router = Router()
    router.message.filter(F.chat.type == "private")

    @router.message(CommandStart())
    async def start(message: Message, state: FSMContext) -> None:
        await message.answer(
            "Отправьте email для записи в тестовую таблицу. "
            "Адрес будет доступен проверяющим задания."
        )
        await state.set_state(EmailForm.waiting_for_email)

    @router.message(EmailForm.waiting_for_email)
    async def receive_email(message: Message) -> None:
        email = (message.text or "").strip()
        if not is_valid_email(email):
            await message.answer("Пожалуйста, введите корректный email")
            return

        try:
            await sheets.append_email(email)
        except Exception:
            logger.warning("Google Sheets не подтвердил запись email")
            await message.answer("Не удалось подтвердить запись email. Попробуйте позже.")
            return

        await message.answer("Email сохранён")

    return router


def create_dispatcher(sheets: GoogleSheets) -> Dispatcher:
    dispatcher = Dispatcher(events_isolation=SimpleEventIsolation())
    dispatcher.include_router(create_router(sheets))
    return dispatcher


def load_credentials() -> service_account.Credentials:
    key_file = os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE", "").strip()
    key_json = os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON", "").strip()
    if bool(key_file) == bool(key_json):
        raise ConfigurationError(
            "Укажите ровно одну переменную: GOOGLE_SERVICE_ACCOUNT_FILE или GOOGLE_SERVICE_ACCOUNT_JSON."
        )

    try:
        if key_json:
            return service_account.Credentials.from_service_account_info(
                json.loads(key_json), scopes=[SHEETS_SCOPE]
            )
        return service_account.Credentials.from_service_account_file(
            str(Path(key_file).expanduser()), scopes=[SHEETS_SCOPE]
        )
    except Exception:
        raise ConfigurationError("Не удалось загрузить JSON-ключ сервисного аккаунта.") from None


async def main() -> None:
    load_dotenv(Path(__file__).with_name(".env"))
    token = os.getenv("BOT_TOKEN", "").strip()
    spreadsheet_id = os.getenv("GOOGLE_SPREADSHEET_ID", "").strip()
    if not token:
        raise ConfigurationError("Укажите BOT_TOKEN для @iloyouma_bot.")
    if not re.fullmatch(r"[A-Za-z0-9_-]+", spreadsheet_id):
        raise ConfigurationError("Укажите GOOGLE_SPREADSHEET_ID из адреса таблицы.")

    sheets = GoogleSheets(spreadsheet_id, load_credentials())
    try:
        bot = Bot(token=token)
    except TokenValidationError:
        raise ConfigurationError("Проверьте формат BOT_TOKEN.") from None

    async with bot.context():
        me = await bot.me()
        if (me.username or "").casefold() != BOT_USERNAME:
            raise ConfigurationError("BOT_TOKEN должен принадлежать @iloyouma_bot.")

        logger.info("Запущен @%s", BOT_USERNAME)
        dispatcher = create_dispatcher(sheets)
        await dispatcher.start_polling(bot, close_bot_session=False)


if __name__ == "__main__":
    # Сетевые исключения библиотек могут содержать URL с токеном.
    logging.basicConfig(level=logging.CRITICAL + 1, format="%(levelname)s: %(message)s")
    logger.setLevel(logging.INFO)
    try:
        asyncio.run(main())
    except ConfigurationError as error:
        logger.error("%s", error)
        raise SystemExit(1) from None
    except Exception:
        logger.error("Не удалось запустить бота. Проверьте настройки и доступ к Telegram.")
        raise SystemExit(1) from None
