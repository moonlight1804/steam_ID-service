class BaseEntity:
    def to_dict(self):
        return {}

    def __repr__(self):
        return f"{type(self).__name__}({self.to_dict()})"


#баны
class BanInfo(BaseEntity):
    def __init__(self, vac_banned, vac_bans_count, game_bans_count, community_banned,
                       days_since_last_ban):
        self.vac_banned = vac_banned
        self.vac_bans_count = vac_bans_count
        self.game_bans_count = game_bans_count
        self.community_banned = community_banned
        self.days_since_last_ban = days_since_last_ban

    def has_any_ban(self):
        return any((self.vac_banned, self.vac_bans_count, self.game_bans_count, self.community_banned))

    def to_dict(self):
        return {
            "vac_banned": self.vac_banned,
            "vac_bans_count": self.vac_bans_count,
            "game_bans_count": self.game_bans_count,
            "community_banned": self.community_banned,
            "days_since_last_ban": self.days_since_last_ban,
        }


#фон
class ProfileBackground(BaseEntity):
    def __init__(self, image_url=None, movie_webm_url=None, movie_mp4_url=None):
        self.image_url = image_url
        self.movie_webm_url = movie_webm_url
        self.movie_mp4_url = movie_mp4_url

    @property
    def has_video(self):
        return bool(self.movie_webm_url or self.movie_mp4_url)

    @property
    def is_empty(self):
        return not any((self.image_url, self.movie_webm_url, self.movie_mp4_url))

    def to_dict(self):
        return {
            "image_url": self.image_url,
            "movie_webm_url": self.movie_webm_url,
            "movie_mp4_url": self.movie_mp4_url,
        }


#игры
class GameStats(BaseEntity):
    def __init__(self, games_count, total_playtime_minutes, is_private, favorite_game_name=None,
                       favorite_game_minutes=None, total_value_usd=None):
        self.games_count = games_count
        self.total_playtime_minutes = total_playtime_minutes
        self.is_private = is_private
        self.favorite_game_name = favorite_game_name
        self.favorite_game_minutes = favorite_game_minutes
        self.total_value_usd = total_value_usd

    @property
    def favorite_game_hours(self):
        if self.favorite_game_minutes is None:
            return None
        return round(self.favorite_game_minutes / 60, 1)

    @property
    def total_hours(self):
        if self.total_playtime_minutes is None:
            return None
        return round(self.total_playtime_minutes / 60, 1)

    def to_dict(self):
        return {
            "games_count": self.games_count,
            "total_playtime_minutes": self.total_playtime_minutes,
            "is_private": self.is_private,
            "favorite_game_name": self.favorite_game_name,
            "favorite_game_minutes": self.favorite_game_minutes,
            "total_value_usd": self.total_value_usd,
            "total_hours": self.total_hours,
            "favorite_game_hours": self.favorite_game_hours,
        }


#профиль
class SteamProfile(BaseEntity):
    def __init__(self, steam_id, nickname, profile_url, avatar_url, is_public, games, bans,
                       created_at=None, background=None):
        self.steam_id = steam_id
        self.nickname = nickname
        self.profile_url = profile_url
        self.avatar_url = avatar_url
        self.is_public = is_public
        self.games = games
        self.bans = bans
        self.created_at = created_at
        self.background = background

    def to_dict(self):
        return {
            "steam_id": self.steam_id,
            "nickname": self.nickname,
            "profile_url": self.profile_url,
            "avatar_url": self.avatar_url,
            "is_public": self.is_public,
            "games": self.games.to_dict(),
            "bans": self.bans.to_dict(),
            "created_at": self.created_at,
            "background": self.background.to_dict() if self.background else None,
        }
