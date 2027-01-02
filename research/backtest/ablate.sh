#!/usr/bin/env bash
# Rule test (research/backtest/ablate.py): the default plan without each added rule in turn, then the plan built from
# only the rules that helped on 2000-2018, read on the years after. Writes research/validation/rule_test_2018.json
# and .md. Information only: it never touches data/track_record.json, the live plan or the dashboard.
# Same data steps as refresh.sh (Yahoo Finance, Wikipedia); about an hour with 2 worker processes.
#   bash research/backtest/ablate.sh
set -euo pipefail
REPO=$(cd "$(dirname "$0")/../.." && pwd)
BASE=$(sed -n 's/^BASE=//p' "$REPO/research/backtest/refresh.sh")
WORK=${WORK:-$(mktemp -d)}
echo "work folder: $WORK"
export LAST_SESSION=$(python "$REPO/research/backtest/sessions.py")
echo "prices through $LAST_SESSION"
python -c "import yfinance, lxml, numpy" 2>/dev/null || pip install -q -r "$REPO/requirements.txt"
git -C "$REPO" cat-file -e "$BASE^{commit}" 2>/dev/null || git -C "$REPO" fetch -q origin tag backtest-engine-base 2>/dev/null \
  || git -C "$REPO" fetch -q origin robustness
git -C "$REPO" cat-file -e "$BASE^{commit}"
git -C "$REPO" worktree prune
rm -rf "$WORK/engine"
git -C "$REPO" worktree add -q --detach "$WORK/engine" "$BASE"
cleanup() { git -C "$REPO" worktree remove --force "$WORK/engine" 2>/dev/null || true; }
trap cleanup EXIT
cp -r "$REPO/research/backtest/overlay/." "$WORK/engine/"
cp "$REPO"/data/sp500.csv "$REPO"/data/sp500.asof "$REPO"/data/ndx100.csv "$REPO"/data/ndx100.asof "$WORK/engine/data/" 2>/dev/null || true
export HARNESS_SIDE="$WORK/side" NIBII_REPO="$REPO" FROM=1998-06-01 START=2000-01-03 EXCLUDE=EP,CPWR
echo "1/5 side series"
python "$REPO/research/backtest/side_data.py" "$HARNESS_SIDE"
echo "2/5 point-in-time S&P 500 universe, prices and volumes"
(cd "$WORK/engine" && python -c "import sys; sys.path[:0] = ['scripts', '.']; import robustness; robustness.load_data()" \
    > "$WORK/universe.log" 2>&1) || { tail -30 "$WORK/universe.log"; exit 1; }
python "$REPO/research/backtest/membership.py" "$WORK/engine/data/.robust_$FROM.pkl"
python "$REPO/research/backtest/volume_data.py" "$WORK/engine/data/.robust_$FROM.pkl" "$HARNESS_SIDE" > "$WORK/volume.log" 2>&1 \
    || { tail -30 "$WORK/volume.log"; exit 1; }
run() {   # run <tag> <variants...>: a batch that stops is reported and the test goes on without it
  local tag=$1; shift
  (cd "$WORK/engine" && python "$REPO/research/backtest/ablate.py" run "$tag" "$@" > "$WORK/ab_$tag.log" 2>&1) \
    && { grep -E "_boost: pre" "$WORK/ab_$tag.log" || true; } || { echo "batch $tag stopped:"; tail -15 "$WORK/ab_$tag.log"; }
}
echo "3/5 the plan without each rule in turn"
run 0 earnsell fallgroup rebound nostretch_down vz vz2
run 1 vw pf fzr prec resist candle
run 2 reentry stretchwarn jobwarn fedday fstock pbreak
run 3 major narrowcash side nobil overlay
OUT="$REPO/research/validation/rule_test_2018"
echo "4/5 the plans chosen on 2000-2018"
python "$REPO/research/backtest/ablate.py" report "$WORK/engine/data" "$OUT.json" "$OUT.md" > /dev/null
PICK=$(python "$REPO/research/backtest/ablate.py" pick "$OUT.json")
if [ -n "$PICK" ]; then run sel $PICK; else echo "every rule helped on 2000-2018: the chosen plan is the default plan"; fi
echo "5/5 report"
python "$REPO/research/backtest/ablate.py" report "$WORK/engine/data" "$OUT.json" "$OUT.md"
