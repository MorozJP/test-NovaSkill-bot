# @iloyouma_bot

Вторая задача тестового задания LENIVINS.AI. После `/start` бот принимает email в личном чате и сохраняет его в столбец A листа «Задача 2» существующей Google-таблицы. Запись добавляется после последней строки с данными на этом листе. Бот подтверждает запись сообщением «Email сохранён» после ответа Google Sheets API. Следующий адрес можно отправить сразу, без повторного `/start`.

## Доступ к таблице

1. Включите Google Sheets API в проекте Google Cloud, создайте сервисный аккаунт и скачайте его JSON-ключ.
2. Поделитесь существующей таблицей с адресом `client_email` из ключа и назначьте ему роль «Редактор». Проверьте, что лист называется «Задача 2».
3. Скопируйте ID таблицы из её URL между `/spreadsheets/d/` и следующим `/`.

## Локальный запуск

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

В `.env` укажите `BOT_TOKEN` для `@iloyouma_bot`, `GOOGLE_SPREADSHEET_ID` и `GOOGLE_SERVICE_ACCOUNT_FILE` с путём к JSON-ключу. `GOOGLE_SERVICE_ACCOUNT_JSON` оставьте пустой. Храните ключ вне папки проекта.

```bash
python main.py
```

## Bothost

1. Создайте Telegram-бота на Bothost из репозитория с этим проектом или загрузите архив исходников. В поле токена укажите токен `@iloyouma_bot`. Bothost передаст его как `BOT_TOKEN`. [Быстрый старт Bothost](https://bothost.ru/docs/getting-started)
2. В дополнительных настройках включите «Использовать собственный Dockerfile». Проект использует Python 3.11 и запускает `main.py` в режиме long polling. Для этого режима веб-интерфейс и webhook в Bothost не требуются. [Dockerfile на Bothost](https://bothost.ru/docs/custom-dockerfile)
3. В «Переменных окружения» задайте `GOOGLE_SPREADSHEET_ID` и `GOOGLE_SERVICE_ACCOUNT_JSON`. Значение второй переменной — полный JSON ключа в одну строку. Сохраните последовательности `\n` внутри `private_key` и вставьте JSON без внешних кавычек. `GOOGLE_SERVICE_ACCOUNT_FILE` на Bothost оставьте пустой. [Переменные окружения Bothost](https://bothost.ru/docs/environment-variables)
4. Запустите бота на Bothost. При переходе с локального запуска сначала остановите локальный процесс, чтобы с одним токеном работал один экземпляр.

Добавляйте в репозиторий или архив только исходники и `.env.example`. Храните `.env`, JSON-ключ и токен локально или в настройках Bothost.

## Тесты

```bash
python -m unittest discover -s tests -v
```

Тесты используют заглушки Telegram и Google Sheets и запускаются без `.env` и сетевых запросов.
