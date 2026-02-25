"""
checkpoint_manager.py — Глобальная система чекпоинтов

Использование:
  python tools/checkpoint_manager.py save --label "После этапа 1: ВОР разобран"
  python tools/checkpoint_manager.py list
  python tools/checkpoint_manager.py status
  python tools/checkpoint_manager.py recover --id <checkpoint_id>
"""

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

WORKSPACE = Path("C:/Users/kuklev.d.s/clawd")
CHECKPOINT_DIR = WORKSPACE / "memory" / "checkpoints"
CHECKPOINT_INDEX = CHECKPOINT_DIR / "index.json"


def ensure_dirs():
    CHECKPOINT_DIR.mkdir(parents=True, exist_ok=True)


def load_index():
    if CHECKPOINT_INDEX.exists():
        with open(CHECKPOINT_INDEX, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"checkpoints": []}


def save_index(index):
    with open(CHECKPOINT_INDEX, "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, indent=2)


def cmd_save(args):
    ensure_dirs()
    now = datetime.now()
    ts = now.strftime("%Y%m%d_%H%M%S")
    label = args.label or f"Checkpoint {ts}"
    project = args.project or "general"

    checkpoint_id = f"ckpt_{ts}"
    checkpoint_file = CHECKPOINT_DIR / f"{checkpoint_id}.md"

    # Собрать информацию о текущем состоянии
    state_lines = [
        f"# Checkpoint: {label}",
        f"ID: {checkpoint_id}",
        f"Время: {now.strftime('%Y-%m-%d %H:%M:%S')}",
        f"Проект: {project}",
        "",
        "## Что было сделано",
        args.done or "(не указано)",
        "",
        "## Текущее состояние файлов",
    ]

    # Проверить наличие ключевых файлов
    tender_dir = WORKSPACE / "tender_muza"
    if tender_dir.exists():
        for section_dir in tender_dir.iterdir():
            if section_dir.is_dir():
                state_lines.append(f"\n### {section_dir.name}")
                for f in sorted(section_dir.glob("*.json")):
                    size = f.stat().st_size
                    state_lines.append(f"  - {f.name} ({size} bytes)")
                for f in sorted(section_dir.glob("*.md")):
                    size = f.stat().st_size
                    state_lines.append(f"  - {f.name} ({size} bytes)")

    state_lines += [
        "",
        "## Следующий шаг",
        args.next_step or "(не указан)",
        "",
        "## Открытые вопросы",
        args.questions or "(нет)",
        "",
        "## Инструкции для восстановления",
        "1. Прочитать этот файл",
        "2. Загрузить скилл tender-pricing/SKILL.md",
        "3. Продолжить с 'Следующий шаг' выше",
    ]

    with open(checkpoint_file, "w", encoding="utf-8") as f:
        f.write("\n".join(state_lines))

    # Обновить индекс
    index = load_index()
    index["checkpoints"].append({
        "id": checkpoint_id,
        "label": label,
        "project": project,
        "ts": now.isoformat(),
        "file": str(checkpoint_file),
        "next_step": args.next_step or "",
    })
    save_index(index)

    print(f"[OK] Checkpoint saved: {checkpoint_id}", flush=True)
    print(f"[OK] File: {checkpoint_file}", flush=True)
    return checkpoint_id


def cmd_list(args):
    index = load_index()
    checkpoints = index.get("checkpoints", [])

    if not checkpoints:
        print("[INFO] No checkpoints found", flush=True)
        return

    print(f"\n{'ID':<25} {'Label':<40} {'Time':<20}", flush=True)
    print("-" * 90, flush=True)
    for ckpt in reversed(checkpoints[-20:]):  # последние 20
        ts = ckpt.get("ts", "")[:16].replace("T", " ")
        label = ckpt.get("label", "")[:38]
        cid = ckpt.get("id", "")[:23]
        print(f"{cid:<25} {label:<40} {ts:<20}", flush=True)


def cmd_status(args):
    index = load_index()
    checkpoints = index.get("checkpoints", [])
    count = len(checkpoints)

    print(f"\n[STATUS] Total checkpoints: {count}", flush=True)

    if checkpoints:
        last = checkpoints[-1]
        print(f"[LAST] {last['id']}: {last['label']}", flush=True)
        print(f"       Time: {last['ts'][:16].replace('T', ' ')}", flush=True)
        print(f"       Next: {last.get('next_step', '(not set)')}", flush=True)

    # Проверить работающие проекты
    tender_dir = WORKSPACE / "tender_muza"
    if tender_dir.exists():
        print("\n[PROJECTS]", flush=True)
        for section_dir in tender_dir.iterdir():
            if section_dir.is_dir():
                files = list(section_dir.glob("*.json")) + list(section_dir.glob("*.md"))
                print(f"  tender_muza/{section_dir.name}: {len(files)} files", flush=True)


def cmd_recover(args):
    index = load_index()
    checkpoints = index.get("checkpoints", [])

    target_id = args.id
    found = None
    for ckpt in checkpoints:
        if ckpt["id"] == target_id or target_id in ckpt["id"]:
            found = ckpt
            break

    if not found:
        print(f"[ERROR] Checkpoint not found: {target_id}", flush=True)
        sys.exit(1)

    checkpoint_file = Path(found["file"])
    if checkpoint_file.exists():
        with open(checkpoint_file, "r", encoding="utf-8") as f:
            print(f.read(), flush=True)
    else:
        print(f"[ERROR] File not found: {checkpoint_file}", flush=True)
        print(f"[INFO] Checkpoint metadata: {json.dumps(found, ensure_ascii=False, indent=2)}", flush=True)


def main():
    parser = argparse.ArgumentParser(description="Checkpoint Manager")
    subparsers = parser.add_subparsers(dest="command")

    # save
    p_save = subparsers.add_parser("save", help="Save a checkpoint")
    p_save.add_argument("--label", "-l", help="Checkpoint label")
    p_save.add_argument("--project", "-p", help="Project name")
    p_save.add_argument("--done", "-d", help="What was done")
    p_save.add_argument("--next-step", "-n", help="Next step")
    p_save.add_argument("--questions", "-q", help="Open questions")

    # list
    subparsers.add_parser("list", help="List checkpoints")

    # status
    subparsers.add_parser("status", help="Current status")

    # recover
    p_recover = subparsers.add_parser("recover", help="Read a checkpoint")
    p_recover.add_argument("--id", required=True, help="Checkpoint ID")

    args = parser.parse_args()

    if args.command == "save":
        cmd_save(args)
    elif args.command == "list":
        cmd_list(args)
    elif args.command == "status":
        cmd_status(args)
    elif args.command == "recover":
        cmd_recover(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
