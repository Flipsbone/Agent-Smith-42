from pydantic import BaseModel, ConfigDict, Field


class AgentConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    max_iterations: int
    max_tokens: int
    output_token_limit: int
    timeout: int
    temperature: float = Field(default=0.0, ge=0.0, le=2.0)
    max_retries: int = Field(default=3, ge=1, le=10)


class MBPPConfig(AgentConfig):
    max_iterations: int = Field(default=10, ge=1, le=10)
    max_tokens: int = Field(default=1000, ge=42, le=1500)
    output_token_limit: int = Field(default=1500, ge=42, le=1500)
    timeout: int = Field(default=120, ge=1, le=120)


class SWEBenchConfig(AgentConfig):
    max_iterations: int = Field(default=30, ge=1, le=30)
    max_tokens: int = Field(default=5000, ge=42, le=10000)
    output_token_limit: int = Field(default=10000, ge=42, le=10000)
    timeout: int = Field(default=900, ge=1, le=900)
