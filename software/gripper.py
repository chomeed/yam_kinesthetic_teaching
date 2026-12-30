#!/usr/bin/env python3
"""Spring-loaded gripper trigger on a DYNAMIXEL XL330: 0 = home (open), 1 = fully grasped."""
import argparse
import glob
import json
import math
import os
import signal
import sys
import time
from pathlib import Path

import dynamixel_sdk as dxl

CONFIG = Path(__file__).resolve().parent / "gripper.json"
BAUD = 57600
MODELS = (1190, 1200)  # XL330-M077, XL330-M288
TURN = 4096  # ticks per revolution
MIN_TRAVEL, MAX_TRAVEL = 50, 3400  # ticks: about 4 and 300 degrees
OUTSIDE = 512  # refuse to start more than 45 degrees outside the calibrated range
STRENGTH = 120  # mA

# Control table: address, size in bytes
MODE, TORQUE, WATCHDOG = (11, 1), (64, 1), (98, 1)
GOAL_CURRENT, PROFILE_ACC, PROFILE_VEL = (102, 2), (108, 4), (112, 4)
GOAL_POS, CURRENT, POSITION = (116, 4), (126, 2), (132, 4)
SPRING_MODE = 5  # current-based position: hold a position with limited force

ASK_HOME = "1/2  Move the gripper to HOME (open), then press Enter "
ASK_CLOSED = "2/2  Squeeze it FULLY CLOSED, then press Enter "
HOLDING = "Holding home. Press to close, let go to open. Ctrl+C to stop."


class MotorError(RuntimeError):
    pass


def default_port():
    return next(iter(sorted(glob.glob("/dev/serial/by-id/usb-FTDI*"))), "/dev/ttyUSB0")


def port_users(port):
    """PIDs of other processes that have the port open, such as the Wizard."""
    real, pids = os.path.realpath(port), set()
    for fd in glob.glob("/proc/[0-9]*/fd/*"):
        if os.path.realpath(fd) == real:
            pids.add(int(fd.split("/")[2]))
    return pids - {os.getpid()}


def in_use_message(pids):
    commands = [Path(f"/proc/{pid}/cmdline").read_bytes().decode(errors="replace")
                for pid in pids if os.path.exists(f"/proc/{pid}")]
    if any("gripper.py" in c for c in commands):
        return "Another ./gripper is already running. Press Ctrl+C in its terminal first."
    if any("DynamixelWizard" in c for c in commands):
        return "DYNAMIXEL Wizard is using the motor. Click Disconnect in it first."
    return f"The motor's port is in use by PID {sorted(pids)}. Close that program first."


class Motor:
    def __init__(self, port=None, dxl_id=1):
        port = port or default_port()
        if not os.path.exists(port):
            raise MotorError(f"{port} not found. Is the U2D2 plugged in?")
        if not os.access(port, os.R_OK | os.W_OK):
            raise MotorError(f"No permission for {port}. See Problems in README.md.")
        if users := port_users(port):
            raise MotorError(in_use_message(users))
        self.id, self.port, self.packet = dxl_id, dxl.PortHandler(port), dxl.PacketHandler(2.0)
        if not (self.port.openPort() and self.port.setBaudRate(BAUD)):
            raise MotorError(f"Could not open {port}")
        try:
            self.port.ser.set_low_latency_mode(True)
        except (OSError, ValueError):
            pass  # still works, only slower
        model, result, _ = self.packet.ping(self.port, dxl_id)
        if result != 0 or model not in MODELS:
            self.close()
            raise MotorError(f"No reply from ID {dxl_id}. Check motor power and cable." if result
                             else f"ID {dxl_id} is model {model}, not an XL330")

    def _check(self, addr, result, error):
        if result != 0:
            raise MotorError(f"address {addr}: {self.packet.getTxRxResult(result)}")
        if error:
            raise MotorError(f"address {addr}: {self.packet.getRxPacketError(error)}")

    def write(self, item, value):
        addr, size = item
        data = list(value.to_bytes(size, "little", signed=value < 0))
        self._check(addr, *self.packet.writeTxRx(self.port, self.id, addr, size, data))

    def read(self, item):
        addr, size = item
        data, result, error = self.packet.readTxRx(self.port, self.id, addr, size)
        self._check(addr, result, error)
        return int.from_bytes(bytes(data), "little", signed=size > 1)

    def read_current_and_position(self):
        """Both in one request: current (2 bytes), velocity (4), position (4)."""
        raw = self.read((CURRENT[0], 10)).to_bytes(10, "little", signed=True)
        return (int.from_bytes(raw[:2], "little", signed=True),
                int.from_bytes(raw[6:], "little", signed=True))

    def torque_off(self):
        """Retried, and accepted even if the motor reports a hardware alert (top bit)."""
        for _ in range(5):
            result, error = self.packet.write1ByteTxRx(self.port, self.id, TORQUE[0], 0)
            if result == 0 and not error & 0x7F:
                return True
            time.sleep(0.02)
        print("\nWARNING: could not turn torque off. Cut motor power.", file=sys.stderr)
        return False

    def close(self):
        self.port.closePort()


