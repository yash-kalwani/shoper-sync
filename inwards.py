"""
Jockey customizations: open PT Files and type invoice numbers.
"""
import sys
import time
from decimal import Decimal, InvalidOperation, ROUND_CEILING, ROUND_FLOOR

from pywinauto import Desktop

TARGET = "MainMenu"
MENU_ITEM = "jockey customization"
PTFILES_ITEM = "ptfiles"
PT_FILES_WINDOW = "pt files"
PT_FILE_DOWNLOADER = "pt file downloader"  # Window (50032) at end of part 1
SHOPER_DIALOG = "shoper"
SHOPER_MAIN = "Shoper -  (MH-SAINATH ENTERPRISES - MDC)"
STOCK_MENU = "stock"
GOODS_INWARDS = "good inwards"
GOODS_INWARDS_WINDOW = "goods inwards"  # modal Window (50032) after Ref/DC tabs
CUSTOMIZATION_MENU = "customization"
DOWNLOAD_DIALOG_TIMEOUT = 300
DOWNLOAD_OK_DELAY = 5
GOODS_RECEIPT = "goods receipt"
TRANSACTION_TYPE_AUTOMATION_ID = "3"
FIELD_4_AUTOMATION_ID = "4"  # Supplier ID — rename later if we tidy var names
FIELD_5_AUTOMATION_ID = "5"
REASON_CODE_AUTOMATION_ID = "8"  # Reason code — last focused AutomationId before we stop
DC_INV_TOTAL_AUTOMATION_ID = "60"  # DC/Inv total, Edit (50004), no name
GOODS_RECEIPT_OK_AUTOMATION_ID = "38"  # OK button on Goods Receipt
THUNDER_FORM_CLASS = "ThunderRT6FormDC"
CHILD_OK_AUTOMATION_ID = "21"  # OK on unnamed ThunderRT6FormDC child of Goods Receipt
BROWSE_WINDOW = "browse"
REF_DC_BROWSE = "ref./ dc no browse"
BROWSE_TIMEOUT = 300
REF_DC_BROWSE_TIMEOUT = 420  # 7 min
BROWSE_POLL = 5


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


def class_name_of(el):
    try:
        return str(el.element_info.class_name or "")
    except Exception:
        return ""


def parse_cli():
    usage = "Usage: py inwards.py k|o [invoice numbers...]"
    if len(sys.argv) < 2:
        raise SystemExit(usage)
    supplier_choice = None
    invoices = []
    for arg in sys.argv[1:]:
        for part in arg.split(","):
            part = part.strip()
            if not part:
                continue
            low = part.lower()
            if low in ("k", "o"):
                if supplier_choice is not None:
                    raise SystemExit(usage)
                supplier_choice = low
            else:
                invoices.append(part)
    if supplier_choice is None:
        raise SystemExit(usage)
    return supplier_choice, invoices


def invoice_numbers_from_cli():
    _supplier_choice, invoices = parse_cli()
    if not invoices:
        raise SystemExit("Usage: py inwards.py k|o 4 5 6 7 8 9 10")
    return ",".join(invoices)


def find_jockey_window(desktop):
    for window in desktop.windows():
        if norm(label_of(window)) == norm(TARGET):
            return window
    return None


def wait_for_jockey_window(desktop, timeout=15):
    end = time.time() + timeout
    while time.time() < end:
        jockey = find_jockey_window(desktop)
        if jockey:
            return jockey
        time.sleep(0.3)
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


def find_ptfiles_item(menu):
    for el in menu.descendants():
        if norm(label_of(el)) == PTFILES_ITEM:
            return el
    return None


def find_pt_files_window(jockey, timeout=10):
    end = time.time() + timeout
    while time.time() < end:
        try:
            for child in jockey.descendants(control_type="Window"):
                if PT_FILES_WINDOW in norm(label_of(child)):
                    return child
        except Exception:
            pass
        time.sleep(0.3)
    return None


def find_edit(window):
    for el in window.descendants(control_type="Edit"):
        return el
    return None


def find_download(window):
    for el in window.descendants(control_type="Button"):
        if norm(label_of(el)) == "download":
            return el
    return None


