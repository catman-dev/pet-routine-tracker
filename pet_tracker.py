import argparse
import json
import os
import sys
from dataclasses import dataclass, asdict
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.json")


def iso_today() -> str:
    return date.today().isoformat()


def parse_iso(d: Optional[str]) -> Optional[date]:
    if not d:
        return None
    return datetime.strptime(d, "%Y-%m-%d").date()


def load_data() -> Dict[str, Any]:
    if not os.path.exists(DATA_FILE):
        return {"pets": [], "history": []}
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_data(data: Dict[str, Any]) -> None:
    tmp = DATA_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, DATA_FILE)


def norm(s: str) -> str:
    return s.strip().lower()


def find_pet(data: Dict[str, Any], pet_name: str) -> Optional[Dict[str, Any]]:
    key = norm(pet_name)
    for p in data.get("pets", []):
        if norm(p.get("name", "")) == key:
            return p
    return None


def ensure_tasks_list(pet: Dict[str, Any]) -> None:
    if "tasks" not in pet or not isinstance(pet["tasks"], list):
        pet["tasks"] = []


def find_task(pet: Dict[str, Any], task_name: str) -> Optional[Dict[str, Any]]:
    key = norm(task_name)
    ensure_tasks_list(pet)
    for t in pet["tasks"]:
        if norm(t.get("name", "")) == key:
            return t
    return None


def parse_rule(rule: str) -> Tuple[str, Optional[int]]:
    r = norm(rule)
    if r == "daily":
        return ("daily", None)
    if r == "weekly":
        return ("weekly", None)
    if r.startswith("every:"):
        try:
            n = int(r.split(":", 1)[1])
        except Exception:
            raise ValueError("Invalid rule. Use daily, weekly, or every:N (e.g. every:30).")
        if n <= 0:
            raise ValueError("Invalid rule. N must be > 0.")
        return ("every", n)
    raise ValueError("Invalid rule. Use daily, weekly, or every:N (e.g. every:30).")


def interval_days(rule_type: str, every_n: Optional[int]) -> int:
    if rule_type == "daily":
        return 1
    if rule_type == "weekly":
        return 7
    if rule_type == "every":
        return int(every_n or 0)
    return 0


def is_due(task: Dict[str, Any], on_date: date) -> bool:
    rt = task.get("rule_type")
    en = task.get("every_n")
    last = parse_iso(task.get("last_done"))
    days = interval_days(rt, en)
    if days <= 0:
        return False
    if last is None:
        return True
    return (on_date - last).days >= days


def cmd_add_pet(args: argparse.Namespace) -> None:
    data = load_data()
    name = args.name.strip()
    species = norm(args.species)
    if species not in ("cat", "dog"):
        print("Species must be: cat or dog")
        sys.exit(1)
    if find_pet(data, name):
        print("Pet already exists.")
        sys.exit(1)
    data["pets"].append({"name": name, "species": species, "tasks": []})
    save_data(data)
    print(f"Added pet: {name} ({species})")


def cmd_list_pets(args: argparse.Namespace) -> None:
    data = load_data()
    pets = data.get("pets", [])
    if not pets:
        print("No pets yet.")
        return
    for p in sorted(pets, key=lambda x: norm(x.get("name", ""))):
        print(f"- {p.get('name')} ({p.get('species')})")


def cmd_remove_pet(args: argparse.Namespace) -> None:
    data = load_data()
    key = norm(args.name)
    pets = data.get("pets", [])
    new_pets = [p for p in pets if norm(p.get("name", "")) != key]
    if len(new_pets) == len(pets):
        print("Pet not found.")
        sys.exit(1)
    data["pets"] = new_pets
    save_data(data)
    print("Removed pet.")


def cmd_add_task(args: argparse.Namespace) -> None:
    data = load_data()
    pet = find_pet(data, args.pet)
    if not pet:
        print("Pet not found.")
        sys.exit(1)
    task_name = args.task.strip()
    if find_task(pet, task_name):
        print("Task already exists for that pet.")
        sys.exit(1)
    rt, en = parse_rule(args.rule)
    ensure_tasks_list(pet)
    pet["tasks"].append({"name": task_name, "rule_type": rt, "every_n": en, "last_done": None})
    save_data(data)
    if rt == "every":
        print(f"Added task: {pet.get('name')} -> {task_name} (every:{en})")
    else:
        print(f"Added task: {pet.get('name')} -> {task_name} ({rt})")


def cmd_list_tasks(args: argparse.Namespace) -> None:
    data = load_data()
    pet = find_pet(data, args.pet)
    if not pet:
        print("Pet not found.")
        sys.exit(1)
    ensure_tasks_list(pet)
    tasks = pet["tasks"]
    if not tasks:
        print("No tasks yet for this pet.")
        return
    def keyf(t: Dict[str, Any]) -> str:
        return norm(t.get("name", ""))
    for t in sorted(tasks, key=keyf):
        rt = t.get("rule_type")
        en = t.get("every_n")
        last = t.get("last_done")
        if rt == "every":
            rule_str = f"every:{en}"
        else:
            rule_str = rt
        last_str = last if last else "never"
        print(f"- {t.get('name')} | {rule_str} | last_done: {last_str}")


def cmd_remove_task(args: argparse.Namespace) -> None:
    data = load_data()
    pet = find_pet(data, args.pet)
    if not pet:
        print("Pet not found.")
        sys.exit(1)
    ensure_tasks_list(pet)
    key = norm(args.task)
    before = len(pet["tasks"])
    pet["tasks"] = [t for t in pet["tasks"] if norm(t.get("name", "")) != key]
    if len(pet["tasks"]) == before:
        print("Task not found for that pet.")
        sys.exit(1)
    save_data(data)
    print("Removed task.")


