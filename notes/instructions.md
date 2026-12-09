# Inwards automation — handoff

Automate **goods inwards** in Shoper 9 + Jockey customizations on a Windows POS PC. Do **not** rebuild Shoper. Drive the existing UI with **pywinauto** (`backend="uia"`).

Repo: https://github.com/yash-kalwani/shoper-sync  
Code is edited here; the script **runs on Windows**. After changes: `git add . && git commit -m 'fix' && git push`. On Windows: `git pull` then `py inwards.py`.

Full business steps: `notes/inwards.md`. Convert **one UI step at a time**, run, confirm, then the next. Comment out earlier steps when isolating a new one.

## Apps and windows

| What | How to find it |
|---|---|
| Jockey | Top-level window title `MainMenu` (Insights text: JOCKEY SHOPER9 CUSTOMIZATION APPLICATIONS) |
| Shoper main | `Shoper -  (MH-SAINATH ENTERPRISES - MDC)` — two spaces after `-`, `MH-SAINATH` with no spaces |
| Goods Receipt | Title **contains** `Goods Receipt` (date in the title changes daily) |
| Inspect UI | Accessibility Insights for Windows (run as admin if Shoper is admin) |

If Shoper is elevated, run PowerShell/`py` as admin too.

## How to identify controls

1. **Name** + **ControlType** (Button, MenuItem, Window, ListItem, …)
2. **AutomationId** — Insights → hover control → Details → Properties. Enable “all properties that have values” if missing. Empty id is normal on this app.
3. **Nth control of a type** under a known parent window
4. **Keyboard** (F2, Down, Enter, Tab) when that is how the operator does it

Do **not** use painted labels (e.g. “Transaction Type” is not hoverable). Do **not** start with BoundingRectangle.

Child dialogs are often **inside** the parent window, not top-level (`Application` confirm, `PT Files`). Message boxes may be top-level (`Shoper`). Always dump titles when a find fails.

## Script: `inwards.py`

Active path in `main()` (Goods Receipt must **already be open**):

1. Focus Goods Receipt
2. Click **Add**
3. ComboBox **AutomationId `3`** → click **Open** → ListItem **Purchase**
4. Click **AutomationId `8`** (reason code) → **F2**
5. Wait for window named **Browse** → Down → Enter

**Stuck here:** F2 prints `Pressed F2`, then **Browse is not found**. After F2 the script logs top-level windows and Window children of Goods Receipt. Use that dump to get the real Browse title, then fix the matcher.

Commented out in `main()` (worked, re-enable later):

- Jockey `MainMenu` → menu **Jockey customization** → **PTFILES** → **PT Files** window
- Invoice numbers from CLI (`py inwards.py 4 5 6 7`) joined with commas — **still commented**; Download was tested **without** filling the box
- **Download** → wait up to 5 min for dialog titled exactly `Shoper` → wait 5s → **OK** → close **PT Files**
- Shoper main → **Stock** → **Good Inwards** (opens Goods Receipt)

Helpers for the commented flow are still in the file.

## Not done yet (from `notes/inwards.md`)

After reason/supplier browse:

- Supplier ID: F2, pick one
- Tab to ref/DC, pick each imported invoice, OK
- Tab through lines; round-off in bottom right (if note round-off **> 1 Rs** → No, else Yes)
- OK / OK / print audit trail → **No**
- Back to Jockey → **Batch Migration** → **Update**; close the modal (it does not close itself)

Round-off is the intended remaining **manual** check.

## Windows run

```powershell
cd $env:USERPROFILE\Desktop\shoper-sync
git pull
py inwards.py
```

Need `pywinauto` (`py -m pip install -r requirements.txt`).