def find_shoper_dialog(desktop, jockey, timeout=DOWNLOAD_DIALOG_TIMEOUT):
    end = time.time() + timeout
    while time.time() < end:
        try:
            for child in jockey.descendants(control_type="Window"):
                if norm(label_of(child)) == SHOPER_DIALOG:
                    return child
        except Exception:
            pass
        try:
            for window in desktop.windows():
                if norm(label_of(window)) == SHOPER_DIALOG:
                    return window
        except Exception:
            pass
        time.sleep(0.5)
    return None


def click_ok(dialog):
    for btn in dialog.descendants(control_type="Button"):
        if norm(label_of(btn)).replace("&", "") == "ok":
            btn.click_input()
            return True
    return False


def find_button(root, needle):
    needle = norm(needle).replace("&", "")
    for btn in root.descendants(control_type="Button"):
        if norm(label_of(btn)).replace("&", "") == needle:
            return btn
    return None


def find_goods_inwards_yes_no(desktop, receipt, timeout=BROWSE_TIMEOUT, poll=BROWSE_POLL):
    end = time.time() + timeout
    while time.time() < end:
        print("Checking for Goods Inwards Yes/No")
        candidates = []
        try:
            for window in desktop.windows():
                if GOODS_INWARDS_WINDOW in norm(label_of(window)):
                    candidates.append(window)
        except Exception:
            pass
        try:
            for child in receipt.descendants(control_type="Window"):
                if GOODS_INWARDS_WINDOW in norm(label_of(child)):
                    candidates.append(child)
        except Exception:
            pass
        for win in candidates:
            yes_btn = find_button(win, "yes")
            no_btn = find_button(win, "no")
            if yes_btn and no_btn:
                return win, no_btn
        remaining = end - time.time()
        if remaining <= 0:
            break
        time.sleep(min(poll, remaining))
    return None, None


def find_shoper_main(desktop):
    for window in desktop.windows():
        if norm(label_of(window)) == norm(SHOPER_MAIN):
            return window
    return None


def automation_id_of(el):
    try:
        return str(el.element_info.automation_id or "")
    except Exception:
        return ""


def find_goods_receipt(desktop):
    for window in desktop.windows():
        if GOODS_RECEIPT in norm(label_of(window)):
            return window
    return None


def find_add(window):
    for el in window.descendants():
        if norm(label_of(el)) == "add":
            return el
    return None


def find_transaction_type_combo(window):
    for el in window.descendants(control_type="ComboBox"):
        if automation_id_of(el) == TRANSACTION_TYPE_AUTOMATION_ID:
            return el
    return None


def find_open_button(combo):
    for el in combo.descendants(control_type="Button"):
        if norm(label_of(el)) == "open":
            return el
    return None


def find_by_automation_id(root, auto_id):
    auto_id = str(auto_id)
    for el in root.descendants():
        if automation_id_of(el) == auto_id:
            return el
    return None


def find_thunder_child_ok(receipt, timeout=BROWSE_TIMEOUT, poll=BROWSE_POLL):
    end = time.time() + timeout
    while time.time() < end:
        print("Checking for ThunderRT6FormDC child with OK (AutomationId 21)")
        try:
            for child in receipt.descendants(control_type="Window"):
                if class_name_of(child) != THUNDER_FORM_CLASS:
                    continue
                ok_btn = find_by_automation_id(child, CHILD_OK_AUTOMATION_ID)
                if ok_btn:
                    return child, ok_btn
        except Exception:
            pass
        remaining = end - time.time()
        if remaining <= 0:
            break
        time.sleep(min(poll, remaining))
    return None, None


def edit_text_of(el):
    try:
        val = el.get_value()
        if val:
            return val
    except Exception:
        pass
    try:
        return el.window_text() or ""
    except Exception:
        return ""


