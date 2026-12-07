# Shoper Sync

Small Windows automation for Shoper 9 **Order Allocation / Order Scanning**.

## What it does

1. Click **Sync**
2. Click **Yes** on the "Click Yes to Sync??" prompt
3. If **Auto Refresh** appears, click **Yes**
4. If **Order Downloading** appears, wait for it (poll, do not sleep blindly) and click **OK**
5. If nothing else appears within 1 minute, stop

## On the Shoper PC (Windows)

```powershell
git clone https://github.com/yash-kalwani/shoper-sync.git
cd shoper-sync
py -m pip install -r requirements.txt
```

Open Shoper on the Order Scanning screen, then:

```powershell
py shoper_sync.py
```

To get the latest script later:

```powershell
cd shoper-sync
git pull
py shoper_sync.py
```
