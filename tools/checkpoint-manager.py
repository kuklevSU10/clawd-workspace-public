#!/usr/bin/env python3
"""
Checkpoint Manager - управление состоянием задач

Использование:
  python checkpoint-manager.py init <project> <task>
  python checkpoint-manager.py update <project> <step> [--data key=value]
  python checkpoint-manager.py complete <project>
  python checkpoint-manager.py fail <project> <error>
  python checkpoint-manager.py status [project]
  python checkpoint-manager.py recover <project>
"""

import json
import sys
import os
from datetime import datetime
from pathlib import Path

WORKSPACE = Path(__file__).parent.parent
PROJECTS = WORKSPACE / "projects"


def get_checkpoint_path(project: str) -> Path:
    return PROJECTS / project / "checkpoint.json"


def load_checkpoint(project: str) -> dict | None:
    path = get_checkpoint_path(project)
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return None


def save_checkpoint(project: str, data: dict):
    path = get_checkpoint_path(project)
    path.parent.mkdir(parents=True, exist_ok=True)
    data["updated"] = datetime.now().isoformat()
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Checkpoint saved: {path}")


def cmd_init(project: str, task: str):
    """Инициализировать новый checkpoint"""
    data = {
        "task": task,
        "status": "in-progress",
        "step": "initialized",
        "started": datetime.now().isoformat(),
        "updated": datetime.now().isoformat(),
        "context": {},
        "outputs": [],
        "error": None
    }
    save_checkpoint(project, data)


def cmd_update(project: str, step: str, extra: dict = None):
    """Обновить шаг"""
    data = load_checkpoint(project)
    if not data:
        print(f"Error: No checkpoint for project '{project}'")
        sys.exit(1)
    
    data["step"] = step
    if extra:
        data["context"].update(extra)
    save_checkpoint(project, data)


def cmd_complete(project: str):
    """Отметить как завершённый"""
    data = load_checkpoint(project)
    if not data:
        print(f"Error: No checkpoint for project '{project}'")
        sys.exit(1)
    
    data["status"] = "completed"
    data["step"] = "done"
    save_checkpoint(project, data)
    print(f"Project '{project}' marked as completed")


def cmd_fail(project: str, error: str):
    """Отметить как упавший"""
    data = load_checkpoint(project)
    if not data:
        print(f"Error: No checkpoint for project '{project}'")
        sys.exit(1)
    
    data["status"] = "failed"
    data["error"] = error
    save_checkpoint(project, data)
    print(f"Project '{project}' marked as failed: {error}")


def cmd_status(project: str = None):
    """Показать статус проектов"""
    if project:
        data = load_checkpoint(project)
        if data:
            print(json.dumps(data, indent=2, ensure_ascii=False))
        else:
            print(f"No checkpoint for project '{project}'")
        return
    
    # Показать все проекты
    if not PROJECTS.exists():
        print("No projects directory")
        return
    
    found = False
    for proj_dir in PROJECTS.iterdir():
        if proj_dir.is_dir():
            cp = proj_dir / "checkpoint.json"
            if cp.exists():
                found = True
                data = json.loads(cp.read_text(encoding="utf-8"))
                status_icon = {
                    "in-progress": "[...]",
                    "completed": "[OK]",
                    "failed": "[FAIL]"
                }.get(data.get("status"), "[?]")
                print(f"{status_icon} {proj_dir.name}: {data.get('step')} ({data.get('task')})")
    
    if not found:
        print("No active checkpoints")


def cmd_recover(project: str):
    """Подготовить информацию для восстановления"""
    data = load_checkpoint(project)
    if not data:
        print(f"No checkpoint for project '{project}'")
        sys.exit(1)
    
    print("=== RECOVERY INFO ===")
    print(f"Project: {project}")
    print(f"Task: {data.get('task')}")
    print(f"Status: {data.get('status')}")
    print(f"Last step: {data.get('step')}")
    print(f"Started: {data.get('started')}")
    print(f"Updated: {data.get('updated')}")
    
    if data.get("error"):
        print(f"Error: {data.get('error')}")
    
    if data.get("context"):
        print("\nContext:")
        for k, v in data["context"].items():
            print(f"  {k}: {v}")
    
    if data.get("outputs"):
        print("\nOutputs:")
        for o in data["outputs"]:
            print(f"  - {o}")


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    
    cmd = sys.argv[1]
    
    if cmd == "init" and len(sys.argv) >= 4:
        cmd_init(sys.argv[2], sys.argv[3])
    elif cmd == "update" and len(sys.argv) >= 4:
        extra = {}
        for arg in sys.argv[4:]:
            if "=" in arg and arg.startswith("--data"):
                continue
            if "=" in arg:
                k, v = arg.split("=", 1)
                extra[k] = v
        cmd_update(sys.argv[2], sys.argv[3], extra if extra else None)
    elif cmd == "complete" and len(sys.argv) >= 3:
        cmd_complete(sys.argv[2])
    elif cmd == "fail" and len(sys.argv) >= 4:
        cmd_fail(sys.argv[2], sys.argv[3])
    elif cmd == "status":
        cmd_status(sys.argv[2] if len(sys.argv) > 2 else None)
    elif cmd == "recover" and len(sys.argv) >= 3:
        cmd_recover(sys.argv[2])
    else:
        print(__doc__)
        sys.exit(1)


if __name__ == "__main__":
    main()
