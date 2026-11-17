import os
import resource
import contextlib
from typing import Any

from sandbox.errors.exceptions import SandboxTimeoutError


# def _on_timeout(_: int, __: Any) -> None:
#     raise SandboxTimeoutError


# def current_virtual_bytes() -> int:
#     with open("/proc/self/statm") as statm_file:
#         virtual_memory_pages = int(statm_file.read().split()[0])
#     return virtual_memory_pages * os.sysconf("SC_PAGE_SIZE")


# @contextlib.contextmanager
# def memory_limit(max_memory_mb: int) -> Any:
#     soft_limit, hard_limit = resource.getrlimit(resource.RLIMIT_AS)

#     new_soft_limit = current_virtual_bytes() + max_memory_mb * 1024 * 1024
#     if hard_limit != resource.RLIM_INFINITY:
#         new_soft_limit = min(new_soft_limit, hard_limit)

#     resource.setrlimit(resource.RLIMIT_AS, (new_soft_limit, hard_limit))
#     try:
#         yield
#     finally:
#         resource.setrlimit(resource.RLIMIT_AS, (soft_limit, hard_limit))
