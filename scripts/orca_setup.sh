#!/usr/bin/env bash
set -euo pipefail

root=$(git rev-parse --show-toplevel)
WORKTREE_ROOT=$(cd "$root" && pwd -P)
cd "$WORKTREE_ROOT"
venv="$WORKTREE_ROOT/.venv"
python="$venv/bin/python"

fail() {
    printf 'Orca setup: %s\n' "$1" >&2
    exit 1
}

[[ ! -L "$venv" ]] || fail ".venv is a symlink, refusing to install"

if command -v uv >/dev/null 2>&1; then
    installer=uv
    if [[ ! -e "$venv" ]]; then
        uv venv --python ">=3.13" "$venv"
    fi
else
    installer=pip
    python3 -I -c 'import sys; sys.exit(sys.version_info < (3, 13))' ||
        fail "python3 >= 3.13 is required without uv"
    if [[ ! -e "$venv" ]]; then
        python3 -m venv "$venv"
    fi
fi

[[ ! -L "$venv" && -f "$python" && -x "$python" ]] || fail "invalid .venv or missing executable bin/python"
"$python" -I - "$WORKTREE_ROOT" <<'PY'
from pathlib import Path
import sys

if sys.version_info < (3, 13):
    raise SystemExit(".venv requires Python >= 3.13")
if Path(sys.prefix).resolve() != Path(sys.argv[1]) / ".venv":
    raise SystemExit("refusing to install into another environment")
PY

if [[ "$installer" == uv ]]; then
    uv pip install --python "$python" -e '.[test]'
else
    "$python" -I -m pip install -e '.[test]'
fi

"$python" -I - "$WORKTREE_ROOT" <<'PY'
from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()
assert Path(sys.prefix).resolve() == root / ".venv", "wrong environment"

import lingxingapi
import mypy
import mypy.version
import pytest
import yaml

source = Path(lingxingapi.__file__).resolve()
assert source.is_relative_to(root / "src" / "lingxingapi"), "wrong SDK source"
print(f"Ready: Python {sys.version.split()[0]}, pytest {pytest.__version__}, mypy {mypy.version.__version__}, {source}")
PY
