"""Run local regression suites from their own environments, without vendor sync."""

import os
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
PROJECTS = ("CourseControl", "ModelingStudio", "shared/ai_runtime", "ContentQA",
            "ManimSandbox", "KnowledgeStudio", "ReviewRunner")


def main():
    suites = [(project, ["discover", "-s", f"{project}/tests", "-t", project])
              for project in PROJECTS]
    suites.append(("CourseControl", ["test_vendor", "test_course_search",
                                     "test_t3_course_guards", "test_asset_review", "test_media_review"]))
    failed = []
    for project, args in suites:
        label = project if args[0] == "discover" else "scripts + integrations"
        python = ROOT / project / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        paths = [f"{project}/src", "shared/ai_runtime/src"]
        if args[0] != "discover":
            paths.extend(["scripts", "integrations"])
        print(f"== {label} ==", flush=True)
        env = dict(os.environ, PYTHONPATH=os.pathsep.join(str(ROOT / path) for path in paths))
        if not python.is_file():
            print(f"Missing {python}", file=sys.stderr)
            failed.append(label)
            continue
        if subprocess.run([python, "-B", "-X", "utf8", "-m", "unittest", *args],
                          cwd=ROOT, env=env).returncode:
            failed.append(label)
    if failed:
        print("Failed suites:", ", ".join(failed), file=sys.stderr)
    return int(bool(failed))


if __name__ == "__main__":
    sys.exit(main())
