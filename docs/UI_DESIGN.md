# PES 2017 matchday UI

## Visual direction

The launcher uses a football-game matchday presentation rather than a generic utility dashboard:

- Deep stadium navy and charcoal for the base.
- Pitch green as an environmental accent, with broadcast red for the selected action.
- Warm gold for the menu cursor and selected-entry trim.
- Condensed, italic, all-caps menu typography.
- Original vector artwork: floodlights, stands, pitch markings, a generic player silhouette and a match ball. No official PES logo, player likeness, or extracted game artwork is included.
- Compact, bordered panels and a broadcast-style information strip; no glassmorphism, chatbot motifs, AI labels, or oversized gradient cards.

## Screen layouts

- Landscape places the command menu on the left and the illustrated stadium/matchday information area on the right.
- Portrait stacks the same controls in a scrollable, thumb-friendly column and keeps the live build/status ticker fixed at the bottom.
- Both layouts preserve the view IDs consumed by the upstream launcher: play, select_folder, install, settings, driver, log, entry_updates, entry_quit, direct_launch_switch, version_tag, detail_title, detail_text, status, and footer.

The overlay changes presentation only. Existing click handlers, game install flow, driver screen, settings screen, runtime loading, and status updates remain in the upstream Kotlin implementation.

## Source and application

The upstream implementation is pinned as the vendor/pes2017-recomp Git submodule at commit 8dd109b38f875774275e259550d066cefd618da0. It remains an external upstream source dependency; this repository does not copy its native/game runtime or redistribute game data.

Clone with submodules and apply the resource overlay:

    git clone --recurse-submodules https://github.com/worstpossibleuserlol/PES2017-Recompiled.git
    cd PES2017-Recompiled
    ./tools/apply-ui-overlay.sh

To reapply after updating or reinitializing the submodule, run the script again. It overwrites only matching Android resources under android/app/src/main/res.

## Verification status

The layouts and drawables are source-level UI changes. They have not yet been compiled with Android Gradle, rendered on a device, or checked in a built APK. A clean native build and device run are still required. The game executable and copyrighted game data are not included.
