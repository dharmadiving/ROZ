"""Fail-closed supervisor for Roz's bounded local autonomy phases."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .peer_readiness import assess_peer_readiness


PHASES = (
    ("local_orchestration", "Local checkpoints and recovery", True),
    ("synthetic_validation", "Synthetic screening, tailoring and evidence review", True),
    ("external_browser", "Employer-browser provider and visible handoff", False),
    ("external_submission", "Credentialed submission with visible confirmation", False),
)


class AutonomySupervisor:
    """Expose the safe automation boundary without enabling external actions."""

    def __init__(self, root: Path):
        self.root = Path(root)

    def plan(self) -> dict[str, Any]:
        readiness = assess_peer_readiness("local-demo")
        return {
            "status": "synthetic_only",
            "safe_to_enable": False,
            "phases": [
                {"name": name, "description": description, "status": "ready" if local else "blocked", "external": not local}
                for name, description, local in PHASES
            ],
            "readiness": readiness,
            "next_action": "Run the synthetic phases; stop before external browser or submission work.",
        }

    def specialist_plan(self) -> dict[str, Any]:
        """Return the ten-role agent plan; execution remains local and synthetic."""
        from .specialist_agents import RozAgentOrchestrator
        return RozAgentOrchestrator().plan()

    def run_specialists(self, fixture: dict[str, Any]) -> dict[str, Any]:
        """Execute ten deterministic specialist passes over an explicitly synthetic fixture."""
        from .specialist_agents import RozAgentOrchestrator
        return RozAgentOrchestrator().run(fixture)

    def run_synthetic(self, *, run_id="synthetic-supervised-1", max_steps=None):
        """Checkpoint completed demo steps only. Recompute evidence on every run."""
        import json
        import re
        from .community_store import local, workspace, write_output
        from .community_example import JOBS, PROFILE
        from .community_engine import evaluate

        if not re.fullmatch(r"[a-z0-9-]{1,48}", run_id):
            raise ValueError("Invalid demo identifier")
        root = workspace(self.root)
        root.mkdir(mode=0o700, parents=True, exist_ok=True)
        path = local(root, "roz-demo-" + run_id + ".json")
        stages = ["screen", "specialists", "report"]
        done = []
        if path.exists():
            state = json.loads(path.read_text(encoding="utf-8"))
            done = state["completed_stages"]
            if state.get("run_id") != run_id or done not in [stages[:n] for n in range(4)]:
                raise ValueError("Invalid checkpoint")
        limit = len(stages) if max_steps is None else len(done) + max_steps
        result = dict(run_id=run_id, synthetic_only=True, safe_to_enable=False,
                      external_actions_performed=False, completed_stages=done)
        for i, stage in enumerate(stages):
            if i >= limit:
                return dict(result, status="interrupted", next_stage=stage)
            if stage == "screen":
                rows = evaluate(PROFILE, JOBS)
            elif stage == "specialists":
                fixture = {
                    "mode": "synthetic",
                    "jobs": [dict({k: row[k] for k in ("company", "title", "location", "requirements",
                                                     "salary", "description")}, age_days=i)
                             for i, row in enumerate(rows)],
                    "profile": {"skills": PROFILE["skills"], "verified_claims": PROFILE["evidence"]},
                    "applications": [{"company": rows[0]["company"], "title": rows[0]["title"],
                                      "status": "submitted"}],
                }
                packet = self.run_specialists(fixture)
            else:
                result.update(packet)
                result["screening"] = [{"company": r["company"], "status": r["status"],
                                        "reasons": r["reasons"]} for r in rows]
            if i >= len(done):
                done.append(stage)
                write_output(root, path.name, json.dumps(dict(run_id=run_id, completed_stages=done)))
        return dict(result, status="completed")


def main(argv):
    import argparse
    import json
    import tempfile
    parser = argparse.ArgumentParser(description="Fictional ROZ Agent 2.0 exercises")
    parser.add_argument("command", choices=["plan", "specialists", "run"])
    parser.add_argument("--data-root", type=Path, help="dedicated local demo directory outside Git")
    parser.add_argument("--max-steps", type=int, choices=range(1, 4))
    args = parser.parse_args(argv)
    with tempfile.TemporaryDirectory() as temp:
        supervisor = AutonomySupervisor(args.data_root or Path(temp).resolve())
        if args.command == "plan":
            result = supervisor.plan()
        elif args.command == "specialists":
            result = supervisor.specialist_plan()
        else:
            try:
                result = supervisor.run_synthetic(max_steps=args.max_steps)
            except (ValueError, OSError, KeyError, TypeError, AttributeError, RecursionError):
                parser.error("Check the local demo path and checkpoint.")
        print(json.dumps(result, indent=2))
    return 0
