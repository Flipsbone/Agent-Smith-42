from enum import Enum


class ApiUrl(Enum):
    OPENROUTER = "https://openrouter.ai/api/v1"
    GOOGLE = "https://generativelanguage.googleapis.com/v1beta/openai"


class DefaultModel(Enum):
    OPENROUTER = "baidu/ernie-5.5-flash-preview:free"
    GOOGLE = "gemini-3.5-flash"


class ApiKeyFormat(Enum):
    OPENROUTER = "OPENROUTER_API_KEY"
    GOOGLE = "GOOGLE_API_KEY"
