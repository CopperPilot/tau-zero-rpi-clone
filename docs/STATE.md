# Tau Zero state (resume here; read docs/BRIEF.md first)
Orchestrator workspace: `/media/NG/tau-fab/` (AGENT.md = sub-agent context, one directory per experiment, `rea/` = pinned pipeline worktree).
Fallback tag: `fallback-84fc3205` (board A).

## Current best: A, board 84fc3205 (branch fab/tau-6l)
| Metric | A 84fc3205 | B-lite usb-58 | C P6 |
|---|---|---|---|
| Unconnected DDR / HDMI / USB / SD / power / other | 0 / 8 / 2 / 0 / 0 / 12 = 22 | 58 total, DDR 0, HDMI signals 0 | DDR 8 of 49 open; rest not routed |
| DRC errors, ERC, parity | 0, 0, 0 | 0 err | 0 err |
| DDR gate findings | 76 (45 impedance) | not measured | n/a |
| HDMI / USB gate | open / USB2 skew 8.9 mm, impedance | not measured | n/a |
| Waivers | 0 | 0 | 0 |

## Lines
- **D (cluster shift)**: move U1+UD1 and their DDR copper rigidly south 1.0-1.5 mm so the four TMDS pairs fit between TYPEC2 and the H616 (F+In2), keep the DDR transplant and the SD channels.
- **M (mirrored cluster on the back)**: U1+UD1 mirrored to B.Cu puts the HDMI balls beside HDMI1 and the DDR transplant stays valid; radio then belongs on the east side.
- **Stackup**: a JLC standard 6L with thinner outer prepreg (1080) may bring 0.098 mm DDR tracks from ~61 to ~50 ohm without new copper.
- **Scope cuts allowed**: Ethernet, line audio, composite video.

## Ledger
| # | Line | Hypothesis | Change | Limit / kill | Result |
|---|---|---|---|---|---|
| D1 | D | see above | shift + HDMI on In2/F | kill if DDR loses >4 nets that cannot be restored, or <3 pairs fit | running |
| M1 | M | capacity study then placement | mirror cluster, radio east | kill if a cut needs >90 % of its lanes | running |
| S1 | stackup | 1080 outer prepreg gives ~50 ohm | research + field solve | no JLC standard 6L listing | running |
| S2 | limits | Kononenko board (boots) supports DDR limits | measure the same parameters | - | running |
| F1 | firmware | boot image builds from source | U-Boot + TF-A + DT | - | running |
