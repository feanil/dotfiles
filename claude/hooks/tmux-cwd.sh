#!/bin/sh
# CwdChanged hook: record Claude's working directory on its tmux pane as
# the @claude_cwd pane option, so tmux key bindings can open a pane there.
# tmux's own pane_current_path only knows where the claude process started.
# Does nothing outside tmux or without jq, so it is safe on every machine.
[ -n "$TMUX" ] && [ -n "$TMUX_PANE" ] || exit 0
command -v jq >/dev/null 2>&1 || exit 0
dir=$(jq -r '.new_cwd // .cwd // empty' 2>/dev/null)
[ -n "$dir" ] || exit 0
tmux set-option -p -t "$TMUX_PANE" @claude_cwd "$dir" 2>/dev/null
exit 0
