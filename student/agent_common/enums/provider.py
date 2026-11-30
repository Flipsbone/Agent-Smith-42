OPENAI = "https://api.openai.com/v1"
ANTHROPIC = "https://api.anthropic.com/v1"
GOOGLE = "https://generativelanguage.googleapis.com/v1beta/openai"
OPENROUTER = "https://openrouter.ai/api/v1"
GROQ = "https://api.groq.com/openai/v1"
MISTRAL = "https://api.mistral.ai/v1"
DEEPSEEK = "https://api.deepseek.com"
TOGETHER = "https://api.together.xyz/v1"
CEREBRAS = "https://api.cerebras.ai/v1"
FIREWORKS = "https://api.fireworks.ai/inference/v1"


KEY_FORMAT = {
    OPENAI: "OPENAI_API_KEY",
    ANTHROPIC: "ANTHROPIC_API_KEY",
    GOOGLE: "GOOGLE_API_KEY",
    OPENROUTER: "OPENROUTER_API_KEY",
    GROQ: "GROQ_API_KEY",
    MISTRAL: "MISTRAL_API_KEY",
    DEEPSEEK: "DEEPSEEK_API_KEY",
    TOGETHER: "TOGETHER_API_KEY",
    CEREBRAS: "CEREBRAS_API_KEY",
    FIREWORKS: "FIREWORKS_API_KEY",
}

MODELS_PER_PROVIDER = {
    GOOGLE: [
        "gemini-3.6-flash",
        "gemini-3.5-flash-lite",
        "gemini-3.1-flash-lite",
        "gemma-4-31b-it",
        "gemma-4-26b-a4b-it",
    ],
    OPENROUTER: [
        "nvidia/nemotron-3-ultra-550b-a55b:free",
        "baidu/ernie-5.5-flash-preview:free",
        "nvidia/nemotron-3.5-super-vl:free",
        "particle-ai/particle-1:free",
        "nvidia/nemotron-3.5-lightning:free",
        "recursive/flint-v1.0:free",
        "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free",
        "liquid/lfm-3-1.7b:free",
        "google/gemma-4-26b-a4b-it:free",
        "google/gemma-4-31b-it:free",
        "openrouter/free",
    ],
    GROQ: [
        "openai/gpt-oss-120b",
        "openai/gpt-oss-20b",
        "qwen/qwen3.8-27b",
    ],
}
