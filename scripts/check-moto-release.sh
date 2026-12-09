#!/usr/bin/env bash
# Read-only: block promotion unless the newest QA push run for this exact SHA passed.
set -euo pipefail
sha="${1:-}"
if [[ ! "$sha" =~ ^[a-f0-9]{40}$ ]]; then
  echo "Uso: bash scripts/check-moto-release.sh <SHA completo de GitHub>" >&2
  exit 2
fi
url='https://api.github.com/repos/ferneyzarate7-commits/cuentas-de-moto/actions/workflows/moto-release-qa.yml/runs'
if ! data="$(curl -fsSL --max-time 20 --get -H 'Accept: application/vnd.github+json' \
  --data-urlencode "head_sha=$sha" --data-urlencode 'event=push' --data-urlencode 'per_page=30' "$url")"; then
  echo 'NO PUBLICAR: no se pudo verificar Mi Moto QA en GitHub.' >&2
  exit 1
fi
python -c '
import json,sys
sha=sys.argv[1]
data=json.load(sys.stdin)
runs=sorted(
    (run for run in data["workflow_runs"] if run.get("head_sha")==sha and run.get("event")=="push"),
    key=lambda run:(run.get("run_number",0),run.get("run_attempt",0)), reverse=True
)
if not runs:
    sys.exit("NO PUBLICAR: no hay ejecución de Mi Moto QA para "+sha)
run=runs[0]
print("Mi Moto QA:",run.get("html_url",""))
if (run.get("status"),run.get("conclusion"))!=("completed","success"):
    sys.exit("NO PUBLICAR: última ejecución "+str(run.get("status"))+"/"+str(run.get("conclusion")))
print("QA aprobado para "+sha+". Verifica la vista previa protegida antes de publicar.")
' "$sha" <<< "$data"
