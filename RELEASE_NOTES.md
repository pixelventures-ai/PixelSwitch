## PixelSwitch 2.7

### Fixed

- **Every account can have a priority number.** In Settings → Accounts, the Priority menu stopped at P9, so a tenth account couldn't be given a number from the menu. It now offers a number for each of your accounts.

### Changed

- **"Only if its 5-hour use is at most" is a slider**, like the Session and Weekly defaults above it, with the percentage shown at the right. It sits under **Use accounts with a 5-hour limit first** in Settings → General → Auto-switch.

### Linux

The Linux version gets the same Priority fix. It updates itself from these releases (each update is checked against PixelSwitch's signing key before it is installed).

For Ubuntu 24.04 or 26.04 with GNOME (Python 3.12 or later), install in one line:

```
curl -fsSL https://github.com/BespokeWoodcraftStudio/PixelSwitch/releases/latest/download/install-linux.sh | bash
```

Or check the installer first:

```
curl -fsSLO https://github.com/BespokeWoodcraftStudio/PixelSwitch/releases/download/v2.7/install-linux.sh
sha256sum install-linux.sh   # must print 31bdbeeb70388cf40da5797b881455ef0f7c1489e66ebbb4e07c5b9de03247a0
bash install-linux.sh
```

Your accounts, settings and saved logins carry over as they are.

**Full Changelog**: https://github.com/BespokeWoodcraftStudio/PixelSwitch/compare/v2.6...v2.7
