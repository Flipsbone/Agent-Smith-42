
from parsers.sandbox_config_parser import load_sandbox_config_from_json
from sandbox.sandbox import Sandbox

if __name__ == "__main__":
    sand_config = load_sandbox_config_from_json("configs/sandbox_config.json")
    s = Sandbox(sand_config)
    s.interactive()

