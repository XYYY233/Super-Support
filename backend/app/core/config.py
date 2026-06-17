from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Support AI Workbench API"
    env: str = "dev"
    database_url: str = "postgresql+psycopg2://postgres:postgres@localhost:5432/support_ai"

    dashscope_api_key: str = Field(default="", alias="DASHSCOPE_API_KEY")
    dashscope_workspace_id: str = Field(default="", alias="DASHSCOPE_WORKSPACE_ID")
    dashscope_base_url: str = Field(default="", alias="DASHSCOPE_BASE_URL")
    qwen_model: str = Field(default="qwen-plus", alias="QWEN_MODEL")
    openai_temperature: float = Field(default=0.1, alias="OPENAI_TEMPERATURE")
    review_import_limit: int = Field(default=500, alias="REVIEW_IMPORT_LIMIT")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def compatible_base_url(self) -> str:
        if self.dashscope_base_url:
            return self.dashscope_base_url
        if self.dashscope_workspace_id:
            return (
                "https://"
                f"{self.dashscope_workspace_id}.cn-beijing.maas.aliyuncs.com/"
                "compatible-mode/v1"
            )
        return "https://dashscope.aliyuncs.com/compatible-mode/v1"


@lru_cache
def get_settings() -> Settings:
    return Settings()
