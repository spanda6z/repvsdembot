from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    bot_token: str = Field(alias="BOT_TOKEN")
    group_id: int = Field(alias="GROUP_ID")
    admin_ids_raw: str = Field(default="", alias="ADMIN_IDS")

    website_url: str = Field(default="https://rep-vs-dem-meme-showdown-website.vercel.app/", alias="WEBSITE_URL")
    telegram_url: str = Field(default="https://t.me/+JgIo4fmcHAo0MDFh", alias="TELEGRAM_URL")
    x_url: str = Field(default="https://x.com/mattssw8", alias="X_URL")
    rep_mint: str = Field(default="Px42FCTjGgJAYhhPVMHXJRGCsSxQz1FGfta3jZapump", alias="REP_MINT")
    dem_mint: str = Field(default="3Xev8Kqzs32LjETGMXBjRQUnJgChXvA5fzbvApSzpump", alias="DEM_MINT")

    alchemy_rpc_url: str = Field(default="", alias="ALCHEMY_RPC_URL")\n    alchemy_poll_seconds: int = Field(default=15, ge=5, le=120, alias="ALCHEMY_POLL_SECONDS")\n\n    database_path: str = Field(default="data/repdem.sqlite3", alias="DATABASE_PATH")
    verification_timeout_seconds: int = Field(default=600, ge=60, le=3600, alias="VERIFICATION_TIMEOUT_SECONDS")
    max_messages_per_window: int = Field(default=8, ge=3, le=30, alias="MAX_MESSAGES_PER_WINDOW")
    spam_window_seconds: int = Field(default=10, ge=3, le=60, alias="SPAM_WINDOW_SECONDS")
    spam_mute_seconds: int = Field(default=60, ge=10, le=3600, alias="SPAM_MUTE_SECONDS")

    @property
    def admin_ids(self) -> set[int]:
        return {int(item.strip()) for item in self.admin_ids_raw.split(",") if item.strip()}


settings = Settings()
