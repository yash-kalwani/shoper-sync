"""
Focus Order Allocation, click Sync, dump the Application sub-window and its buttons.
"""
import time

from pywinauto import Desktop

TARGET = "Order Allocation Scanning-08V-MH-SAINATH ENTERPRISES - MDC"
DIALOG = "application"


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


def control_type_of(el):
    try:
        return str(el.element_info.control_type or "")
    except Exception:
        return ""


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


def find_application(shoper, timeout=10):
    end = time.time() + timeout
    while time.time() < end:
        try:
            for child in shoper.descendants(control_type="Window"):
                if DIALOG in norm(label_of(child)):
                    return child
        except Exception:
            pass
        time.sleep(0.3)
    return None


def dump_dialog(dialog):
    print("Application sub-window:")
    print("  name:", repr(label_of(dialog)))
    print("  control_type:", control_type_of(dialog))
    try:
        print("  class_name:", repr(dialog.element_info.class_name))
    except Exception:
        pass
    try:
        print("  rectangle:", dialog.element_info.rectangle)
    except Exception:
        pass

    print("Controls inside Application:")
    try:
        children = list(dialog.descendants())
    except Exception as exc:
        print("  could not list descendants:", exc)
        return

    if not children:
        print("  (none)")
        return

    for child in children:
        name = label_of(child)
        ctype = control_type_of(child)
        if not name and not ctype:
            continue
        print("  -", repr(name), "|", ctype)


def main():
    desktop = Desktop(backend="uia")
    shoper = find_target(desktop)
    if not shoper:
        raise SystemExit("Could not find Order Allocation window.")

    print("Focusing Shoper")
    shoper.set_focus()
    time.sleep(0.3)

    sync = find_sync(shoper)
    if not sync:
        raise SystemExit("Could not find Sync in that window.")

    print("Clicking Sync")
    sync.click_input()

    dialog = find_application(shoper)
    if not dialog:
        raise SystemExit("Could not find Application sub-window inside Shoper.")

    dump_dialog(dialog)


if __name__ == "__main__":
    main()
