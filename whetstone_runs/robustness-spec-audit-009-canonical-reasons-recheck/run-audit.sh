#!/bin/sh
set -eu

audit_root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
whetstone_root=/Users/Shared/Agent-Workspace/repos/personal/cortext1/whetstone
cd "$audit_root"

# Verify the staged packet before invoking a live client. Refuse output reuse.
PYTHONDONTWRITEBYTECODE=1 python3 - <<'PY'
import hashlib
import json
from pathlib import Path

manifest = json.loads(Path('staging.json').read_text())
if Path('change_audit').exists():
    raise SystemExit('Audit output already exists; inspect it before staging a fresh run.')
for entry in manifest['files']:
    path = Path(entry['staged_path'])
    if hashlib.sha256(path.read_bytes()).hexdigest() != entry['sha256']:
        raise SystemExit(f'Staged input changed: {path}; restage before running.')
    if 'source_path' in entry:
        source = Path(entry['source_path'])
        if hashlib.sha256(source.read_bytes()).hexdigest() != entry['sha256']:
            raise SystemExit(f'Source changed after staging: {source}; restage before running.')
PY

PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$whetstone_root/src" \
python3 -m whetstone.cli audit-change \
  --root "$audit_root" \
  --notes "$audit_root/audit-notes.md" \
  --spec "$audit_root/inputs/specs/runtime-contract.md" \
  --spec "$audit_root/inputs/specs/compatibility.md" \
  --spec "$audit_root/inputs/docs/operations.md" \
  --spec "$audit_root/inputs/contracts/tickerd.runtime-capabilities.v1.json" \
  --profile consistency \
  --client codex \
  --command /Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex \
  --model gpt-5.6-sol \
  --client-version "$(/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex --version)" \
  --timeout-seconds 360
