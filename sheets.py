import asyncio

from google.auth.transport.requests import AuthorizedSession
from google.oauth2.service_account import Credentials

SHEETS_SCOPE = "https://www.googleapis.com/auth/spreadsheets"
SHEET_TITLE = "Задача 2"


class SheetsWriteError(Exception):
    pass


class GoogleSheets:
    def __init__(self, spreadsheet_id: str, credentials: Credentials) -> None:
        self._url = f"https://sheets.googleapis.com/v4/spreadsheets/{spreadsheet_id}"
        self._credentials = credentials
        self._write_lock = asyncio.Lock()

    async def append_email(self, email: str) -> None:
        async with self._write_lock:
            await asyncio.to_thread(self._append_email, email)

    def _append_email(self, email: str) -> None:
        with AuthorizedSession(self._credentials, refresh_timeout=15) as session:
            metadata = session.get(
                self._url,
                params={"fields": "sheets(properties(sheetId,title))"},
                timeout=15,
            )
            metadata.raise_for_status()
            sheets = metadata.json().get("sheets", [])
            for sheet in sheets:
                properties = sheet["properties"]
                if properties["title"] == SHEET_TITLE:
                    sheet_id = properties["sheetId"]
                    break
            else:
                raise SheetsWriteError("Лист «Задача 2» не найден")

            response = session.post(
                f"{self._url}:batchUpdate",
                json={
                    "requests": [{
                        "appendCells": {
                            "sheetId": sheet_id,
                            "rows": [{"values": [{"userEnteredValue": {"stringValue": email}}]}],
                            "fields": "userEnteredValue",
                        },
                    }],
                },
                timeout=15,
            )
            response.raise_for_status()
            if response.status_code != 200:
                raise SheetsWriteError("Google Sheets не подтвердил запись")
