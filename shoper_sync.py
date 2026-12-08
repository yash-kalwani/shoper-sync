"""
Focus Order Allocation, click Sync, then Yes on the sync confirmation modal.
"""
import time

from pywinauto import Desktop

TARGET = "Order Allocation Scanning-08V-MH-SAINATH ENTERPRISES - MDC"
SYNC_CONFIRMATION_MODAL = "application"


def norm(text):
    return " ".join((text or "").split()).lower()


def label_of(el):
    try:
        text = el.window_text() or ""
    except Exception:
        text = ""
    try:
        name = el.element_info.name or ""
    except Exception:
        name = ""
    return text or name


def find_target(desktop):
    for window in desktop.windows():
        if norm(label_of(window)) == norm(TARGET):
            return window
    return None


def find_sync(window):
    for btn in window.descendants(control_type="Button"):
        if norm(label_of(btn)) == "sync":
            return btn
    return None


def find_sync_confirmation_modal(shoper, timeout=10):
    end = time.time() + timeout
    while time.time() < end:
        try:
            for child in shoper.descendants(control_type="Window"):
                if SYNC_CONFIRMATION_MODAL in norm(label_of(child)):
                    return child
        except Exception:
            pass
        time.sleep(0.3)
    return None


def click_yes(modal):
    for btn in modal.descendants(control_type="Button"):
        if norm(label_of(btn)).replace("&", "") == "yes":
            btn.click_input()
            return True
    return False


def print_shoper_windows(shoper):
    print("Windows inside Shoper:")
    found = False
    try:
        children = list(shoper.descendants(control_type="Window"))
    except Exception as exc:
        print("  could not list windows:", exc)
        return

    for child in children:
        name = label_of(child)
        if not name:
            continue
        found = True
        print(" -", repr(name))

    if not found:
        print(" - (none)")


def main():
    desktop = Desktop(backend="uia")
    shoper = find_target(desktop)
    if not shoper:
        raise SystemExit("Could not find Order Allocation window.")

    shoper.set_focus()
    time.sleep(0.3)

    sync = find_sync(shoper)
    if not sync:
        raise SystemExit("Could not find Sync in that window.")

    print("Clicking Sync")
    sync.click_input()

    modal = find_sync_confirmation_modal(shoper)
    if not modal:
        raise SystemExit("Could not find sync confirmation modal.")

    if not click_yes(modal):
        raise SystemExit("Could not find Yes on the sync confirmation modal.")

    print("Clicked Yes")
    for attempt in range(1, 11):
        print(f"Check {attempt}/10")
        print_shoper_windows(shoper)
        if attempt < 10:
            time.sleep(10)


if __name__ == "__main__":
    main()
