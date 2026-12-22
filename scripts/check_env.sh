#!/usr/bin/env bash
set -euo pipefail

echo 'Iniciando diagnóstico do ambiente do projeto...'

printf '\nVerificando se uv está disponível...\n'
if ! command -v uv >/dev/null 2>&1; then
    echo '[ERRO] uv não foi encontrado no PATH.' >&2
    exit 1
fi
echo "[OK] $(uv --version)"

printf '\nVerificando a raiz do projeto...\n'
project_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)"
echo "[OK] $project_root"

printf '\nVerificando pyproject.toml...\n'
if [[ ! -f "$project_root/pyproject.toml" ]]; then
    echo '[ERRO] pyproject.toml não encontrado na raiz do projeto.' >&2
    exit 1
fi
echo '[OK] pyproject.toml encontrado.'

printf '\nVerificando uv.lock...\n'
if [[ ! -f "$project_root/uv.lock" ]]; then
    echo '[ERRO] uv.lock não encontrado na raiz do projeto.' >&2
    exit 1
fi
echo '[OK] uv.lock encontrado.'

cd -- "$project_root"

DATA_PILOT_ROOT="$project_root" uv run --locked python -c '
import os
import sys
from pathlib import Path

print("\nVerificando o interpretador Python...", flush=True)
print(f"[OK] Python {sys.version.split()[0]}: {sys.executable}", flush=True)

print("\nVerificando a importação de data_pilot...", flush=True)
import data_pilot
print("[OK] Pacote importado.", flush=True)

print("\nVerificando a origem do pacote...", flush=True)
root = Path(os.environ["DATA_PILOT_ROOT"])
expected = (root / "src" / "data_pilot" / "__init__.py").resolve()
actual = Path(data_pilot.__file__).resolve()
if actual != expected:
    raise SystemExit(f"[ERRO] Pacote encontrado em {actual}; esperado: {expected}")
print(f"[OK] {actual}", flush=True)

print("\nVerificando a versão do pacote...", flush=True)
print(f"[OK] {data_pilot.__version__}", flush=True)
'

printf '\nAmbiente do projeto verificado com sucesso.\n'