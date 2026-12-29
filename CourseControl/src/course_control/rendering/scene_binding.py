"""Production boundary between template previews and authored HTML shots."""
import json
import os
from pathlib import Path


def check_scene(workspace: Path, spec: Path, shot, size) -> list[str] | None:
    """Resolve a bound Explainer command, or None for ordinary CodeVideo."""
    folder = spec.parent.resolve()
    page = (folder / "index.html").resolve()
    roots = [workspace / "runtime/vendor/explainer-video",
             Path(os.getenv("EXPLAINER_VIDEO_ROOT") or workspace.parent / "explainer-video")]
    if any((parent / "PREVIEW_ONLY").exists() for parent in (folder, *folder.parents)) or any(
        page.is_relative_to((root / "styles").resolve()) for root in roots
    ):
        raise ValueError("PREVIEW_ONLY: author a local scene before production")
    if page.parent != folder:
        raise ValueError("Local scene index.html required")
    validation = getattr(shot, "validation", None) or {}
    binding = validation.get("explainer")
    html = page.read_text(encoding="utf-8-sig") if page.exists() else ""
    if binding is None and not any(token in html for token in (
        "ExplainerStage", "__EXPLAINER_READCHECK__", "/core/runtime/", "explainer-video"
    )):
        return None
    if not isinstance(binding, dict) or not html:
        raise ValueError("EXPLAINER_BINDING_REQUIRED: local index.html and validation.explainer")
    facts = binding.get("facts")
    if not isinstance(facts, list) or len(facts) < 2 or any(
        not isinstance(f, str) or not f.strip() for f in facts
    ) or len(set(f.strip() for f in facts)) < 2:
        raise ValueError("EXPLAINER_FACTS_REQUIRED: title and shot-specific evidence")
    source = spec.read_text(encoding="utf-8-sig")
    if any(f not in source or f not in html for f in facts):
        raise ValueError("EXPLAINER_FACT_MISMATCH: check SPEC and index.html")
    template = binding.get("template")
    if not isinstance(template, str) or not template.replace("-", "").replace("_", "").isalnum():
        raise ValueError("EXPLAINER_TEMPLATE_REQUIRED")
    demos = [root / "styles" / template / "demo/index.html" for root in roots]
    if not any(d.is_file() for d in demos):
        raise ValueError("EXPLAINER_TEMPLATE_UNKNOWN")
    for demo in demos:
        if demo.is_file() and "".join(demo.read_text(encoding="utf-8-sig").split()) == "".join(html.split()):
            raise ValueError("PREVIEW_ONLY: unmodified demo")
    w, h = size
    aspect = {(16, 9): "16:9", (9, 16): "9:16"}
    ratio = next((v for (a, b), v in aspect.items() if w*b == h*a), None)
    if not ratio:
        raise ValueError("Unsupported readcheck aspect")
    tool = next((r / "core/render/readcheck.mjs" for r in reversed(roots)
                 if (r / "core/render/readcheck.mjs").is_file()), None)
    if tool is None:
        raise ValueError("readcheck.mjs unavailable")
    return [str(workspace / "scripts/render-bound-scene.mjs"), str(tool.parent),
            str(page), ratio, str(max(w, h) / 1920), json.dumps(facts, ensure_ascii=False)]
