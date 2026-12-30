# Trigger software (DYNAMIXEL XL330 + U2D2)

Runs the trigger of the teaching handle. It holds itself open. Press it with your finger to close it, let go and it
springs back. You get one number: **0 = home (open), 1 = fully grasped**.

## Before you start

1. Plug in the U2D2 and give the motor its own **5 V** supply (never 12 V).
2. If DYNAMIXEL Wizard is open, click **Disconnect** in it.
3. Install [uv](https://docs.astral.sh/uv/). It fetches everything else on the first run.
4. Open a terminal in this folder: `cd software`

## 1. Set the two poses (once)

    ./gripper setup

![Setup: open by hand, Enter, squeeze closed, Enter](docs/setup.gif)

Keep squeezing while you press Enter for the closed pose. The poses are saved in
`gripper.json` and survive a power-off. Run it again if you remount the motor horn.

## 2. Use it

    ./gripper hold

![Hold: press to close, let go to spring back](docs/hold.gif)

`push` is how hard the motor is pushing back, out of your `--strength` limit.
It moves home slowly when it starts. Stop with **Ctrl+C**; the motor then goes limp.
(The GIFs are drawings, not recordings.)

## 3. Move the YAM gripper on screen

    ./get_yam.sh      # once: downloads the arm model
    ./gripper view

This is `hold` plus a 3D window with one YAM arm in a fixed pose. Press the trigger and the
YAM gripper closes. Drag to look around; close the window to stop. No motor handy? Try
`./gripper view --demo`. It only draws: no real YAM arm moves.

## Commands

| Command | What it does |
|---|---|
| `./gripper setup` | Set both poses, step by step |
| `./gripper set-home` | Make the current position 0 |
| `./gripper set-closed` | Make the current position 1 |
| `./gripper hold` | Hold home, show the value |
| `./gripper hold --strength 80` | Softer spring (20 to 500 mA, default 120); works with `view` too |
| `./gripper view` | `hold`, plus the YAM gripper on screen |
| `./gripper release` | Make the motor go limp |

`set-home` and `set-closed` assume the poses are less than half a turn apart. Otherwise
use `setup`, which allows up to about 300 degrees.

## Problems

| You see | Do this |
|---|---|
| `already running` | Press Ctrl+C in the terminal running the other `./gripper` |
| `Wizard is using the motor` | Click Disconnect in the Wizard |
| `No permission` | `sudo usermod -aG dialout $USER`, then log out and back in |
| `No reply from ID 1` | Check motor power and cable. Other ID: `./gripper --id 2 hold` |
| `not found` | Plug in the U2D2 |
| Does not spring back fully | Raise `--strength` in steps of 20 |
| Too hard to press | Lower `--strength` |
| Still stiff after a crash | `./gripper release`, or cut motor power |

## From Python

```python
from gripper import Gripper

with Gripper() as g:          # holds home; goes limp on exit
    while True:
        print(g.value())      # 0.0 to 1.0; call at least twice a second
```

Tests (simulated motor): `uv run pytest`

`get_yam.sh` downloads the arm model from [SRL_YAM](https://github.com/srl-snu/SRL_YAM) into
`yam/`. Its license does not allow redistribution without permission, so it is not in this repo.
