#!/bin/sh
# Open a tmux pane next to the one this shell runs in, in this shell's
# directory. Run from Claude Code's shell that is the directory Claude has
# cd'd to, which tmux's pane_current_path does not know: that only sees
# where the claude process was started.
#
# usage: pane.sh [h|v|popup] [dir]
#   h      side by side (tmux split-window -h), the default
#   v      stacked (tmux split-window -v)
#   popup  floating popup, closes when its shell exits
#   dir    directory to open in, default $PWD
mode="${1:-h}"
dir="${2:-$PWD}"

if [ -z "$TMUX" ] || [ -z "$TMUX_PANE" ]; then
    echo "pane: not inside tmux (TMUX or TMUX_PANE is unset)" >&2
    exit 1
fi
if [ ! -d "$dir" ]; then
    echo "pane: no such directory: $dir" >&2
    exit 1
fi

case "$mode" in
    h|horizontal)
        tmux split-window -h -t "$TMUX_PANE" -c "$dir" || exit 1
        ;;
    v|vertical)
        tmux split-window -v -t "$TMUX_PANE" -c "$dir" || exit 1
        ;;
    p|popup|float|floating)
        # display-popup blocks until the popup closes, so detach from it.
        tmux display-popup -t "$TMUX_PANE" -d "$dir" -w 80% -h 80% -E \
            >/dev/null 2>&1 &
        ;;
    *)
        echo "pane: unknown mode '$mode' (want h, v or popup)" >&2
        exit 2
        ;;
esac
echo "pane: opened ($mode) in $dir"
