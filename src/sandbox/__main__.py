from models.sandbox_config import SandboxConfig
from sandbox.sandbox import Sandbox

if __name__ == "__main__":
    sand_config = SandboxConfig()
    s = Sandbox(sand_config)
    s.interactive()
