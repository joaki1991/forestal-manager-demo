from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración de la aplicación, leída de variables de entorno."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://forestal:forestal@localhost:5439/forestal"
    catastro_wfs_url: str = "http://ovc.catastro.meh.es/INSPIRE/wfsCP.aspx"


settings = Settings()
