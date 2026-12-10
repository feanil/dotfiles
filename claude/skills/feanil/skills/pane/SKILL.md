---
name: pane
description: Open a tmux pane in the directory Claude is working in right now (a worktree or subdirectory it has cd'd into, not where Claude Code was launched), so the user can test or work there by hand. Use when the user types /pane or says "open a pane here", "give me a shell there", "split a pane in that worktree", or "pop up a terminal". Takes h (one pane above the other, the default), v (side by side) or popup (floating).
argument-hint: "[h|v|popup]"
allowed-tools: Bash("${CLAUDE_SKILL_DIR}/scripts/pane.sh" *)
---

# pane

The command below ran when this skill loaded, before this text reached
you, so the pane is already open (or the line says why not):

!`"${CLAUDE_SKILL_DIR}/scripts/pane.sh" $ARGUMENTS`

Reply with that one line and nothing else. Do not run the script again.

`scripts/pane.sh [h|v|popup] [dir]` splits `$TMUX_PANE` in the shell's
`$PWD`; pass `dir` to open somewhere else. tmux's `pane_current_path` is
no use for this, it only knows where the `claude` process started.

The tmux fallback needs no skill: `prefix H`, `prefix V` and `prefix P` in
`tmux.conf` open the same three shapes, reading the directory from the
`@claude_cwd` pane option that `claude/hooks/tmux-cwd.sh` keeps current.
Those work while Claude is mid-turn; this skill waits for the turn to end.
