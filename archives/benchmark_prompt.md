Create a benchmark script that runs my SWE-bench agent across multiple models and multiple tasks, and stores the results in a precise directory tree.

## Context
My agent is launched like this:

    cd student && uv run python -m agent_swebench --task-file <TASK_FILE> --output <OUTPUT> --model-name <MODEL> --provider-url <URL>

Tasks are files `tasks/1_swebench_task.json` ... `tasks/7_swebench_task.json`.

## Models to test (full model name -> folder name -> provider)
The folder name is the model name WITHOUT the provider prefix (everything before the first `/`). Keep any `:free` suffix.

| --model-name (sent to agent)           | Folder name                    | Provider   |
|----------------------------------------|--------------------------------|------------|
| gemini-3.5-flash-lite                  | gemini-3.5-flash-lite          | Google     |
| gemma-4-31b-it                         | gemma-4-31b-it                 | Google     |
| gemma-4-26b-a4b-it                     | gemma-4-26b-a4b-it             | Google     |
| openai/gpt-oss-120b                    | gpt-oss-120b                   | Groq       |
| qwen/qwen3.8-27                        | qwen3.8-27                     | Groq       |
| baidu/ernie-5.5-flash-preview:free     | ernie-5.5-flash-preview:free   | OpenRouter |
| nvidia/nemotron-3.5-super-vl:free      | nemotron-3.5-super-vl:free     | OpenRouter |
| particle-ai/particle-1:free            | particle-1:free                | OpenRouter |
| recursive/flint-v1.0:free              | flint-v1.0:free                | OpenRouter |
| liquid/lfm-3-1.7b:free                 | lfm-3-1.7b:free                | OpenRouter |

## Providers (provider -> base URL)
- Google (AI Studio, OpenAI-compatible endpoint): `https://generativelanguage.googleapis.com/v1beta/openai/`
- Groq: `https://api.groq.com/openai/v1`
- OpenRouter: `https://openrouter.ai/api/v1`

Put this mapping (models + providers + URLs) in a separate config file (`models.json`) that is easy to edit.

## Expected directory tree (at the root of the benchmark_result folder)

    .
    ├── <model_folder_name>/
    │   └── <N>_task/
    │       ├── logs/
    │       │   ├── agent.log          (agent stdout)
    │       │   ├── error.log          (agent stderr)
    │       │   └── validation.log     (PASS/FAIL from moulinette)
    │       └── solution_output.json   (the agent's --output file)
    tasks/
    ├── 1_swebench_task.json
    └── ... 7_swebench_task.json

`<N>_task` corresponds to `<N>_swebench_task.json`. Create all folders automatically.

## Features
1. create all folder
2. run agent_swebench for a task
3. mv logs dir in sub directory
4. run next task
