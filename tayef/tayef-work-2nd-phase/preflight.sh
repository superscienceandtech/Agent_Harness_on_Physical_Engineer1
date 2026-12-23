#!/usr/bin/env bash
# Checks everything a dev-set run needs, without printing any secret.
#   bash preflight.sh            # local checks
#   bash preflight.sh --online   # also asks Hugging Face whether your token can read the dataset
set -uo pipefail
cd "$(dirname "$0")"
WORK="$PWD"
PLE="$WORK/../unzipped/ple"
ENV_FILE="${ENV_FILE:-$PLE/local.env}"
PRICES="$WORK/../tayef-experiments/config/prices.yaml"
export PATH="$HOME/.local/bin:$PATH"

ok=0; bad=0
pass() { printf '  \033[32mOK\033[0m    %s\n' "$1"; ok=$((ok+1)); }
fail() { printf '  \033[31mTODO\033[0m  %s\n        -> %s\n' "$1" "$2"; bad=$((bad+1)); }
warn() { printf '  \033[33mWARN\033[0m  %s\n        -> %s\n' "$1" "$2"; }

# Reads NAME's value from the env file (uncommented line), or the environment.
val() {
  local v=""
  [ -f "$ENV_FILE" ] && v=$(grep -E "^[[:space:]]*$1=" "$ENV_FILE" | tail -1 | cut -d= -f2- | tr -d '"'"'"' ')
  [ -z "$v" ] && v="${!1:-}"
  printf '%s' "$v"
}

echo "== Tools"
command -v uv >/dev/null && pass "uv $(uv --version | cut -d' ' -f2)" || fail "uv" "brew install uv"
if command -v harbor >/dev/null && [ "$(harbor --version 2>/dev/null)" = "0.20.0" ]; then
  pass "harbor 0.20.0"
else
  fail "harbor 0.20.0" "uv tool install harbor==0.20.0 --with websockets"
fi
if ! command -v docker >/dev/null; then
  fail "Docker Desktop not installed" "run in Terminal: brew install --cask docker-desktop  (asks your Mac password), then open Docker.app once"
elif ! docker info >/dev/null 2>&1; then
  fail "Docker is installed but not running" "open -a Docker, wait for the whale icon to settle"
else
  mem=$(docker info --format '{{.MemTotal}}' 2>/dev/null); cpus=$(docker info --format '{{.NCPU}}' 2>/dev/null)
  gb=$(( ${mem:-0} / 1024 / 1024 / 1024 ))
  pass "Docker running (${cpus} CPUs, ${gb} GB)"
  if [ "${cpus:-0}" -lt 6 ] || [ "$gb" -lt 12 ]; then
    warn "Docker has fewer resources than eval/README asks (6 CPUs, 16 GB)" \
         "Docker Desktop > Settings > Resources: give it 6+ CPUs and as much memory as the Mac allows (12+ GB); run with --trials 1 or 2"
  fi
fi

echo "== Keys and access ($ENV_FILE)"
[ -f "$ENV_FILE" ] || fail "env file missing" "create $ENV_FILE (see SETUP in README.md)"
if [ -n "$(val HF_TOKEN)" ]; then pass "HF_TOKEN set"; else
  fail "HF_TOKEN empty" "accept terms at huggingface.co/datasets/google/physical-engineerings-last-exam, make a read token at huggingface.co/settings/tokens, put HF_TOKEN=<token> in local.env"
fi
model_ok=""
if [ -n "$(val MODEL_PROXY_URL)" ] && [ -n "$(val MODEL_PROXY_KEY)" ]; then model_ok="google-cloud models via MODEL_PROXY_URL"; fi
for k in GEMINI_API_KEY OPENAI_API_KEY ANTHROPIC_API_KEY MODEL_API_KEY; do
  [ -z "$model_ok" ] && [ -n "$(val $k)" ] && model_ok="own key $k (local runs only)"
done
if [ -n "$model_ok" ]; then pass "model access: $model_ok"; else
  fail "no model access" "either MODEL_PROXY_URL+MODEL_PROXY_KEY (Vertex proxy, GCP pays) or GEMINI_API_KEY from aistudio.google.com (use --model studio-flash)"
fi
if [ -n "$(val JUDGE_BASE_URL)" ] && [ -n "$(val JUDGE_API_KEY)" ]; then pass "judge: JUDGE_BASE_URL ($(val JUDGE_MODEL))"
elif [ -n "$(val MODEL_PROXY_URL)" ]; then pass "judge: via model proxy (claude-opus-5-5)"
elif [ -n "$model_ok" ]; then warn "no separate judge: rubric tasks will be judged by your own model" "fine for screening; write the judge in the Writeup. --tasks checks needs no judge at all"
else fail "no judge" "comes with model access; or use --tasks checks (no judge needed)"; fi

if [ "${1:-}" = "--online" ] && [ -n "$(val HF_TOKEN)" ]; then
  code=$(HF_TOKEN="$(val HF_TOKEN)" bash -c 'curl -s -o /dev/null -w "%{http_code}" -H "Authorization: Bearer $HF_TOKEN" https://huggingface.co/api/datasets/google/physical-engineerings-last-exam/tree/main')
  [ "$code" = "200" ] && pass "Hugging Face dataset readable" || fail "Hugging Face dataset not readable (HTTP $code)" "accept the dataset terms while signed in, and check the token is a read token"
fi

echo "== Experiment setup"
if grep -qE "gemini-3.8-flash:.*input: null" "$PRICES"; then
  warn "prices.yaml not filled" "copy USD per 1M tokens from the Kaggle forum post 'Model Pricing Clarification'; until then Figure 2 uses tokens"
else pass "prices.yaml filled"; fi
if uv run -q --no-project --python 3.12 --with openai==3.26.1 --with websockets==15.0.1 --with pytest \
     pytest -q "$WORK/tests" >/dev/null 2>&1; then pass "harness offline tests"; else
  fail "harness offline tests fail" "uv run --no-project --with openai==3.26.1 --with websockets==15.0.1 --with pytest pytest tests"; fi
(cd "$PLE" && uv run -q python -m kit validate "$WORK/harness" >/dev/null 2>&1) && pass "kit validate harness/" \
  || fail "kit validate harness/" "(cd ../unzipped/ple && uv run python -m kit validate ../../tayef-work/harness)"

echo
if [ $bad -eq 0 ]; then
  echo "Ready. First run:  uv run experiments/run_experiment.py E0-baseline --model primary --tasks smoke"
else
  echo "$bad item(s) to do before the first run ($ok OK)."
fi
