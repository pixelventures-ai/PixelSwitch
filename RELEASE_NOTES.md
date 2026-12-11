## PixelSwitch 2.6

### New

- **Use accounts with a 5-hour limit first.** Ultra accounts have no 5-hour limit, so until now auto-switch kept you on an Ultra account until its week ran out, while your Pro accounts' 5-hour limits reset unused. Turn this on in **Settings → General → Auto-switch** and PixelSwitch moves you off the Ultra account to an account that has a 5-hour limit (Pro, Max 5x) as soon as that account has room again, usually right after its 5-hour limit resets. Whenever it leaves any account, it now tries those accounts before an Ultra one.
- **Only if its 5-hour use is at most…** (50% unless you change it): PixelSwitch won't move you to an account that is already past this much of its 5 hours. It leaves that account to reset first and uses an Ultra account meanwhile.
- The account it moves you to is always under its own limits, so it never moves you straight back. It's off until you turn it on, so nothing changes for you until then.
- From the command line or MCP: `pixelswitch settings set autoSwitch.sessionFirst on` and `pixelswitch settings set autoSwitch.sessionFirstMaxUse 70`.

### Linux

The Linux version gets the same setting, in its Settings window and on the command line. It updates itself from these releases (each update is checked against PixelSwitch's signing key before it is installed).

For Ubuntu 24.04 or 26.04 with GNOME (Python 3.12 or later), install in one line:

```
curl -fsSL https://github.com/BespokeWoodcraftStudio/PixelSwitch/releases/latest/download/install-linux.sh | bash
```

Or check the installer first:

```
curl -fsSLO https://github.com/BespokeWoodcraftStudio/PixelSwitch/releases/download/v2.6/install-linux.sh
sha256sum install-linux.sh   # must print 31bdbeeb70388cf40da5797b881455ef0f7c1489e66ebbb4e07c5b9de03247a0
bash install-linux.sh
```

Your accounts, settings and saved logins carry over as they are.

**Full Changelog**: https://github.com/BespokeWoodcraftStudio/PixelSwitch/compare/v2.5...v2.6
