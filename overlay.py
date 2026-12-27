"""Draws keys, pinch meter and HUD; keeps the window on top without taking focus."""
import sys
import cv2
import config

TITLE = "Air Keyboard"
WHITE, GREEN, YELLOW, RED, DARK = (255, 255, 255), (80, 220, 80), (0, 220, 255), (60, 60, 240), (45, 45, 45)

def _text(img, s, org, scale=0.6, color=WHITE):
    cv2.putText(img, s, org, cv2.FONT_HERSHEY_SIMPLEX, scale, (0, 0, 0), 4, cv2.LINE_AA)
    cv2.putText(img, s, org, cv2.FONT_HERSHEY_SIMPLEX, scale, color, 1, cv2.LINE_AA)

def render(frame, layout, machine, sample, hud):
    img = frame.copy()
    h, w = img.shape[:2]
    boxes = [(k, (int(k.x0 * w) + 2, int(k.y0 * h) + 2), (int(k.x1 * w) - 2, int(k.y1 * h) - 2))
             for k in layout.keys]
    for k, a, b in boxes:
        color = GREEN if k.name == machine.held else YELLOW if k.name == machine.hover else DARK
        cv2.rectangle(img, a, b, color, -1)
    img = cv2.addWeighted(img, 0.45, frame, 0.55, 0)
    for k, a, b in boxes:
        cv2.rectangle(img, a, b, WHITE, 1)
        _text(img, k.label, (a[0] + 10, (a[1] + b[1]) // 2 + 8), 0.8)
    if sample.tip:
        cv2.circle(img, (int(sample.tip[0] * w), int(sample.tip[1] * h)), 8, RED, -1)
    # Pinch meter: fills as fingers close; ticks mark the ON and OFF thresholds.
    top, bottom = 90, int(h * 0.3)
    level = lambda r: int(top + min(max(r, 0.0), 1.0) * (bottom - top))
    cv2.rectangle(img, (w - 40, top), (w - 20, bottom), WHITE, 1)
    if sample.ratio is not None:
        cv2.rectangle(img, (w - 39, level(sample.ratio)), (w - 21, bottom),
                      GREEN if machine.pinched else YELLOW, -1)
        _text(img, f"{sample.ratio:.2f}", (w - 62, bottom + 22), 0.5)
    for r, color in ((config.PINCH_ON, GREEN), (config.PINCH_OFF, RED)):
        cv2.line(img, (w - 48, level(r)), (w - 12, level(r)), color, 2)
    for i, line in enumerate(hud):
        _text(img, line, (12, 26 + 24 * i))
    return img

def open_window():
    cv2.namedWindow(TITLE, cv2.WINDOW_AUTOSIZE)

def make_non_activating():
    """Call after the first imshow. Clicks on the overlay will not steal focus."""
    if sys.platform != "win32":
        return
    import ctypes
    u = ctypes.windll.user32
    u.FindWindowW.restype = ctypes.c_void_p
    hwnd = ctypes.c_void_p(u.FindWindowW(None, TITLE))
    if not hwnd.value:
        print("Warning: overlay window not found; click your target app before arming.")
        return
    style = u.GetWindowLongW(hwnd, -20)                       # GWL_EXSTYLE
    u.SetWindowLongW(hwnd, -20, style | 0x08000000 | 0x80000)  # NOACTIVATE | LAYERED
    u.SetLayeredWindowAttributes(hwnd, 0, config.WINDOW_ALPHA, 2)
    u.SetWindowPos(hwnd, ctypes.c_void_p(-1), 0, 0, 0, 0, 0x13)  # topmost