def round_dc_inv_total(text):
    cleaned = (
        str(text)
        .replace(",", "")
        .replace("₹", "")
        .replace("Rs", "")
        .replace("rs", "")
        .strip()
    )
    try:
        amount = Decimal(cleaned)
    except InvalidOperation:
        return None
    frac = amount - amount.to_integral_value(rounding=ROUND_FLOOR)
    if frac > Decimal("0.50"):
        return amount.to_integral_value(rounding=ROUND_CEILING)
    return amount.to_integral_value(rounding=ROUND_FLOOR)


def has_scrollbar(el):
    try:
        return bool(el.descendants(control_type="ScrollBar"))
    except Exception:
        return False


def find_scroll_pane(root):
    try:
        if "pane" in control_type_of(root).lower() and has_scrollbar(root):
            return root
    except Exception:
        pass
    try:
        panes = root.descendants(control_type="Pane")
    except Exception:
        return None
    for el in panes:
        if has_scrollbar(el):
            return el
    return None


def find_scroll_pane_near(el, fallback):
    pane = find_scroll_pane(el)
    if pane:
        return pane
    current = el
    for _ in range(6):
        try:
            current = current.parent()
        except Exception:
            break
        if current is None:
            break
        pane = find_scroll_pane(current)
        if pane:
            return pane
    return find_scroll_pane(fallback)


def focus_element(el):
    try:
        el.set_focus()
        return True
    except Exception:
        pass
    try:
        el.click_input()
        return True
    except Exception:
        return False


def find_browse_window(desktop, receipt, timeout=15):
    end = time.time() + timeout
    while time.time() < end:
        for window in desktop.windows():
            if BROWSE_WINDOW in norm(label_of(window)):
                return window
        try:
            for child in receipt.descendants(control_type="Window"):
                if BROWSE_WINDOW in norm(label_of(child)):
                    return child
        except Exception:
            pass
        time.sleep(0.3)
    return None


def find_named_window(desktop, receipt, needle, timeout=15, poll=0.3, log_checks=False):
    needle = norm(needle)
    end = time.time() + timeout
    while time.time() < end:
        if log_checks:
            print("Checking for window:", needle)
        for window in desktop.windows():
            if needle in norm(label_of(window)):
                return window
        try:
            for child in receipt.descendants(control_type="Window"):
                if needle in norm(label_of(child)):
                    return child
        except Exception:
            pass
        remaining = end - time.time()
        if remaining <= 0:
            break
        time.sleep(min(poll, remaining))
    return None


def print_visible_windows(desktop, receipt):
    print("Top-level windows:")
    for window in desktop.windows():
        name = label_of(window)
        if name:
            print(" -", repr(name), "|", control_type_of(window))
    print("Window children inside Goods Receipt:")
    try:
        found = False
        for child in receipt.descendants(control_type="Window"):
            name = label_of(child)
            if not name:
                continue
            found = True
            print(" -", repr(name), "|", control_type_of(child))
        if not found:
            print(" - (none)")
    except Exception as exc:
        print(" - could not list:", exc)


def find_named_menu_item(root, needle, exact=False):
    needle = norm(needle)
    contains = None
    for el in root.descendants():
        if "menu" not in control_type_of(el).lower():
            continue
        name = norm(label_of(el)).replace("&", "")
        if name == needle:
            return el
        if not exact and contains is None and needle in name:
            contains = el
    return contains


def open_jockey_from_shoper(desktop, shoper):
    print("Focusing:", label_of(shoper))
    shoper.set_focus()
    time.sleep(0.3)

    custom = find_named_menu_item(shoper, CUSTOMIZATION_MENU, exact=True)
    if not custom:
        custom = find_named_menu_item(shoper, "customizations", exact=True)
    if not custom:
        raise SystemExit("Could not find Customization menu item.")

    print("Clicking Customization")
    custom.click_input()
    time.sleep(0.5)

    jockey_item = find_named_menu_item(custom, MENU_ITEM)
    if not jockey_item:
        jockey_item = find_named_menu_item(shoper, MENU_ITEM)
    if not jockey_item:
        raise SystemExit("Could not find Jockey Customization menu item.")

    print("Clicking:", label_of(jockey_item))
    jockey_item.click_input()

    jockey = wait_for_jockey_window(desktop)
    if not jockey:
        raise SystemExit("Timed out waiting for Jockey MainMenu window.")
    return jockey


