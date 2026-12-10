from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    BOT_TOKEN: str
    OWNER_ID: int
    MONGO_URI: str
    WEBHOOK_SECRET: str
    PUBLIC_URL: str = ""
    RENDER_EXTERNAL_URL: str = ""
    LOG_CHANNEL: int | None = None
    SUPPORT_CHAT: str = "https://t.me/telegram"
    PORT: int = 10000
    DB_NAME: str = "groupguard"
    SUDO_IDS: str = ""

    @property
    def base_url(self) -> str:
        return (self.PUBLIC_URL or self.RENDER_EXTERNAL_URL).rstrip("/")

    @property
    def webhook_path(self) -> str:
        return f"/webhook/{self.WEBHOOK_SECRET}"

    @property
    def sudo_list(self) -> set[int]:
        ids = {int(x) for x in self.SUDO_IDS.split(",") if x.strip().isdigit()}
        ids.add(self.OWNER_ID)
        return ids


settings = Settings()
