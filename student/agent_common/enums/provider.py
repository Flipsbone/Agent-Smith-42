from enum import Enum


class ApiUrl(Enum):
    MISTRAL = "https://api.mistral.ai/v1"
    OPENROUTER = "https://openrouter.ai/api/v1"
    GOOGLE = "https://generativelanguage.googleapis.com/v1beta/openai"


class DefaultModel(Enum):
    MISTRAL = "codestral-latest"
    OPENROUTER = "baidu/ernie-5.5-flash-preview:free"
    GOOGLE = "gemini-3.5-flash"


class ApiKeyFormat(Enum):
    MISTRAL = "MISTRAL_API_KEY"
    OPENROUTER = "OPENROUTER_API_KEY"
    GOOGLE = "GOOGLE_API_KEY"
