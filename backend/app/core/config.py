from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "西邮手册"
    app_env: str = "local"

    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-chat"

    qwen_api_key: str = ""
    debug_api_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    embedding_api_key: str = ""
    embedding_base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    embedding_model: str = "text-embedding-v4"

    cross_encoder_enabled: bool = True
    rerank_api_key: str = ""
    rerank_url: str = "https://dashscope.aliyuncs.com/api/v1/services/rerank/text-rerank/text-rerank"
    rerank_model: str = "qwen3-rerank"

    vlm_api_key: str = ""
    vlm_base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    vlm_model: str = "qwen-vl-plus"
    multimodal_enabled: bool = True

    database_url: str = "postgresql+psycopg://xiyou:xiyou@localhost:5432/xiyou_manual"
    redis_url: str = "redis://localhost:6379/0"
    vector_db: str = "chroma"
    chroma_path: str = "data/chroma"
    chroma_collection: str = "xiyou_manual_chunks"
    qdrant_url: str = ""
    qdrant_path: str = "data/qdrant_local"
    qdrant_collection: str = "xiyou_manual_chunks"
    embedding_dim: int = 1024

    crawler_delay_seconds: float = 1.0
    crawler_timeout_seconds: int = 20
    default_source_ttl_days: int = 7

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


settings = Settings()
