from datetime import datetime

import requests

from .models import BanInfo, GameStats, ProfileBackground, SteamProfile

STEAM_CDN_BASE = "https://cdn.fastly.steamstatic.com/steamcommunity/public/images/"


def _build_asset_url(path):
    if not path:
        return None
    if path.startswith(("http://", "https://")):
        return path
    return STEAM_CDN_BASE + path.lstrip("/")


class SteamAPIError(Exception):
    pass


class ProfileNotFoundError(SteamAPIError):
    pass


class SteamAPIClient:
    def __init__(self, api_key, timeout=10.0):
        if not api_key or not api_key.strip():
            raise ValueError("Не задан STEAM_API_KEY")
        self.__api_key = api_key.strip()
        self.timeout = timeout

    def _get(self, endpoint, params):
        params["key"] = self.__api_key
        try:
            response = requests.get(
                f"https://api.steampowered.com/{endpoint}",
                params=params,
                timeout=self.timeout,
            )
            response.raise_for_status()
            return response.json()
        except (requests.RequestException, ValueError):
            raise SteamAPIError("Ошибка запроса к Steam API")

    #поиск ID
    def resolve_steam_id(self, query):
        query = query.strip()
        if "steamcommunity.com" in query:
            query = query.rstrip("/").split("/")[-1]
        if len(query) == 17 and query.isdigit():
            return query
        data = self._get("ISteamUser/ResolveVanityURL/v0001/", {"vanityurl": query})
        steam_id = data["response"].get("steamid")
        if not steam_id:
            raise ProfileNotFoundError("Профиль не найден")
        return steam_id

    def get_player_summary(self, steam_id):
        data = self._get("ISteamUser/GetPlayerSummaries/v0002/", {"steamids": steam_id})
        players = data["response"]["players"]
        if not players:
            raise ProfileNotFoundError("Профиль не найден")
        return players[0]

    def _get_store_prices(self, appids):
        try:
            response = requests.get(
                "https://store.steampowered.com/api/appdetails",
                params={"appids": ",".join(map(str, appids)), "cc": "us", "filters": "price_overview"},
                timeout=self.timeout,
            )
            response.raise_for_status()
            data = response.json()
        except (requests.RequestException, ValueError):
            raise SteamAPIError("Ошибка запроса к Steam Store")
        if not isinstance(data, dict):
            raise SteamAPIError("Некорректный ответ Steam Store")
        return data

    #стоимость
    def get_games_total_value_usd(self, appids, batch_size=100):
        if not appids:
            return 0.0
        total_usd = 0.0
        received = False
        for start in range(0, len(appids), batch_size):
            try:
                data = self._get_store_prices(appids[start:start + batch_size])
            except SteamAPIError:
                continue
            received = True
            for entry in data.values():
                if not isinstance(entry, dict) or not entry.get("success"):
                    continue
                if not isinstance(entry.get("data"), dict):
                    continue
                price = entry["data"].get("price_overview")
                if isinstance(price, dict) and price.get("currency") == "USD":
                    cents = price.get("initial") or price.get("final") or 0
                    if isinstance(cents, int):
                        total_usd += cents / 100
        return total_usd if received else None

    #статистика игр
    def get_game_stats(self, steam_id):
        data = self._get("IPlayerService/GetOwnedGames/v0001/", {
            "steamid": steam_id, "include_played_free_games": True, "include_appinfo": True,
        })["response"]
        if "games" not in data:
            return GameStats(None, None, True)
        stats = GameStats(data["game_count"], 0, False)
        appids = []
        for game in data["games"]:
            if "appid" in game:
                appids.append(game["appid"])
            minutes = game["playtime_forever"]
            stats.total_playtime_minutes += minutes
            if minutes > (stats.favorite_game_minutes or 0):
                stats.favorite_game_name = game.get("name") or f"AppID {game['appid']}"
                stats.favorite_game_minutes = minutes
        stats.total_value_usd = self.get_games_total_value_usd(appids)
        return stats

    #фон
    def get_profile_background(self, steam_id):
        try:
            data = self._get("IPlayerService/GetProfileItemsEquipped/v1/", {"steamid": steam_id})
            bg = data.get("response", {}).get("profile_background") or {}
            background = ProfileBackground(
                image_url=_build_asset_url(bg.get("image_large")),
                movie_webm_url=_build_asset_url(bg.get("movie_webm")),
                movie_mp4_url=_build_asset_url(bg.get("movie_mp4")),
            )
        except (SteamAPIError, AttributeError, TypeError):
            return None
        return None if background.is_empty else background

    def get_ban_info(self, steam_id):
        data = self._get("ISteamUser/GetPlayerBans/v1/", {"steamids": steam_id})
        player = data["players"][0]
        return BanInfo(
            vac_banned=player["VACBanned"],
            vac_bans_count=player["NumberOfVACBans"],
            game_bans_count=player["NumberOfGameBans"],
            community_banned=player["CommunityBanned"],
            days_since_last_ban=player["DaysSinceLastBan"],
        )

    #профиль
    def fetch_profile(self, query):
        steam_id = self.resolve_steam_id(query)
        player = self.get_player_summary(steam_id)
        created_at = None
        if "timecreated" in player:
            created_at = datetime.fromtimestamp(player["timecreated"]).strftime("%Y-%m-%d")
        return SteamProfile(
            steam_id=steam_id,
            nickname=player["personaname"],
            profile_url=player["profileurl"],
            avatar_url=player["avatarfull"],
            created_at=created_at,
            is_public=player["communityvisibilitystate"] == 3,
            games=self.get_game_stats(steam_id),
            bans=self.get_ban_info(steam_id),
            background=self.get_profile_background(steam_id),
        )