def ensure_jockey_window(desktop):
    jockey = find_jockey_window(desktop)
    if jockey:
        print("Found Jockey window:", label_of(jockey))
        return jockey

    print("Jockey window not found, looking for Shoper")
    shoper = find_shoper_main(desktop)
    if not shoper:
        raise SystemExit("Could not find Jockey MainMenu or Shoper window.")

    print("Found Shoper, opening Jockey Customization")
    return open_jockey_from_shoper(desktop, shoper)


def main():
    desktop = Desktop(backend="uia")
    supplier_choice, invoices = parse_cli()
    invoice_numbers = ",".join(invoices)
    print("Supplier choice:", supplier_choice)
    print("Invoices:", invoice_numbers or "(none)")
    if not invoices:
        raise SystemExit("Usage: py inwards.py k|o 4 5 6 7 8 9 10")

    # --- Part 1: Jockey PT Files download ---
    # Frontend fire test: run through the invoice log, then stop.
    jockey = find_jockey_window(desktop)
    if jockey:
        print("Jockey already open:", label_of(jockey))
    else:
        shoper = find_shoper_main(desktop)
        if not shoper:
            raise SystemExit("Could not find Jockey MainMenu or Shoper window.")
        print("Jockey not open, opening from Shoper")
        jockey = open_jockey_from_shoper(desktop, shoper)

    print("Focusing:", label_of(jockey))
    jockey.set_focus()
    time.sleep(0.3)

    item = find_jockey_menu_item(jockey)
    if not item:
        raise SystemExit("Could not find Jockey customization menu item.")

    print("Clicking:", label_of(item))
    item.click_input()
    time.sleep(0.5)

    ptfiles = find_ptfiles_item(item)
    if not ptfiles:
        raise SystemExit("Could not find PTFILES menu item.")

    print("Clicking:", label_of(ptfiles))
    ptfiles.click_input()

    pt_window = find_pt_files_window(jockey)
    if not pt_window:
        raise SystemExit("Could not find PT Files window.")

    print("Found PT Files window")
    edit = find_edit(pt_window)
    if not edit:
        raise SystemExit("Could not find edit box in PT Files.")

    print("Typing invoice numbers:", invoice_numbers)
    print("Stopped before typing (frontend fire test)")
    return

    # edit.click_input()
#     try:
#         edit.set_edit_text(invoice_numbers)
#     except Exception:
#         edit.type_keys(invoice_numbers, with_spaces=False)
#
#     # Rare dialog after Download: window "Pt File Downloader" (ControlType Window 50032)
#     # with OK (ControlType Button 50000). Text: "This Invoice Number Has Been Already
#     # Downloaded: ${invoice number}. Kindly Do The Inward." Handle later if it appears.
#     download = find_download(pt_window)
#     if not download:
#         raise SystemExit("Could not find Download button.")
#     print("Clicking Download")
#     download.click_input()
#     print("Part 1 done (Download clicked)")
#
#     print("Waiting for Shoper dialog (timeout 5 min)")
#     dialog = find_shoper_dialog(desktop, jockey)
#     if not dialog:
#         raise SystemExit("Timed out waiting for Shoper dialog.")
#
#     print("Shoper dialog appeared, waiting 5 seconds")
#     time.sleep(DOWNLOAD_OK_DELAY)
#     if not click_ok(dialog):
#         raise SystemExit("Could not find OK on the Shoper dialog.")
#     print("Clicked OK")
#
#     print("Closing PT Files")
#     try:
#         pt_window.close()
#     except Exception:
#         still_open = find_pt_files_window(jockey, timeout=3)
#         if still_open:
#             still_open.close()
#     time.sleep(0.5)

#     jockey = find_jockey_window(desktop)