def nearest_turn(pos, ref):
    """pos shifted by whole turns to be as close as possible to ref."""
    return pos + round((ref - pos) / TURN) * TURN


def save_poses(poses, path=CONFIG):
    if len(poses) == 2:
        travel = abs(poses["closed"] - poses["home"])
        if not MIN_TRAVEL <= travel <= MAX_TRAVEL:
            raise MotorError(f"Home and closed are {travel * 360 / TURN:.0f} deg apart; expected "
                             "4 to 300. Nothing was saved. Run: ./gripper setup")
    path.write_text(json.dumps(poses) + "\n")


def load_poses(path=CONFIG):
    return json.loads(path.read_text()) if path.exists() else {}


class Gripper:
    """Springs back to home inside a with block; the motor goes limp on exit.

    Call value() at least every 0.5 s, or the motor's watchdog trips.
    """

    def __init__(self, strength=STRENGTH, motor=None, poses=None):
        poses = poses or load_poses()
        if len(poses) < 2:
            raise MotorError("Not calibrated yet. Run: ./gripper setup")
        self.home, self.closed, self.strength = poses["home"], poses["closed"], strength
        self.motor = motor or Motor()
        self.old_mode, self.misses, self.last = None, 0, 0.0
        self.current = 0  # mA the motor is pushing back with, updated by value()

    def __enter__(self):
        try:
            self._start()
        except BaseException:
            self.__exit__()
            raise
        return self

    def _start(self):
        m = self.motor
        if m.read(TORQUE):
            raise MotorError("The motor is already holding. Support it, then: ./gripper release")
        self.old_mode = m.read(MODE)
        m.write(MODE, SPRING_MODE)
        # Whole turns are forgotten on power-off and mode change, so move the
        # calibrated range to the turn we are on now.
        pos, middle = m.read(POSITION), (self.home + self.closed) / 2
        shift = round((pos - middle) / TURN) * TURN
        self.home, self.closed = self.home + shift, self.closed + shift
        if abs(pos - middle - shift) > abs(self.closed - self.home) / 2 + OUTSIDE:
            raise MotorError("The gripper is far outside its calibrated range. Move it between "
                             "home and closed, or run: ./gripper setup")
        m.write(WATCHDOG, 0)  # clears a trip left by a crash
        m.write(GOAL_CURRENT, self.strength)
        m.write(PROFILE_ACC, 0)
        m.write(PROFILE_VEL, 30)  # about 7 rpm: go home slowly at the start
        m.write(TORQUE, 1)
        m.write(WATCHDOG, 25)  # the motor stops if we go silent for 0.5 s
        m.write(GOAL_POS, self.home)

    def value(self):
        """0.0 (home) to 1.0 (closed)."""
        try:
            current, pos = self.motor.read_current_and_position()
        except MotorError:
            self.misses += 1  # ride out a glitch, but not a lost motor
            if self.misses >= 5:
                raise
            return self.last
        self.misses, self.current = 0, abs(current)
        self.last = min(max((pos - self.home) / (self.closed - self.home), 0.0), 1.0)
        return self.last

    def __exit__(self, *_):
        try:
            if self.old_mode is not None and self.motor.torque_off():
                self.motor.write(WATCHDOG, 0)
                self.motor.write(MODE, self.old_mode)
        except MotorError as e:
            print(f"\nwarning: cleanup incomplete: {e}", file=sys.stderr)
        finally:
            self.motor.close()


