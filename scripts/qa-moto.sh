#!/usr/bin/env bash
# These tests serve fixture pages in Playwright and must not use production data.
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
export TZ=UTC PYTHONUNBUFFERED=1 MOTO_ENGINE=webkit
logs="${MOTO_QA_LOG_DIR:-.moto-qa-logs}"
mkdir -p -- "$logs"
shopt -s nullglob
node_tests=(tests/*.test.mjs)
if (( ${#node_tests[@]} == 0 )); then
  echo 'ERROR: no se encontraron pruebas Node.' >&2
  exit 1
fi
run() {
  local name="$1"; shift
  printf '\n▶ %s\n' "$name"
  "$@" 2>&1 | tee "$logs/$name.log"
}
run node node --test "${node_tests[@]}"
# Match the Vercel build in isolated staging: production-style assets are tested
# without rewriting the developer's source or leaving generated HTML in public.
stage="$(mktemp -d)"
trap 'rm -rf -- "$stage"' EXIT
cp -R -- public scripts tests package.json "$stage/"
run html-portatil node "$stage/scripts/portable-html.mjs"
run css-publicacion node "$stage/scripts/bundle-moto-css.mjs"
run supuestos-locales python -c 'import playwright'
# These are the mandatory scenarios. Additional integration specs matching
# qa15-*.py are selected automatically when added to this suite.
browser_tests=(
  tests/qa-integrity-browser.py
  tests/fixed-goal-browser.py
  tests/payment-transaction-audit5.py
  tests/audit7-continuity.py
  tests/visual-ruta.py
  tests/qa15-*.py
)
failed=()
for path in "${browser_tests[@]}"; do
  if [[ ! -f "$path" ]]; then
    printf 'ERROR: falta la prueba obligatoria %s\n' "$path" >&2
    exit 1
  fi
  if ! run "$(basename "$path" .py)" python "$stage/$path"; then failed+=("$path"); fi
done
if (( ${#failed[@]} != 0 )); then
  printf 'FAIL: %s\n' "${failed[@]}" >&2
  exit 1
fi
printf '\nOK: cálculos, integridad, navegación móvil y HTML portátil validados.\n'
