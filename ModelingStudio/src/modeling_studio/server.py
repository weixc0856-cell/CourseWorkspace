"""Local model service access for ModelingStudio.

All calls go through ``shared.ai_runtime``: one cross-process lock, one server on
8080, and a server that is stopped only by the process that started it.
"""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path

from ai_runtime import (
    FileLock,
    LockTimeout,
    ModelRoute,
    ModelSpec,
    ServerBusy,
    ServerConfig,
    ServerStartError,
    is_healthy,
    model_ids,
    model_service,
    port_in_use,
    route_model,
)

import yaml
from ai_runtime.locks import default_gpu_lock_path

from .config import PROJECT_ROOT, WorkflowConfig

__all__ = [
    "ServerBusy",
    "ServerStartError",
    "LockTimeout",
    "is_healthy",
    "model_ids",
    "port_in_use",
    "managed_server",
    "managed_model",
    "probe",
]


def _gpu_path() -> Path | None:
    override = default_gpu_lock_path()
    if override is not None:
        return override
    workspace = PROJECT_ROOT.parent
    local = workspace / "config" / "local-paths.yaml"
    if not local.is_file():
        return None
    raw = (yaml.safe_load(local.read_text(encoding="utf-8")) or {}).get("gpu_lock")
    return (workspace / Path(raw).expanduser()).resolve() if raw else None


@contextmanager
def _local_locks(config, model_key, args):
    """Only local GPU routes need both the shared GPU and the 8080 service lock."""
    runtime = config.runtime
    options = dict(task_id=f"modeling:{model_key}", timeout_s=runtime.lock_timeout_s)
    service = FileLock(runtime.lock_path_resolved, stale_after_s=runtime.stale_after_s, **options)
    layers = next((args[i + 1] for i in reversed(range(len(args) - 1))
                   if args[i] in ("-ngl", "--gpu-layers", "--n-gpu-layers")), None)
    gpu = _gpu_path() if layers != "0" and (layers or "Vulkan0" in args) else None
    if gpu is None or gpu == service.path:
        with service:
            yield
        return
    with FileLock(gpu, stale_after_s=12 * 3600, **options), service:
        yield


def managed_server(config: WorkflowConfig, model_key: str, log_path: Path):
    """Ensure ``model_key`` is served on 8080 while holding the machine lock."""
    model: ModelSpec = config.model_spec(model_key)
    server: ServerConfig = config.server_config()
    lock = _local_locks(config, model_key, model.args)
    return model_service(server, model, lock, Path(log_path))


def probe(config: WorkflowConfig) -> dict:
    from ai_runtime import probe as runtime_probe

    payload = runtime_probe(config.server_config())
    lock = FileLock(config.runtime.lock_path_resolved)
    info = lock.read()
    payload["lock"] = info.to_dict() if info else None
    payload["lock_stale"] = lock.is_stale(info) if info else False
    return payload

@contextmanager
def _claude_route(config: WorkflowConfig):
    cc = config.claude_code
    yield ModelRoute(
        provider="claude_code",
        base_url="",
        api_key="",
        model=cc.model if cc else "",
        mode="claude_code",
    )


def managed_model(config: WorkflowConfig, model_key: str, log_path: Path, *, vision: bool = False):
    """Yield a local route, or an explicit remote route when 8080 is unavailable.

    Text stages use Claude Code when configured; vision stages always use the
    local/remote multimodal model.
    """
    cc = config.claude_code
    if (
        not vision
        and config.backend == "claude_code"
        and cc is not None
        and cc.enabled
        and cc.available()
    ):
        return _claude_route(config)
    if not vision and config.backend == "claude_code" and config.claude_code_fallback != "local_first":
        raise ServerStartError(
            "claude-code backend is unavailable; set backend=local_first or "
            "claude_code_fallback=local_first"
        )
    model: ModelSpec = config.model_spec(model_key)
    server: ServerConfig = config.server_config()
    lock = _local_locks(config, model_key, model.args)
    return route_model(
        server,
        model,
        lock,
        Path(log_path),
        remote=config.remote.runtime(),
        vision=vision,
    )