def let_go(motor, ask=input):
    if motor.read(TORQUE):
        ask("The motor is holding. Support the gripper, then press Enter to release it ")
        motor.write(TORQUE, 0)


def setup(motor, path=CONFIG, ask=input):
    let_go(motor, ask)
    ask(ASK_HOME)
    home = motor.read(POSITION)
    ask(ASK_CLOSED)
    save_poses({"home": home, "closed": motor.read(POSITION)}, path)


def set_pose(motor, name, path=CONFIG, ask=input):
    let_go(motor, ask)
    poses, pos = load_poses(path), motor.read(POSITION)
    other = poses.get("closed" if name == "home" else "home")
    poses[name] = pos if other is None else nearest_turn(pos, other)
    save_poses(poses, path)


def bar(value, width=24):
    return f"{value:4.2f} [{'#' * round(value * width):-<{width}}]"


class Demo:
    """Stands in for a Gripper when there is no motor: opens and closes by itself."""

    def __enter__(self):
        return self

    def __exit__(self, *_):
        pass

    def value(self):
        return (1 - math.cos(time.monotonic() * 2)) / 2


def hold(gripper, show=lambda value: True):
    """Run until Ctrl+C, or until show(value) returns False."""
    with gripper as g:
        print("Demo, no motor. Ctrl+C to stop." if isinstance(g, Demo) else HOLDING)
        while show(value := g.value()):
            push = "" if isinstance(g, Demo) else f" push {g.current:3d} of {g.strength} mA "
            print("\r" + bar(value) + push, end="", flush=True)
            time.sleep(0.02)
    print()


def view(gripper):
    from sim import YAM, Sim  # slow to import, and only needed here

    if not (YAM / "yam.urdf").exists():
        raise MotorError("The YAM model is missing. Run: ./get_yam.sh")

    with Sim() as sim:  # open the window first; the motor's watchdog won't wait for it
        hold(gripper, sim.show)


def strength_ma(s):
    if not 20 <= int(s) <= 500:
        raise argparse.ArgumentTypeError("must be 20 to 500 mA")
    return int(s)


def interrupt(*_):
    raise KeyboardInterrupt


def main():
    p = argparse.ArgumentParser(prog="./gripper", description=__doc__)
    p.add_argument("--port", help="default: the first U2D2 found")
    p.add_argument("--id", type=int, default=1, help="motor ID (default 1)")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("setup", help="set both poses, step by step (start here)")
    sub.add_parser("set-home", help="make the current position home (0)")
    sub.add_parser("set-closed", help="make the current position fully grasped (1)")
    for name, text in (("hold", "spring back to home and show the value (MOVES THE MOTOR)"),
                       ("view", "hold, and move the YAM gripper on screen (MOVES THE MOTOR)")):
        c = sub.add_parser(name, help=text)
        c.add_argument("--strength", type=strength_ma, default=STRENGTH,
                       help=f"spring force in mA, 20 to 500 (default {STRENGTH})")
    c.add_argument("--demo", action="store_true", help="no motor; the gripper moves by itself")
    sub.add_parser("release", help="make the motor go limp")
    a = p.parse_args()

    # Closing the terminal or a plain kill must also turn the torque off.
    for s in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        signal.signal(s, interrupt)

    motor = None
    try:
        if a.cmd == "view" and a.demo:
            view(Demo())
            return 0
        motor = Motor(a.port, a.id)
        if a.cmd in ("hold", "view"):
            {"hold": hold, "view": view}[a.cmd](Gripper(a.strength, motor))
        elif a.cmd == "release":
            return 0 if motor.torque_off() else 1
        elif a.cmd == "setup":
            setup(motor)
            print("Saved. Next: ./gripper hold")
        else:
            set_pose(motor, a.cmd.removeprefix("set-"))
            print("Saved.")
        return 0
    except (KeyboardInterrupt, EOFError):
        print("\nStopped.", file=sys.stderr)
        return 130
    except (MotorError, OSError, ValueError) as e:
        print(f"\nerror: {e}", file=sys.stderr)
        return 1
    finally:
        if motor:
            motor.close()


if __name__ == "__main__":
    sys.exit(main())
