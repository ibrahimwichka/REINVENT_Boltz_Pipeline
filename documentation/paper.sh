#!/usr/bin/env bash
# One command for everything to do with the paper. Run ./paper.sh for the list.
set -euo pipefail

cd "$(dirname "$0")"
ENV_DIR="$HOME/.conda-paper"      # where setup puts tectonic if it uses conda

usage() {
  cat <<'EOF'
Usage: ./paper.sh <command>

  setup            one time: install the LaTeX compiler (tectonic)
  sync             get everyone else's latest changes
  build            render main.tex       -> build/main.pdf
  build clean      render without the guidance boxes -> build/main_clean.pdf
  build plan       render the writing plan -> build/Writing_Assignments.pdf
  watch            re-render every time you save a file (Ctrl+C to stop)
  open             open build/main.pdf
  check            render, then report broken references and leftover TODOs
  save "message"   check it compiles, commit, pull, and push to GitHub
EOF
}

die() { printf '\nERROR: %s\n' "$*" >&2; exit 1; }

find_tectonic() {
  if command -v tectonic >/dev/null 2>&1; then command -v tectonic
  elif [ -x "$ENV_DIR/bin/tectonic" ]; then echo "$ENV_DIR/bin/tectonic"
  else return 1; fi
}

setup() {
  if find_tectonic >/dev/null; then
    echo "tectonic is already installed: $(find_tectonic)"
  elif [ "$(uname)" = "Darwin" ] && command -v brew >/dev/null 2>&1; then
    brew install tectonic
  else
    # On Anvil, conda only exists after loading the module.
    if ! command -v conda >/dev/null 2>&1 && command -v module >/dev/null 2>&1; then
      module load anaconda
    fi
    command -v conda >/dev/null 2>&1 ||
      die "No Homebrew or conda found. See 'Installing the compiler' in README.md."
    conda create -y -p "$ENV_DIR" -c conda-forge tectonic
  fi
  echo
  echo "Now run:  ./paper.sh build    (the first run downloads LaTeX packages)"
}

compile() {  # compile <file.tex>
  local tec
  tec=$(find_tectonic) || die "tectonic is not installed. Run: ./paper.sh setup"
  mkdir -p build
  "$tec" -X compile --keep-logs --outdir build "$1" ||
    die "$1 did not compile. The first 'error:' line above says where."
}

build() {
  case "${1:-}" in
    "")    compile main.tex; echo "-> build/main.pdf" ;;
    clean) trap 'rm -f main_clean.tex' EXIT
           sed 's/^\\guidancetrue/\\guidancefalse/' main.tex > main_clean.tex
           compile main_clean.tex; echo "-> build/main_clean.pdf" ;;
    plan)  compile Writing_Assignments.tex; echo "-> build/Writing_Assignments.pdf" ;;
    *)     die "Unknown build target '$1' (use: clean, plan, or nothing)" ;;
  esac
}

no_conflict_markers() {
  if grep -nE '^(<<<<<<<|>>>>>>>)( |$)|^=======$' ./*.tex ./*.bib; then
    die "Conflict markers in the lines above. Keep the text you want, delete the <<<<<<< ======= >>>>>>> lines, then run again."
  fi
}

check() {
  no_conflict_markers
  compile main.tex
  echo
  echo "--- undefined references / citations ---"
  grep -E "(Reference|Citation) .* undefined" build/main.log | sort -u || echo "none"
  echo "--- markers still in main.tex ---"
  echo "lines with \\TODO{: $(grep -v '^%' main.tex | grep -c 'TODO{' || true)"
  echo "lines with \\FILL{: $(grep -v '^%' main.tex | grep -c 'FILL{' || true)"
}

# The remote for the shared repo: 'origin' normally, 'upstream' if you work from a fork.
shared_remote() {
  local r="${PAPER_REMOTE:-}"
  [ -n "$r" ] || r=$(git remote -v | awk 'tolower($2) ~ /ibrahimwichka\/reinvent_boltz_pipeline/ {print $1; exit}')
  [ -n "$r" ] || die "No remote points at ibrahimwichka/REINVENT_Boltz_Pipeline. See README.md."
  echo "$r"
}

require_main() {
  rebasing && return 0
  [ "$(git symbolic-ref -q --short HEAD || true)" = "main" ] ||
    die "You are not on the main branch. Run: git switch main"
}

rebasing() { [ -d "$(git rev-parse --git-path rebase-merge)" ] || [ -d "$(git rev-parse --git-path rebase-apply)" ]; }

conflict_help() {
  cat >&2 <<EOF

You and a teammate changed the same lines. Nothing is lost.
  1. Open the file(s): $(git diff --name-only --diff-filter=U --relative | tr '\n' ' ')
  2. Search for <<<<<<<  and keep the right text (often both), delete the marker lines.
  3. Run:  ./paper.sh save "merge"
EOF
  exit 1
}

sync_repo() {
  local remote
  require_main
  rebasing && die "A merge is half finished. Fix the markers, then run: ./paper.sh save \"merge\""
  remote=$(shared_remote)
  git pull --rebase --autostash "$remote" main || { rebasing && conflict_help; die "Pull failed (see above)."; }
  [ -z "$(git diff --name-only --diff-filter=U)" ] || conflict_help
}

save() {
  local msg="${1:-}" remote
  [ -n "$msg" ] || die 'Say what you changed: ./paper.sh save "Draft Methods 2.3"'
  require_main
  remote=$(shared_remote)
  no_conflict_markers
  compile main.tex          # nothing is committed if the paper is broken

  git add -A -- .           # this folder only, never your code or data
  if rebasing; then
    GIT_EDITOR=true git rebase --continue || conflict_help
  elif ! git diff --cached --quiet -- .; then
    git commit -m "$msg" -- .
  fi

  git pull --rebase --autostash "$remote" main ||
    { rebasing && conflict_help; die "Pull failed (see above). Your commit is safe on this machine."; }
  compile main.tex          # the merged result must compile too

  git diff --quiet "$remote/main" HEAD -- ':(top,exclude)documentation' ||
    die "You have unpushed commits outside documentation/. Push those your usual way, then run save again."
  git push "$remote" HEAD:main || die "Push failed. Your commit is safe on this machine; run save again."
  echo "Saved and pushed."
}

watch_files() {
  local last="" now
  echo "Watching. Save a file to re-render; Ctrl+C to stop."
  while true; do
    now=$(cksum ./*.tex ./*.bib | grep -v main_clean)
    if [ "$now" != "$last" ]; then
      last="$now"
      (compile main.tex) && echo "-> build/main.pdf updated at $(date +%T)" || true
    fi
    sleep 2
  done
}

open_pdf() {
  [ -f build/main.pdf ] || build
  if command -v open >/dev/null 2>&1 && [ "$(uname)" = "Darwin" ]; then open build/main.pdf
  elif command -v explorer.exe >/dev/null 2>&1; then explorer.exe 'build\main.pdf' || true
  else echo "Open this file in VS Code or OnDemand: $(pwd)/build/main.pdf"; fi
}

case "${1:-}" in
  setup) setup ;;
  sync)  sync_repo ;;
  build) build "${2:-}" ;;
  watch) watch_files ;;
  open)  open_pdf ;;
  check) check ;;
  save)  save "${2:-}" ;;
  *)     usage ;;
esac
