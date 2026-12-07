"""
Shoper 9 Order Allocation: Sync -> confirm Yes/No -> optional Auto Refresh
-> wait for Order Downloading -> OK.

The Sync confirm is a custom overlay ("Click Yes to Sync??"), not a
standard Window titled Application. Matching "Application" as a substring
hits the wrong node and then never sees the Yes button.
"""
import time

from pywinauto import Desktop

TIMEOUT_NEXT = 60
TIMEOUT_DOWNLOAD = 300


def names_of(el):
    parts = []
    for getter in (
        lambda: el.window_text(),
        lambda: el.element_info.name,
    ):
        try:
            value = getter()
            if value:
                parts.append(str(value))
        except Exception:
            pass
    return " | ".join(parts)


def control_type_of(el):
    try:
        return str(el.element_info.control_type or "")
    except Exception:
        return ""


def texts(el):
    out = []
    try:
        out.append((el.window_text() or "").replace("&", "").strip())
    except Exception:
        pass
    try:
        out.append((el.element_info.name or "").replace("&", "").strip())
    except Exception:
        pass
    return [t for t in out if t]


def walk(root):
    yield root
    try:
        for child in root.descendants():
            yield child
    except Exception:
        pass


def is_named(el, label):
    return any(t.lower() == label.lower() for t in texts(el))


def find_sync():
    desktop = Desktop(backend="uia")
    for window in desktop.windows():
        try:
            for btn in window.descendants(control_type="Button"):
                if is_named(btn, "sync"):
                    return window, btn
        except Exception:
            continue
    return None, None


def click_yes(root, timeout=TIMEOUT_NEXT, context=""):
    """Find a control named Yes anywhere under root / other top-level windows."""
    desktop = Desktop(backend="uia")
    end = time.time() + timeout
    while time.time() < end:
        popup = None
        yes_controls = []
        roots = [root]
        try:
            roots.extend(desktop.windows())
        except Exception:
            pass

        for node in roots:
            for el in walk(node):
                try:
                    blob = names_of(el).lower()
                    if "click yes to sync" in blob:
                        popup = el
                    if is_named(el, "yes"):
                        yes_controls.append(el)
                except Exception:
                    continue

        if popup:
            print("Found popup:", names_of(popup))
            for el in walk(popup):
                if is_named(el, "yes"):
                    print("Clicking Yes in popup")
                    el.click_input()
                    return True

        if yes_controls:
            print("Clicking Yes", context)
            yes_controls[0].click_input()
            return True

        time.sleep(0.3)

    print("No Yes control found", context)
    print("Nearby names:")
    for el in walk(root):
        try:
            name = names_of(el)
            if not name.strip():
                continue
            low = name.lower()
            if any(k in low for k in ("yes", "no", "sync", "application", "refresh")):
                print(" -", name[:150], "|", control_type_of(el))
        except Exception:
            continue
    return False


def find_named(needle, root):
    needle = needle.lower()
    desktop = Desktop(backend="uia")
    for el in walk(root):
        try:
            if needle in names_of(el).lower():
                return el
        except Exception:
            continue
    for window in desktop.windows():
        try:
            if needle in names_of(window).lower():
                return window
        except Exception:
            continue
    return None


def click_ok_on_download(parent, timeout=TIMEOUT_DOWNLOAD):
    end = time.time() + timeout
    while time.time() < end:
        dialog = find_named("order downloading", parent)
        if dialog:
            try:
                for el in walk(dialog):
                    if is_named(el, "ok"):
                        print("Clicking OK")
                        el.click_input()
                        print("Done")
                        return True
            except Exception:
                pass
        time.sleep(0.3)
    return False


def main():
    parent, sync = find_sync()
    if not sync:
        raise SystemExit("Could not find Sync. Open the Shoper order screen first.")

    print("Found Sync in:", parent.window_text())
    parent.set_focus()
    sync.click_input()

    if not click_yes(parent, context="after Sync"):
        raise SystemExit("Timed out waiting for Yes after Sync")

    end = time.time() + TIMEOUT_NEXT
    download = None
    while time.time() < end:
        auto = find_named("auto refresh", parent)
        if auto:
            print("Found Auto Refresh")
            click_yes(auto, timeout=TIMEOUT_NEXT, context="on Auto Refresh")
            break
        download = find_named("order downloading", parent)
        if download:
            print("Found Order Downloading (no Auto Refresh)")
            break
        time.sleep(0.3)
    else:
        print("No further window")
        return

    if download is None:
        end = time.time() + TIMEOUT_DOWNLOAD
        while time.time() < end:
            download = find_named("order downloading", parent)
            if download:
                print("Found Order Downloading")
                break
            time.sleep(0.3)
        else:
            print("No further window")
            return

    print("Waiting for OK")
    if not click_ok_on_download(parent):
        raise SystemExit("Timed out waiting for OK")


if __name__ == "__main__":
    main()
