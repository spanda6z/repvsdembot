from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    bot_token: str = Field(alias="BOT_TOKEN")
    group_id: int = Field(alias="GROUP_ID")
    admin_ids_raw: str = Field(default="", alias="ADMIN_IDS")

    website_url: str = Field(default="https://rep-vs-dem-meme-showdown-website.vercel.app/", alias="WEBSITE_URL")
    telegram_url: str = Field(default="https://t.me/+JgIo4fmcHAo0MDFh", alias="TELEGRAM_URL")
    x_url: str = Field(default="https://x.com/mattssw8", alias="X_URL")
    rep_mint: str = Field(default="Px42FCTjGgJAYhhPVMHXJRGCsSxQz1FGfta3jZapump", alias="REP_MINT")
    dem_mint: str = Field(default="3Xev8Kqzs32LjETGMXBjRQUnJgChXvA5fzbvApSzpump", alias="DEM_MINT")

    verification_timeout_seconds: int = Field(default=600, alias="VERIFICATION_TIMEOUT_SECONDS")
    welcome_delete_seconds: int = Field(default=30, alias="WELCOME_DELETE_SECONDS")
    max_messages_per_window: int = Field(default=6, alias="MAX_MESSAGES_PER_WINDOW")
    spam_window_seconds: int = Field(default=10, alias="SPAM_WINDOW_SECONDS")

    @property
    def admin_ids(self) -> set[int]:
        return {int(item.strip()) for item in self.admin_ids_raw.split(",") if item.strip()}


settings = Settings()