#     print("Waiting for pt file download confirmation modal (timeout 5 min, check every 5s)")
#     pt_downloader = find_named_window(
#         desktop,
#         jockey,
#         PT_FILE_DOWNLOADER,
#         timeout=DOWNLOAD_DIALOG_TIMEOUT,
#         poll=BROWSE_POLL,
#         log_checks=True,
#     )
#     if not pt_downloader:
#         raise SystemExit("Timed out waiting for pt file download confirmation modal.")
#     print("Found pt file download confirmation modal")
#     print("Focusing pt file download confirmation modal")
#     if not focus_element(pt_downloader):
#         raise SystemExit("Could not focus pt file download confirmation modal.")
#     time.sleep(0.2)
#     pt_downloader.type_keys("{ENTER}")
#     print("Pressed Enter on pt file download confirmation modal")

    # --- Part 2: Shoper Good Inwards ---
#     for index, _invoice in enumerate(invoices, 1):
#         print("Part 2 loop", index, "of", len(invoices))
#         receipt = find_goods_receipt(desktop)
#         if receipt:
#             print("Goods Receipt already open:", label_of(receipt))
#         else:
#             shoper = find_shoper_main(desktop)
#             if not shoper:
#                 raise SystemExit("Could not find Shoper main window.")
        
#             print("Focusing:", label_of(shoper))
#             shoper.set_focus()
#             time.sleep(0.3)
        
#             stock = find_named_menu_item(shoper, STOCK_MENU)
#             if not stock:
#                 raise SystemExit("Could not find Stock menu item.")
        
#             print("Clicking Stock")
#             stock.click_input()
#             time.sleep(0.5)
        
#             goods = find_named_menu_item(stock, GOODS_INWARDS)
#             if not goods:
#                 goods = find_named_menu_item(stock, "goods inwards")
#             if not goods:
#                 goods = find_named_menu_item(shoper, GOODS_INWARDS)
#             if not goods:
#                 goods = find_named_menu_item(shoper, "goods inwards")
#             if not goods:
#                 raise SystemExit("Could not find Good Inwards menu item.")
        
#             print("Clicking:", label_of(goods))
#             goods.click_input()
#             print("Clicked Good Inwards")
        
#             print("Waiting for Goods Receipt (timeout 5 min, check every 5s)")
#             receipt = find_named_window(
#                 desktop,
#                 shoper,
#                 GOODS_RECEIPT,
#                 timeout=BROWSE_TIMEOUT,
#                 poll=BROWSE_POLL,
#                 log_checks=True,
#             )
#             if not receipt:
#                 raise SystemExit("Timed out waiting for Goods Receipt.")
        
#         print("Focusing:", label_of(receipt))
#         receipt.set_focus()
#         time.sleep(0.3)
        
#         add = find_add(receipt)
#         if not add:
#             raise SystemExit("Could not find Add.")
#         print("Clicking Add")
#         add.click_input()
#         time.sleep(0.1)
        
        # Step 1: Transaction type
#         combo = find_transaction_type_combo(receipt)
#         if not combo:
#             raise SystemExit("Could not find Transaction Type ComboBox (AutomationId 3).")
        
#         open_btn = find_open_button(combo)
#         if not open_btn:
#             raise SystemExit("Could not find Open on the Transaction Type ComboBox.")
#         print("Clicking dropdown of Transaction Type")
#         open_btn.click_input()
#         time.sleep(0.1)
#         print("Pressing Down")
#         combo.type_keys("{DOWN}")
#         time.sleep(0.1)
#         combo.type_keys("{ENTER}")
#         print("Pressed Enter")
#         time.sleep(0.1)
        
        # Step 2: Reason code
        # Last focused AutomationId is 8 = Reason code
#         reason = find_by_automation_id(receipt, REASON_CODE_AUTOMATION_ID)
#         if not reason:
#             raise SystemExit("Could not find control AutomationId 8.")
#         print("Clicking AutomationId 8 (Reason code)")
#         reason.click_input()
#         time.sleep(0.2)
#         reason.type_keys("{F2}")
#         print("Pressed F2")
        
