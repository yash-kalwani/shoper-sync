"""
Jockey customizations: focus MainMenu, click the Jockey customization menu.
"""
import time

from pywinauto import Desktop

TARGET = "MainMenu"
MENU_ITEM = "jockey customization"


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


def find_jockey_window(desktop):
    for window in desktop.windows():
        if norm(label_of(window)) == norm(TARGET):
            return window
    return None


def find_jockey_menu_item(window):
    for el in window.descendants():
        if MENU_ITEM not in norm(label_of(el)):
            continue
        ctype = control_type_of(el).lower()
        if "menu" in ctype:
            return el
    for el in window.descendants():
        if norm(label_of(el)) == MENU_ITEM:
            return el
    return None


def main():
    desktop = Desktop(backend="uia")
    jockey = find_jockey_window(desktop)
    if not jockey:
        raise SystemExit("Could not find Jockey MainMenu window.")

    print("Focusing:", label_of(jockey))
    jockey.set_focus()
    time.sleep(0.3)

    item = find_jockey_menu_item(jockey)
    if not item:
        raise SystemExit("Could not find Jockey customization menu item.")

    print("Clicking:", label_of(item), "|", control_type_of(item))
    item.click_input()
    time.sleep(0.5)

    print("Dropdown menu items:")
    found = False
    for el in item.descendants():
        name = label_of(el)
        ctype = control_type_of(el)
        if not name:
            continue
        found = True
        print(" -", repr(name), "|", ctype)

    if not found:
        print(" - (none under the menu item)")
        print("Menu items inside MainMenu:")
        for el in jockey.descendants():
            if "menu" not in control_type_of(el).lower():
                continue
            name = label_of(el)
            if not name:
                continue
            print(" -", repr(name), "|", control_type_of(el))


if __name__ == "__main__":
    main()
