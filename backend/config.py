from pathlib import Path
from functools import lru_cache
from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    knowledge_base_root: Path = Path(__file__).parent.parent / "knowledge-base"
    # validation_alias bypasses env_prefix so ANTHROPIC_API_KEY is read as-is
    anthropic_api_key: str = Field(default="", validation_alias="ANTHROPIC_API_KEY")

    model_config = {
        "env_prefix": "VAULT_",
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "ignore",
        "populate_by_name": True,
    }

    def model_post_init(self, __context) -> None:
        object.__setattr__(self, "knowledge_base_root", self.knowledge_base_root.resolve())


@lru_cache
def get_settings() -> Settings:
    return Settings()
