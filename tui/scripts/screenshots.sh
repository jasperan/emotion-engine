#!/usr/bin/env bash
# Retakes docs/images/tui-*.png from a real run: starts one through the launcher,
# waits for it to finish and captures five screens.
#
#   tui/scripts/screenshots.sh SERVER [SCENARIO] [STEPS] [SEED]
#
# Needs a running backend, tmux, google-chrome and freeze
# (github.com/charmbracelet/freeze).
# People say what the backend's model says, so use a real model for the README.
set -euo pipefail

server=${1:?usage: $0 SERVER [SCENARIO] [STEPS] [SEED]}
scenario=${2:-Rising Flood}
steps=${3:-12}
seed=${4:-7}
wait_minutes=${WAIT_MINUTES:-60}

root=$(cd "$(dirname "$0")/../.." && pwd)
out=${OUT:-$root/docs/images}
work=$(mktemp -d)
tm() { tmux -L emotionsim-shots -f /dev/null "$@"; }
trap 'tm kill-server 2>/dev/null || true; rm -rf "$work"' EXIT

screen() { tm capture-pane -p -t shots; }
press() { for k in "$@"; do tm send-keys -t shots "$k"; sleep 0.4; done; }
expect() { # expect TEXT SECONDS
  for ((i = 0; i < $2 * 2; i++)); do
    screen | grep -q -- "$1" && return
    sleep 0.5
  done
  echo "gave up waiting for \"$1\"; the screen shows:" >&2
  screen >&2
  exit 1
}
shot() {
  sleep 1
  # tmux carries a colour over line ends and freeze does not, so repeat it.
  tm capture-pane -e -p -t shots | awk '{
    line = state $0
    rest = $0
    while (match(rest, /\033\[[0-9;:]*m/)) {
      sgr = substr(rest, RSTART, RLENGTH)
      state = (sgr ~ /\[0?m$/ || sgr ~ /\[0;/) ? sgr : state sgr
      rest = substr(rest, RSTART + RLENGTH)
    }
    print line
  }' >"$work/$1.ansi"
  # freeze's own PNG output crashes on screens of this size, so Chrome draws the SVG.
  # It prefers a pipe on stdin to the file, hence /dev/null.
  freeze "$work/$1.ansi" --language ansi --output "$work/$1.svg" \
    --background "#181825" --padding 16 --font.size 14 --line-height 1.2 </dev/null >/dev/null
  local size
  size=$(sed -n 's/^<svg width="\([0-9]*\)[.0-9]*" height="\([0-9]*\).*/\1,\2/p' "$work/$1.svg")
  google-chrome --headless --disable-gpu --no-first-run --user-data-dir="$work/chrome" \
    --hide-scrollbars --force-device-scale-factor=2 --window-size="$size" --screenshot="$out/tui-$1.png" "file://$work/$1.svg" 2>/dev/null
  echo "$out/tui-$1.png"
}

(cd "$root/tui" && go build -o "$work/tui" .)
tm new-session -d -s shots -x 130 -y 40 \
  "env -u NO_COLOR TERM=tmux-256color COLORTERM=truecolor $work/tui --server '$server' --no-backend --no-vllm"
tm set -g status off
tm set -as terminal-features ',*:RGB'

expect "Connected" 30
press Enter
expect "Pick a scenario" 30
press /
tm send-keys -t shots -l "$scenario"
sleep 0.5
press Enter
expect "Max steps" 15
tm send-keys -t shots -l "$steps"
press Enter
tm send-keys -t shots -l "$seed"
press Enter Enter Enter # grounded mode and the server's own model stay as offered
expect "Feed" 60
expect "completed" $((wait_minutes * 60))

shot dashboard
press Tab && shot spatial-map
press Tab && shot relationships
press Tab && shot negotiations
press Tab Tab Tab Tab Enter && shot mindview
