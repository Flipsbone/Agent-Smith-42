
LINT_FLAG := --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs
TASK := ../cache/mbpp_task.json
SOLUTION := ../cache/mbpp_solution.json
MODEL := "openrouter/free"
PROVIDER := https://openrouter.ai/api/v1/chat/completions
SANDBOX_CONFIG := sandbox_template.json
URL := <URL>

install: Makefile
	uv sync
	mkdir -p cache


run-mbpp:
	cd student && uv run python -m agent_mbpp --task-file $(TASK) --output $(SOLUTION) --model-name $(MODEL) --provider-url $(PROVIDER)

run-swebench:
	cd student && uv run python -m agent_swebench --task-file $(TASK) --output $(SOLUTION) --model-name $(MODEL) --provider-url $(PROVIDER)

sandbox:
	uv run sandbox

custom_sandbox:
	uv run sandbox $(SANDBOX_CONFIG)

mbpp-tools-stdio:
	uv run sandbox --mcp-stdio "python mcp_tools_mbpp.py" $(SANDBOX_CONFIG)

mbpp-tools-http:
	uv run sandbox --mcp-server $(URL)

swebench-tools:
	uv run sandbox --mcp-stdio "python mcp_tools_swebench.py" $(SANDBOX_CONFIG)

moulinette-mbpp:
	cd moulinette && uv run moulinette_eval dump mbpp --output $(TASK)

moulinette-validate-mbpp:
	cd moulinette && uv run moulinette_eval validate mbpp $(TASK) $(SOLUTION)

clean:
	@find . -type d -name ".mypy_cache" -exec rm -rf {} +
	@find . -type d -name ".pytest_cache" -exec rm -rf {} +
	@find . -type d -name "__pycache__" -exec rm -rf {} +
	@find . -type d -name "logs" -exec rm -rf {} +
	@find . -type d -name "*.egg-info" -exec rm -rf {} +
	@find . -type d -name "*.DS_Store" -exec rm -rf {} +
	@rm -rf logs
	@rm -rf cache
	@rm -rf .venv
	@rm -rf configs
	@uv clean

lint:
	cd student && uv run -m flake8 agent_mbpp && uv run -m mypy $(LINT_FLAG) agent_mbpp
	cd sandbox && uv run -m flake8 sandbox && uv run -m mypy $(LINT_FLAG) sandbox


lint-strict:
	cd student && uv run -m flake8 agent_mbpp && uv run -m mypy $(LINT_FLAG) --strict agent_mbpp
	cd sandbox && uv run -m flake8 sandbox && uv run -m mypy $(LINT_FLAG) --strict sandbox

help:
	@echo "Available commands:"
	@echo "  make install                  - Install project dependencies"
	@echo "  make run                      - Execute the main script"
	@echo "  make debug                    - Run the main script in debug mode (pdb)"
	@echo "  make lint                     - Run flake8 and mypy with standard checks"
	@echo "  make lint-strict              - Run flake8 and mypy with strict checks"
	@echo "  make moulinette-mbpp          - Extract MBPP tasks with Moulinette"
	@echo "  make moulinette-validate-mbpp - Validate the MBPP solution with Moulinette"
	@echo "  make clean                    - Remove all temporary files and caches"

.PHONY: install run-mbpp run-swebench sandbox custom_sandbox mbpp-tools-stdio mbpp-tools-http swebench-tools moulinette-mbpp moulinette-validate-mbpp clean lint lint-strict help
