## PixelSwitch 2.5

### Fixed

- **"Signing in on another device?" works again.** In the Sign in to Claude window, the other-device link never showed up, so **Copy link** stayed greyed out, there was no way to paste a code, and the window sat at "Waiting for you to sign in in a browser…". The cause: Claude Code 2.1.337 changed how it prints that link (it now puts it on the next line, in a shorter form), and PixelSwitch was still looking for the old one. PixelSwitch now reads both the new and the old form, so Copy link and the code box come back whichever Claude Code you have.
- The other link in that window, for signing in with a browser on this Mac, was never affected.

### Linux

The Linux version gets the same sign-in fix. It updates itself from these releases (each update is checked against PixelSwitch's signing key before it is installed).

For Ubuntu 24.04 or 26.04 with GNOME (Python 3.12 or later), install in one line:

```
curl -fsSL https://github.com/BespokeWoodcraftStudio/PixelSwitch/releases/latest/download/install-linux.sh | bash
```

Or check the installer first:

```
curl -fsSLO https://github.com/BespokeWoodcraftStudio/PixelSwitch/releases/download/v2.5/install-linux.sh
sha256sum install-linux.sh   # must print 31bdbeeb70388cf40da5797b881455ef0f7c1489e66ebbb4e07c5b9de03247a0
bash install-linux.sh
```

Your accounts, settings and saved logins carry over as they are.

**Full Changelog**: https://github.com/BespokeWoodcraftStudio/PixelSwitch/compare/v2.4...v2.5
