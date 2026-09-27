#!/bin/sh
set -eu

sweep_root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
whetstone_root=/Users/Shared/Agent-Workspace/repos/personal/cortext1/whetstone
cd "$sweep_root"

PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$whetstone_root/src" python3 - <<'PY'
import hashlib
import json
from pathlib import Path
from whetstone.config import load_config
from whetstone.live import validate_live_config
from whetstone.scheduler import default_phase_1_scheduler

manifest = json.loads(Path('staging.json').read_text())
if Path('rounds').exists():
    raise SystemExit('Sweep output already exists; inspect it before staging another run.')
for entry in manifest['files']:
    path = Path(entry['staged_path'])
    if hashlib.sha256(path.read_bytes()).hexdigest() != entry['sha256']:
        raise SystemExit(f'Staged input changed: {path}; restage before execution.')
config = load_config(Path('orchestrator_config.yaml').resolve())
errors = validate_live_config(config)
if errors:
    raise SystemExit(json.dumps(errors))
profiles = [step.profile for step in default_phase_1_scheduler(
    config.review_profile_budgets, profile_set=config.review_profile_set
).steps]
assert profiles == manifest['profiles']
assert config.reviewer.model == manifest['model']
assert config.timeouts.reviewer_seconds == 360
assert not config.convergence.enabled
assert config.editor.command == '/usr/bin/false'
PY

PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$whetstone_root/src" \
python3 -m whetstone.cli diagnostic-sweep \
  --root "$sweep_root" \
  --config orchestrator_config.yaml \
  --reviewer-timeout-seconds 360