#         print("Waiting for Browse (timeout 5 min, check every 5s)")
#         browse = find_named_window(
#             desktop,
#             receipt,
#             BROWSE_WINDOW,
#             timeout=BROWSE_TIMEOUT,
#             poll=BROWSE_POLL,
#             log_checks=True,
#         )
#         if not browse:
#             raise SystemExit("Timed out waiting for Browse.")
#         print("Focusing Browse")
#         if not focus_element(browse):
#             raise SystemExit("Could not focus Browse.")
#         time.sleep(0.2)
#         browse.type_keys("{DOWN}")
#         time.sleep(0.2)
#         browse.type_keys("{ENTER}")
#         print("Selected Browse item")
        
        # Step 3: Supplier ID
        # AutomationId 4 is Supplier ID — focus and F2
#         field4 = find_by_automation_id(receipt, FIELD_4_AUTOMATION_ID)
#         if not field4:
#             raise SystemExit("Could not find control AutomationId 4.")
#         print("Focusing AutomationId 4 (Supplier ID)")
#         field4.click_input()
#         time.sleep(0.2)
#         field4.type_keys("{F2}")
#         print("Pressed F2 on Supplier ID")
        
#         print("Waiting for Supplier Browse (timeout 5 min, check every 5s)")
#         supplier_browse = find_named_window(
#             desktop,
#             receipt,
#             BROWSE_WINDOW,
#             timeout=BROWSE_TIMEOUT,
#             poll=BROWSE_POLL,
#             log_checks=True,
#         )
#         if not supplier_browse:
#             raise SystemExit("Timed out waiting for Supplier Browse.")
#         print("Focusing Supplier Browse")
#         if not focus_element(supplier_browse):
#             raise SystemExit("Could not focus Supplier Browse.")
#         time.sleep(0.2)
        # k = Enter only (no extra Downs). o = Down twice then Enter (2000 / Odisa).
#         if supplier_choice == "o":
#             supplier_browse.type_keys("{DOWN}")
#             time.sleep(0.2)
#             supplier_browse.type_keys("{DOWN}")
#             time.sleep(0.2)
#         supplier_browse.type_keys("{ENTER}")
#         print("Selected Supplier Browse item")
        
        # Step 4: Ref / DC No
#         field5 = find_by_automation_id(receipt, FIELD_5_AUTOMATION_ID)
#         if not field5:
#             raise SystemExit("Could not find control AutomationId 5.")
#         print("Focusing AutomationId 5")
#         field5.click_input()
#         print("Pressing F2 on AutomationId 5 (this step takes time)")
#         field5.type_keys("{F2}")
        
#         print("Waiting for Ref./ DC No Browse (timeout 7 min, check every 5s)")
#         ref_browse = find_named_window(
#             desktop,
#             receipt,
#             REF_DC_BROWSE,
#             timeout=REF_DC_BROWSE_TIMEOUT,
#             poll=BROWSE_POLL,
#             log_checks=True,
#         )
#         if not ref_browse:
#             raise SystemExit("Timed out waiting for Ref./ DC No Browse.")
#         print("Found Ref./ DC No Browse")
#         print("Focusing Ref./ DC No Browse")
#         if not focus_element(ref_browse):
#             raise SystemExit("Could not focus Ref./ DC No Browse.")
#         ref_browse.type_keys("{ENTER}")
#         print("Selected Ref./ DC No Browse item")
        
#         print("Inward bill selected tabbing 4 times so that the bill loads in the UI")
#         receipt.set_focus()
#         time.sleep(1)
#         print("Pressing Tab")
#         receipt.type_keys("{TAB}")
#         time.sleep(0.2)
#         print("Pressing Tab")
#         receipt.type_keys("{TAB}")
#         time.sleep(0.2)
#         print("Pressing Tab")
#         receipt.type_keys("{TAB}")
#         time.sleep(0.2)
#         print("Pressing Tab")
#         receipt.type_keys("{TAB}")
#         print("Pressed Tab 4 times")
        