def cmd_today(args: argparse.Namespace) -> None:
    data = load_data()
    pets = data.get("pets", [])
    if not pets:
        print("No pets yet.")
        return
    today = date.today()
    due_any = False
    for p in sorted(pets, key=lambda x: norm(x.get("name", ""))):
        ensure_tasks_list(p)
        due = [t for t in p["tasks"] if is_due(t, today)]
        if not due:
            continue
        due_any = True
        print(f"{p.get('name')} ({p.get('species')}):")
        for t in sorted(due, key=lambda x: norm(x.get("name", ""))):
            rt = t.get("rule_type")
            en = t.get("every_n")
            if rt == "every":
                rule_str = f"every:{en}"
            else:
                rule_str = rt
            last = t.get("last_done") if t.get("last_done") else "never"
            print(f"  - {t.get('name')} | {rule_str} | last_done: {last}")
    if not due_any:
        print("Nothing due today.")


def cmd_done(args: argparse.Namespace) -> None:
    data = load_data()
    pet = find_pet(data, args.pet)
    if not pet:
        print("Pet not found.")
        sys.exit(1)
    task = find_task(pet, args.task)
    if not task:
        print("Task not found for that pet.")
        sys.exit(1)
    d = iso_today()
    task["last_done"] = d
    data.setdefault("history", []).append({"date": d, "pet": pet.get("name"), "task": task.get("name")})
    save_data(data)
    print(f"Marked done: {pet.get('name')} -> {task.get('name')} ({d})")


def expected_in_days(rule_type: str, every_n: Optional[int], days_window: int) -> int:
    if rule_type == "daily":
        return days_window
    if rule_type == "weekly":
        return 1 if days_window >= 7 else 0
    if rule_type == "every":
        n = int(every_n or 0)
        if n <= 0:
            return 0
        return (days_window + n - 1) // n
    return 0


def cmd_report(args: argparse.Namespace) -> None:
    data = load_data()
    period = norm(args.period)
    if period != "week":
        print("Only 'week' is supported right now.")
        sys.exit(1)

    today = date.today()
    start = today - timedelta(days=6)
    hist = data.get("history", [])
    hist_recent = []
    for h in hist:
        hd = parse_iso(h.get("date"))
        if hd is None:
            continue
        if start <= hd <= today:
            hist_recent.append(h)

    pets = data.get("pets", [])
    if not pets:
        print("No pets yet.")
        return

    print(f"Report (last 7 days): {start.isoformat()} to {today.isoformat()}")
    total_expected = 0
    total_done = 0

    for p in sorted(pets, key=lambda x: norm(x.get("name", ""))):
        ensure_tasks_list(p)
        if not p["tasks"]:
            continue
        pet_expected = 0
        pet_done = 0
        rows = []
        for t in p["tasks"]:
            rt = t.get("rule_type")
            en = t.get("every_n")
            exp = expected_in_days(rt, en, 7)
            if exp == 0:
                continue
            done_count = 0
            for h in hist_recent:
                if norm(h.get("pet", "")) == norm(p.get("name", "")) and norm(h.get("task", "")) == norm(t.get("name", "")):
                    done_count += 1
            if done_count > exp:
                done_count = exp
            pet_expected += exp
            pet_done += done_count
            rule_str = f"every:{en}" if rt == "every" else rt
            rows.append((t.get("name"), rule_str, done_count, exp))

        if pet_expected == 0:
            continue

        total_expected += pet_expected
        total_done += pet_done

        pct = (pet_done / pet_expected) * 100 if pet_expected else 0.0
        print(f"\n{p.get('name')} ({p.get('species')}): {pet_done}/{pet_expected} ({pct:.1f}%)")
        for name, rule_str, done_c, exp_c in sorted(rows, key=lambda x: norm(x[0])):
            print(f"  - {name} | {rule_str} | done {done_c}/{exp_c}")

    overall = (total_done / total_expected) * 100 if total_expected else 0.0
    print(f"\nOverall: {total_done}/{total_expected} ({overall:.1f}%)")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="pet_tracker", add_help=True)
    sub = p.add_subparsers(dest="cmd", required=True)

    sp = sub.add_parser("add-pet")
    sp.add_argument("name")
    sp.add_argument("species")
    sp.set_defaults(func=cmd_add_pet)

    sp = sub.add_parser("list-pets")
    sp.set_defaults(func=cmd_list_pets)

    sp = sub.add_parser("remove-pet")
    sp.add_argument("name")
    sp.set_defaults(func=cmd_remove_pet)

    sp = sub.add_parser("add-task")
    sp.add_argument("pet")
    sp.add_argument("task")
    sp.add_argument("rule")
    sp.set_defaults(func=cmd_add_task)

    sp = sub.add_parser("list-tasks")
    sp.add_argument("pet")
    sp.set_defaults(func=cmd_list_tasks)

    sp = sub.add_parser("remove-task")
    sp.add_argument("pet")
    sp.add_argument("task")
    sp.set_defaults(func=cmd_remove_task)

    sp = sub.add_parser("today")
    sp.set_defaults(func=cmd_today)

    sp = sub.add_parser("done")
    sp.add_argument("pet")
    sp.add_argument("task")
    sp.set_defaults(func=cmd_done)

    sp = sub.add_parser("report")
    sp.add_argument("period")
    sp.set_defaults(func=cmd_report)

    return p


def main(argv: List[str]) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main(sys.argv[1:])




