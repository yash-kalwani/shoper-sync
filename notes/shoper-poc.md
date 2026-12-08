# Shoper 9 POC (from ocr workspace chat)

Windows POS: Shoper 9, screen **Order Allocation / Order Scanning**.
Window title looks like: `Order Allocation  Scanning-08V-MH-SAINATH ENTERPRISES - MDC`.
Screen is treated as fixed (resolution / scale / window position do not change).

Do not rebuild Shoper. Drive the existing UI. Keep billing inside Shoper.

## What we verified

Accessibility Insights (run as admin if Shoper is admin) can see real named controls for most of this flow. It is a control tree, not a webpage DOM.

| Control | Name | ControlType |
|---|---|---|
| Sync | `Sync` | Button |
| Confirm dialog | `Application` | Window |
| Confirm Yes | `Yes` | Button |
| Auto Refresh dialog | `Auto Refresh` | Window |
| Auto Refresh Yes | `Yes` | Button |
| Download dialog | `Order Downloading...` | Window |
| Download OK | `OK` | Button |

**Scan** shortcut that worked: `Alt+S`, then `Enter` on the OK modal.

The Sync confirm is a **custom overlay** on the grid: “Click Yes to Sync??” with Yes / No. It is not a normal titled window. Matching a tree node whose name contains `Application` and then looking for Yes only under that node misses the real Yes button.

## Flow to automate first

1. Click **Sync**
2. Click **Yes** on the overlay (search the whole Shoper window for a control named `Yes`, or for text `Click Yes to Sync`)
3. Within 1 minute, one of:
   - **Auto Refresh** appears → click **Yes** if that button exists (if not, do nothing)
   - **Order Downloading** appears → skip Auto Refresh
   - nothing else → stop
4. If Order Downloading appears, **poll** until it is there (do not sleep a fixed time), then click **OK**. Max wait currently 5 minutes.

## Clone the repo

```powershell
git clone https://github.com/yash-kalwani/shoper-sync.git
cd shoper-sync
```

If Git is not installed:

```powershell
winget install -e --id Git.Git
```

Then close PowerShell, open a new one, and run the clone command.

Without Git, download the zip instead:

```powershell
Invoke-WebRequest -Uri "https://github.com/yash-kalwani/shoper-sync/archive/refs/heads/main.zip" -OutFile "$env:USERPROFILE\Desktop\shoper-sync.zip"
Expand-Archive "$env:USERPROFILE\Desktop\shoper-sync.zip" -DestinationPath "$env:USERPROFILE\Desktop" -Force
cd "$env:USERPROFILE\Desktop\shoper-sync-main"
```

## Run the Python script

Shoper must already be on the Order Scanning screen. Run PowerShell as administrator if Shoper is running as administrator.

```powershell
py -m pip install -r requirements.txt
py shoper_sync.py
```

Later updates:

```powershell
cd shoper-sync
git pull
py shoper_sync.py
```

Repo: https://github.com/yash-kalwani/shoper-sync
