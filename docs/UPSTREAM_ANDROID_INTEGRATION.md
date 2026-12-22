# Upstream Android integration

The repository pins both the PES runtime and the FusionHUD library as Git submodules. The build workflow applies the matchday resource overlay, then patches the checked-out PES app workspace to:

- include the pinned FusionHUD Android library module and dependency;
- add optional FusionHUD settings and an in-game overlay;
- persist overlay size, lock and position;
- add a guarded data-only patch-pack installer with backup/restore;
- force all app activities to landscape.

These source edits are generated only in the CI/local working checkout of the upstream submodule. The upstream repository is not modified, and the native runtime/game data are not copied into this repository.

The app workflow compiles Android resources and Kotlin. It does not by itself compile the native game runtime, create a signed APK, or establish device compatibility.