#         print("Waiting for Mismatch amount notification (timeout 5 min, check every 5s)")
#         goods_inwards_win = find_named_window(
#             desktop,
#             receipt,
#             GOODS_INWARDS_WINDOW,
#             timeout=BROWSE_TIMEOUT,
#             poll=BROWSE_POLL,
#             log_checks=True,
#         )
#         if not goods_inwards_win:
#             raise SystemExit("Timed out waiting for Goods Inwards window.")
#         print("Found Mismatch amount notification")
#         print("Focusing Mismatch amount notification")
#         if not focus_element(goods_inwards_win):
#             raise SystemExit("Could not focus Mismatch amount notification.")
#         time.sleep(0.2)
#         goods_inwards_win.type_keys("{ENTER}")
#         print("Pressed Enter on Mismatch amount notification")
        
        # DC/Inv total amount (AutomationId 60, unnamed Edit).
#         dc_inv_total = find_by_automation_id(receipt, DC_INV_TOTAL_AUTOMATION_ID)
#         if not dc_inv_total:
#             raise SystemExit("Could not find DC/Inv total.")
#         print("Focusing DC/Inv total")
#         dc_inv_total.click_input()
        # Amount fills in after mismatch Enter; wait until the edit has text.
#         print("Waiting for DC/Inv total amount (timeout 5 min, check every 5s)")
#         value = ""
#         populated_end = time.time() + BROWSE_TIMEOUT
#         while time.time() < populated_end:
#             value = edit_text_of(dc_inv_total)
#             if str(value).strip():
#                 break
#             print("Checking for DC/Inv total amount")
#             time.sleep(BROWSE_POLL)
#         print("DC/Inv total:", value)
#         rounded = round_dc_inv_total(value)
#         if rounded is None:
#             print("Could not parse DC/Inv total for rounding")
#             return
#         if rounded == rounded.to_integral_value():
#             rounded_text = str(int(rounded))
#         else:
#             rounded_text = format(rounded, "f")
#         print("DC/Inv total rounded:", rounded_text)
#         print("Setting DC/Inv total")
#         try:
#             dc_inv_total.set_edit_text(rounded_text)
#         except Exception:
#             dc_inv_total.type_keys("^a")
#             dc_inv_total.type_keys(rounded_text, with_spaces=False)
#         print("Set DC/Inv total to", rounded_text)
        
#         print("Moving focus out of DC/Inv total")
#         dc_inv_total.type_keys("{TAB}")
        
#         print("Waiting for Goods Inwards window (timeout 5 min, check every 5s)")
#         goods_inwards_after_total = find_named_window(
#             desktop,
#             receipt,
#             GOODS_INWARDS_WINDOW,
#             timeout=BROWSE_TIMEOUT,
#             poll=BROWSE_POLL,
#             log_checks=True,
#         )
#         if not goods_inwards_after_total:
#             raise SystemExit("Timed out waiting for Goods Inwards window.")
#         print("Found Goods Inwards")
#         print("Focusing Goods Inwards")
#         if not focus_element(goods_inwards_after_total):
#             raise SystemExit("Could not focus Goods Inwards.")
#         time.sleep(0.2)
#         goods_inwards_after_total.type_keys("{ENTER}")
#         print("Pressed Enter on Goods Inwards")
        
        
#         time.sleep(0.2)
#         ok_btn = find_by_automation_id(receipt, GOODS_RECEIPT_OK_AUTOMATION_ID)
#         if not ok_btn:
#             raise SystemExit("Could not find Goods Receipt OK (AutomationId 38).")
#         print("Clicking Goods Receipt OK")
#         ok_btn.click_input()
#         print("Clicked Goods Receipt OK")
        
#         print("Waiting for unnamed ThunderRT6FormDC child (timeout 5 min, check every 5s)")
#         _dialog, child_ok = find_thunder_child_ok(receipt)
#         if not child_ok:
#             raise SystemExit("Timed out waiting for ThunderRT6FormDC OK (AutomationId 21).")
#         print("Clicking child OK (AutomationId 21)")
#         child_ok.click_input()
#         print("Clicked child OK")
        
#         print("Waiting for Goods Inwards Yes/No (timeout 5 min, check every 5s)")
#         _yes_no, no_btn = find_goods_inwards_yes_no(desktop, receipt)
#         if not no_btn:
#             raise SystemExit("Timed out waiting for Goods Inwards Yes/No.")
#         print("Clicking No")
#         no_btn.click_input()
#         print("Clicked No")


if __name__ == "__main__":
    main()
