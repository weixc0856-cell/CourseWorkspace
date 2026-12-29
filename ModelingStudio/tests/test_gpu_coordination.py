import json
import os
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from ai_runtime import LockTimeout
from modeling_studio.server import _local_locks


class GpuCoordinationTests(unittest.TestCase):
    def test_gpu_blocked_cpu_allowed(self):
        with tempfile.TemporaryDirectory() as tmp:
            gpu = Path(tmp) / "mock-gpu.lock"
            service = Path(tmp) / "mock-service.lock"
            cfg = SimpleNamespace(runtime=SimpleNamespace(
                lock_path_resolved=service, lock_timeout_s=0, stale_after_s=3600))
            # A live two-hour video is older than the port lock TTL but still owns the GPU.
            owner = json.dumps(dict(pid=os.getpid(), name="video", created_at=time.time() - 7200))
            gpu.write_text(owner, encoding="utf-8")
            with patch.dict(os.environ, AI_GPU_LOCK_PATH=str(gpu)):
                with self.assertRaises(LockTimeout):
                    with _local_locks(cfg, "vision", ["-dev", "Vulkan0", "-ngl", "99"]):
                        self.fail("occupied GPU acquired")
                with _local_locks(cfg, "planner", ["-ngl", "0"]):
                    self.assertTrue(service.is_file())
                self.assertEqual(gpu.read_text(encoding="utf-8"), owner)
                gpu.unlink()
                with self.assertRaisesRegex(RuntimeError, "mock failure"):
                    with _local_locks(cfg, "vision", ["-ngl", "99"]):
                        self.assertTrue(gpu.is_file() and service.is_file())
                        raise RuntimeError("mock failure")
                self.assertFalse(gpu.exists() or service.exists())
