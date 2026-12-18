
# This file is responsible for loading all application settings

from functools import lru_cache

from pydantic import Field, SecretStr

from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):  

    # Settings loaded from environment variables

    api_keys: list[str] = Field(min_length=1)

    #this determines configured time out for communication with external courier service
    courier_timeout_seconds: float = Field(default=2.0,gt=0,) 

    # this stores a secret key for webhook authentication and signature verification and secretstr masks the value when displayed
    webhook_secret : SecretStr      # it is provided by pydantic to help prevent accidental exposure of sensitive values whn printing models

    courier_base_url: str = Field(
        default="http://127.0.0.1:8001"
    )

    #maximum courier concurrent requests which restricts the number of requests to process
    courier_max_concurrency: int = Field(
        default=10,
        ge=1,
    )

    model_config = SettingsConfigDict(
        env_file = ".env",
        env_file_encoding = "utf-8",
        extra = "ignore",
    )

# used to store the settings object in the cache without requiring again to create settings object
@lru_cache
def get_settings() -> Settings:
    return Settings()                #when we create an object of the settings it looks for configuration values and converts into python list