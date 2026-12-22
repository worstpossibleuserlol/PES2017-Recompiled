# Upstream Android integration

The repository pins both the PES runtime and the FusionHUD library as Git submodules. The build workflow applies the matchday resource overlay, then patches the checked-out PES app workspace to:

- include the pinned FusionHUD Android library module and dependency;
- add optional FusionHUD settings and an in-game overlay;
- persist overlay size, lock and position;
- add a guarded data-only patch-pack installer with backup/restore;
- add an app-owned pause/session panel with separate Resume, Main Menu and Exit Game actions;
- route full settings, driver management and controller editing through a typed preference snapshot handoff between the launcher's process and the game process;
- add an Xbox 360-default touch control legend, physical controller details and optional START-to-app-pause behavior;
- route Save Manager through the launcher and wait for the game process to stop before save import/restore;
- force all app activities to landscape.

These source edits are generated only in the CI/local working checkout of the upstream submodule. The upstream repository is not modified, and the native runtime/game data are not copied into this repository.

The app workflow compiles Android resources and Kotlin. It does not by itself compile the native game runtime, create a signed APK, validate the separate-process pause/resume lifecycle, or establish device compatibility. Physical controller mapping, save import and native renderer pausing still require device testing.
