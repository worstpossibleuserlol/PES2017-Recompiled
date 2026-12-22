# Saved graphics profiles

Quick Graphics provides six local profile slots. Each profile stores the current scene scale, render scale, MSAA, FSR, FPS limit, thermal/load scaling, crowd, low-memory option and device preset label.

## Use

- **Save** stores the values currently shown in the Quick Graphics dialog under a name.
- Saving an existing name replaces that profile (name matching is case-insensitive).
- **Load** places a saved profile into the dialog controls. It does not change the running game until **Apply & restart** is pressed.
- **Delete** removes the selected saved profile after confirmation.

Names are limited to 32 characters. Profiles are stored in the app's private SharedPreferences, not in the game folder, patch archive or cloud storage. Removing app data or uninstalling the app removes them. Six slots keep the library small and predictable.

The stored numeric settings are clamped to the supported ranges when read: scene scale 50–100%, render scale 1–3, and FPS limit 30–60 in 5 FPS increments. These profiles store Android app settings only; they do not modify the game executable or assets.
