# Session menu and Xbox 360 gamepad

## App-level pause panel

A medium-size gear control sits at the top-right of the gameplay surface by default. Its saved preference can move it to the top-left. Tapping it calls the native pause bridge and covers the game with an app-owned panel. This is not PES's own in-match pause UI. Android Back dismisses the panel and resumes the runtime.

The panel has four sections:

- **Home:** Resume Match, Main Menu, Exit Game, quick Settings, Xbox 360 controls, Save Manager, Driver Manager, Controller Mapping, Game Details and Performance Report.
- **Settings:** session-level staged switches, links to the full Graphics, Controls, Advanced and Files screens, plus Save & Restart.
- **Xbox 360:** button legends, touch controls, physical gamepad input, vibration, START-to-pause and connected-device names.
- **Details:** selected game folder, Android/device information, button mode and native renderer/engine report.

## Controller-first UI

The in-game session panel uses a matte-black surface, white primary text, restrained gray descriptions and a narrow red focus/selection accent. It avoids cards, gradients, dashboards and decorative AI-style elements. Tabs and actions are focusable with the D-pad; focused controls receive a subtle scale/focus outline. Page changes use a short fade/vertical transition. Controller A activates the focused item, B returns to Home or resumes from Home, and the bottom legend explains navigation. The activity passes only A/B and D-pad key events to the visible panel; other gamepad buttons and joystick motion remain blocked from the paused game.

AndroidX Leanback at revision `dce37ca3c0623bc46c6306f9a1a2109b3c69722c` is used as a design reference for directional focus behavior only. Its source and binaries are not copied, and the app does not add a Leanback runtime dependency. See [third_party/README.md](../third_party/README.md).

## Main Menu and Exit Game

Main Menu returns to the existing launcher and explicitly suppresses its automatic game launch for that return. Exit Game ends the task rather than leaving the launcher activity visible.

## Why Save Manager stops the run

The save files are mutable runtime state. Importing a backup over them while the game process is running could race with the runtime's own writes. Save Manager therefore hands off to the launcher, waits for the separate game process to disappear, and only then opens the existing Settings → Files page. The player's automatic backups remain available through the current SaveBackup implementation.

## Settings handoff across Android processes

The launcher/settings activities and the game activity run in different Android processes. Ordinary in-memory SharedPreferences caches are not treated as a live cross-process API. Settings, Driver Manager and Controls Editor return a typed preference Bundle to the game activity. The game process imports that snapshot while it remains paused.

Save & Restart writes the session draft, packages a complete preference snapshot into the launcher intent, ends the game process and asks the existing launcher restart flow to start a new run. Main Menu and Save Manager also pass the snapshot so edits are not lost when returning to the main app.

## Xbox 360 touch and physical controllers

The existing touch overlay already uses the native gamepad state model and draws the Xbox-style jewel face buttons, triggers, bumpers and sticks. New installs now default to Xbox A/B/X/Y legends; an existing saved PlayStation choice is respected and remains selectable. The standard Android gamepad/joystick bridge continues to map buttons, d-pad, sticks and triggers.

The optional START-to-pause switch routes a physical controller's START event to the app-level panel instead of forwarding it to the guest. When the panel is visible, pad input is held back from the game. This depends on Android recognizing the accessory as a gamepad/joystick; no universal compatibility claim is made for every Bluetooth or USB controller.

## Verification boundary

The integration workflow compiles Kotlin/resources against the pinned source. A green compile does not prove the pause/resume lifecycle, task routing, controller hardware mapping, save import, renderer pause behavior or physical-device usability. Those require the checks in docs/TESTING.md.
