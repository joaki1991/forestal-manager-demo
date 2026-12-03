from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración de la aplicación, leída de variables de entorno."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://forestal:forestal@localhost:5439/forestal"
    catastro_wfs_url: str = "http://ovc.catastro.meh.es/INSPIRE/wfsCP.aspx"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    @property
    def lista_cors(self) -> list[str]:
        """Orígenes permitidos, separados por comas en la variable de entorno."""
        return [origen.strip() for origen in self.cors_origins.split(",") if origen.strip()]


settings = Settings()
