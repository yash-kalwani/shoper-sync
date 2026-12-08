"""
Step 1: focus the Order Allocation window, click Sync, print windows after that.
"""
import time

from pywinauto import Desktop

TARGET = "Order Allocation Scanning-08V-MH-SAINATH ENTERPRISES - MDC"


def norm(text):
    return " ".join((text or "").split()).lower()


def window_title(window):
    try:
        return window.window_text() or ""
    except Exception:
        return ""


def find_target(desktop):
    for window in desktop.windows():
        if norm(window_title(window)) == norm(TARGET):
            return window
    return None


def find_sync(window):
    for btn in window.descendants(control_type="Button"):
        try:
            name = (btn.window_text() or btn.element_info.name or "").strip()
        except Exception:
            continue
        if name.lower() == "sync":
            return btn
    return None


def print_windows(desktop, shoper):
    print("Top-level windows:")
    for window in desktop.windows():
        title = window_title(window)
        if title:
            print(" -", repr(title))

    print("Window-type children inside Shoper:")
    try:
        for child in shoper.descendants(control_type="Window"):
            title = window_title(child)
            name = ""
            try:
                name = child.element_info.name or ""
            except Exception:
                pass
            label = title or name
            if label:
                print(" -", repr(label))
    except Exception as exc:
        print(" - could not list children:", exc)


def main():
    desktop = Desktop(backend="uia")
    shoper = find_target(desktop)
    if not shoper:
        print("Could not find window:")
        print(" ", TARGET)
        print("Open windows:")
        for window in desktop.windows():
            title = window_title(window)
            if title:
                print(" -", repr(title))
        raise SystemExit(1)

    print("Focusing:", window_title(shoper))
    shoper.set_focus()
    time.sleep(0.3)

    sync = find_sync(shoper)
    if not sync:
        raise SystemExit("Could not find Sync in that window.")

    print("Clicking Sync")
    sync.click_input()
    time.sleep(1)

    print_windows(desktop, shoper)


if __name__ == "__main__":
    main()
