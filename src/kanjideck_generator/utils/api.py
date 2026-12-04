from urllib.parse import quote

import requests

from kanjideck_generator.config.api_key import ApiKeyError, resolve_api_key
from kanjideck_generator.config.config import Config


class KanjiApi:
    def __init__(self, api_key: str | None = None):
        self._api_key = api_key
        self.base_url = f"https://{Config.RAPID_API_HOST}/api"

    @property
    def headers(self) -> dict:
        key, _ = resolve_api_key(self._api_key)
        if not key:
            raise ApiKeyError("No Kanjilive API key found.")
        return {'x-rapidapi-host': Config.RAPID_API_HOST, 'x-rapidapi-key': key}

    def _get(self, path: str) -> requests.Response:
        response = requests.get(f"{self.base_url}{path}", headers=self.headers, timeout=60)
        if response.status_code == 401:
            raise ApiKeyError("Your Kanjilive API key was rejected (invalid key).")
        if response.status_code == 403:
            raise ApiKeyError("Your Kanjilive API key was rejected: the key is wrong, or your RapidAPI "
                              "account is not subscribed to the Kanji alive API yet.")
        if response.status_code == 429:
            raise ApiKeyError("Your Kanjilive API key has reached its request limit. Check your plan on RapidAPI.")
        return response

    def get_all_kanji_details(self):
        return self._get("/public/kanji/all")

    def get_kanji_details(self, kanji):
        return self._get(f"/public/kanji/{quote(kanji)}")

    def test_api_key(self) -> None:
        """Raise ApiKeyError (or RuntimeError) unless the key works."""
        response = self.get_kanji_details("日")
        if response.status_code != 200:
            raise RuntimeError(f"Kanjilive API request failed: HTTP {response.status_code}")
