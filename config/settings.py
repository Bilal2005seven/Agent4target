from __future__ import annotations

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Neo4j
    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_user: str = "neo4j"
    neo4j_password: str = "agent4target"

    # Redis
    redis_url: str = "redis://localhost:6379"

    # LLM
    llm_provider: str = "openai"  # openai | azure
    llm_api_key: str = ""
    llm_model: str = "gpt-4o-mini"
    azure_openai_endpoint: str = ""
    azure_openai_api_version: str = "2024-02-01"
    azure_openai_deployment: str = "gpt-4o-mini"

    # Scoring
    pagerank_alpha: float = 0.85
    pagerank_iterations: int = 20
    pagerank_seed_tdl: str = "Tclin"

    # DepMap
    depmap_data_dir: Path = Path("./data/depmap")

    # STRING API parameters
    string_min_score: int = 400    # Minimum combined interaction score (0–1000)
    string_limit: int = 50         # Max PPI neighbors to return per gene
    string_rate_limit: int = 10    # API rate limit (req/s)
    opentargets_rate_limit: int = 20

    def make_llm_client(self):
        if self.llm_provider == "azure":
            from langchain_openai import AzureChatOpenAI
            return AzureChatOpenAI(
                azure_endpoint=self.azure_openai_endpoint,
                azure_deployment=self.azure_openai_deployment,
                api_version=self.azure_openai_api_version,
                api_key=self.llm_api_key,
                model=self.llm_model,
                temperature=0,
            )
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model=self.llm_model,
            api_key=self.llm_api_key,
            temperature=0,
        )


settings = Settings()
