import argparse
import os
import sys
import time
import cv2

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import config
import overlay
from injector import Injector, WinInput, VK_F6, VK_F7, VK_F8, VK_F12
from layout import Layout
from state_machine import KeyStateMachine
from tracker import Tracker, now_ms
from trial import Trial

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dry-run", action="store_true", help="log keys, never send them")
    p.add_argument("--camera", type=int, default=0)
    p.add_argument("--fps", type=int, default=config.TARGET_FPS)
    p.add_argument("--layout", choices=["abc", "123"], default="abc")
    p.add_argument("--dwell", action="store_true", help="also commit by dwelling")
    p.add_argument("--trial", action="store_true", help="12-key test (forces dry-run)")
    args = p.parse_args()
    if args.fps <= 0:
        p.error("--fps must be positive")

    layout, machine, win = Layout(args.layout), KeyStateMachine(args.dwell), WinInput()
    trial = Trial() if args.trial else None
    injector = Injector(args.dry_run or args.trial)
    tracker = None
    try:
        tracker = Tracker(args.camera, args.fps)
        tracker.start()
        overlay.open_window()
        gate_on, plane, seq, styled, warned = False, None, 0, False, 0.0
        last_event_t = now_ms()
        while not injector.killed:
            if win.pressed(VK_F12):
                injector.kill("F12")
                break
            if win.corner_hit():
                injector.kill("mouse in screen corner")
                break
            if tracker.error:
                raise tracker.error
            sample = tracker.latest
            if sample is None or sample.seq == seq:
                if sample and now_ms() - sample.t_capture > 500:  # stalled camera
                    machine.reset()
                    injector.release_all()
                key = cv2.waitKey(5) & 0xFF
                if key == 27:
                    break
                continue
            seq = sample.seq

            if win.pressed(VK_F8):
                injector.set_armed(not injector.armed)
                machine.reset()
            if win.pressed(VK_F6) and sample.palm:
                plane = sample.palm
                gate_on = True
                print(f"Plane calibrated: palm={plane:.3f}")
            if win.pressed(VK_F7):
                gate_on = not gate_on and plane is not None

            # Depth proxy: a hand pulled back from the camera looks smaller.
            gate_ok = (not gate_on or (sample.palm is not None
                       and sample.palm >= plane * (1 - config.GATE_TOLERANCE)))
            hit = layout.hit(*sample.tip) if sample.tip else None
            for event in machine.update(now_ms(), hit, sample.ratio, gate_ok):
                if event.kind == "toggle":
                    layout.toggle()
                    machine.hover = None
                    continue
                injector.submit(event, sample.t_capture)
                if trial and event.kind == "down":
                    trial.press(event.key)

            now = now_ms()
            loop_fps = 1000 / max(now - last_event_t, 1)
            last_event_t = now
            if now - warned > 5000:
                print(f"fps: camera+inference {tracker.fps:.1f}, loop {loop_fps:.1f}")
                warned = now
            state = "DRY-RUN" if injector.dry_run else "ARMED" if injector.armed else "PAUSED (F8)"
            last = f"{injector.last[0]} {injector.last[1]:.0f} ms" if injector.last else "-"
            gate = "off (F6 calibrates)" if not gate_on else "OPEN" if gate_ok else "BLOCKED"
            hud = [f"{state} | {layout.mode.upper()} | FPS {tracker.fps:.0f}",
                   f"Last: {last}", f"Depth gate: {gate}"]
            if trial:
                hud.append(trial.status())
            cv2.imshow(overlay.TITLE, overlay.render(sample.frame, layout, machine, sample, hud))
            key = cv2.waitKey(1) & 0xFF
            if key == 27:
                break
            if not styled:
                overlay.make_non_activating()
                styled = True
            elif cv2.getWindowProperty(overlay.TITLE, cv2.WND_PROP_VISIBLE) < 1:
                break
    except KeyboardInterrupt:
        pass
    finally:
        injector.close()
        if tracker:
            tracker.close()
        cv2.destroyAllWindows()
        if trial:
            print(time.strftime("%H:%M"), "TRIAL:", trial.summary())

if __name__ == "__main__":
    main()
