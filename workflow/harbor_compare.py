"""Compare the three course models on the same Harbor tasks, one attempt per cell."""

import argparse
import json
import subprocess
import tempfile
from pathlib import Path

from filelock import FileLock, Timeout

from .generate import AGENTS, RELEASE
from .harbor_rewards import _harbor
from .tasks import load_tasks

JOB = "harbor-three-models"
AGENT = "workflow.harbor_model_agent:HarborModelAgent"


def job_config(tasks):
    return {
        "job_name": JOB,
        "jobs_dir": "jobs",
        "n_attempts": 1,
        "n_concurrent_trials": 3,
        "retry": {"max_retries": 0},
        "datasets": [{"path": "harbor/tasks", "task_names": tasks}],
        "agents": [{"import_path": AGENT, "model_name": agent.model, "n_concurrent": 1}
                   for agent in AGENTS],
    }


def report(job_dir, tasks):
    models = {agent.model: agent.key for agent in AGENTS}
    scores = {}
    notes = {}
    for path in sorted(job_dir.glob("*/result.json")):
        try:
            trial = json.loads(path.read_text())
        except (FileNotFoundError, json.JSONDecodeError):
            # --report-only may overlap Harbor writing the trial's result.
            print(f"No readable trial result yet: {path}")
            continue
        if not trial.get("finished_at"):
            continue
        task = Path(trial["task_id"]["path"]).name
        agent = trial["config"]["agent"]
        if agent.get("import_path") != AGENT or agent.get("model_name") not in models or task not in tasks:
            raise ValueError(f"Unexpected trial in this comparison: {path}")
        cell = (task, models[agent["model_name"]])
        if cell in scores:
            raise ValueError(f"Multiple attempts for {cell}: {path}")
        reward = ((trial.get("verifier_result") or {}).get("rewards") or {}).get("reward")
        error = trial.get("exception_info") or {}
        if type(reward) in (int, float) and reward in (0, 1):
            scores[cell] = int(reward)
        else:
            scores[cell] = None
        if error or scores[cell] is None:
            notes[cell] = f"{error.get('exception_type', 'No verifier reward')} ({path.parent.name})"

    print(f"\n{'Task':34}" + "".join(f"{key:>18}" for key in models.values()))
    for task in tasks:
        row = []
        for key in models.values():
            cell = (task, key)
            value = scores.get(cell)
            label = str(value) if value is not None else ("ungraded" if cell in scores else "pending")
            row.append(label + ("*" if cell in notes else ""))
        print(f"{task:34}" + "".join(f"{v:>18}" for v in row))
    rates = []
    for key in models.values():
        values = [scores.get((task, key)) for task in tasks]
        rate = "incomplete"
        if None not in values:
            passed = sum(values)
            rate = f"{passed}/{len(tasks)} ({passed / len(tasks):.0%})"
        rates.append(rate)
    print(f"{'Pass rate':34}" + "".join(f"{v:>18}" for v in rates))
    for cell, note in notes.items():
        print(f"* {' / '.join(cell)}: {note}")
    return "incomplete" not in rates


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report-only", action="store_true", help="Read saved trials without calling a model.")
    args = parser.parse_args(argv)
    tasks = sorted(task.task_id for task, _ in load_tasks(RELEASE / "tasks"))
    job_dir = RELEASE / "jobs" / JOB
    if args.report_only:
        if not report(job_dir, tasks):
            raise SystemExit("Comparison is incomplete.")
        return

    job_dir.parent.mkdir(parents=True, exist_ok=True)
    try:
        with FileLock(str(job_dir.parent / f".{JOB}.lock"), timeout=0):
            with tempfile.TemporaryDirectory() as scratch:
                config = Path(scratch) / "job.json"
                config.write_text(json.dumps(job_config(tasks)))
                result = subprocess.run([_harbor(), "run", "-c", str(config)], cwd=RELEASE)
            if result.returncode:
                if job_dir.exists():
                    report(job_dir, tasks)
                raise SystemExit(result.returncode)
            if not report(job_dir, tasks):
                raise SystemExit("Missing verifier rewards. See the trial exceptions above.")
    except Timeout:
        raise SystemExit("This comparison is running. Use --report-only to inspect progress.") from None
