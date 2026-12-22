# PES 2017 matchday UI

## Visual direction

The launcher uses a football-game matchday presentation rather than a generic utility dashboard:

- Deep stadium navy and charcoal for the base.
- Pitch green as an environmental accent, with broadcast red for the selected action.
- Warm gold for selected-entry trim and matchday details.
- Condensed, italic, all-caps sports typography.
- Original vector artwork: floodlights, stands, pitch markings, a generic player silhouette and a match ball. No official PES logo, player likeness, or extracted game artwork is included.
- Layered stadium backdrop, menu framing, info panel, matchday heading, compact ARM64/Vulkan/optical-flow capability tags and broadcast-style footer strip.
- Settings uses a restrained red/gold broadcast divider rather than a full dark-theme overhaul; the original compact utility layout remains intact.
- No glassmorphism, chatbot motifs, AI labels, or oversized gradient cards.

## In-game session panel

The gameplay surface has a medium-size gear button at the upper-right by default, with a saved option to move it to the upper-left. Its click handler pauses the native runtime directly, then displays an app-owned panel with Home, Settings, Xbox 360 and Details sections. This is separate from the game's own in-match pause UI.

The panel uses the same navy/charcoal base and restrained broadcast red/gold outlines as the launcher. It must remain readable over a dimmed game surface, keep a visible Resume action and avoid obscuring its settings/actions in landscape. The panel is not a new launcher or an independent game activity.

## Xbox 360 controller

The existing touch overlay renders a classic Xbox-style face-button cluster, bumpers, triggers and sticks. New installs default to the Xbox A/B/X/Y legends; users may still choose the PlayStation legend. The physical Android gamepad bridge stays the source of actual controller events. The app panel may optionally intercept the physical START button to pause the app session.

## Orientation and layouts

All app activities, including the launcher, settings, file browser, installer, driver manager, patch manager and gameplay screen, are forced to landscape. The active launcher uses the landscape layout with the command menu on the left and stadium/matchday presentation on the right. A portrait resource fallback remains in source but cannot be selected by the app's activity orientation policy.

The launcher preserves the view IDs consumed by the upstream activity: play, select_folder, install, settings, driver, log, entry_updates, entry_quit, direct_launch_switch, version_tag, detail_title, detail_text, status, and footer.

## Integration

The source app is provided by the pinned vendor/pes2017-recomp submodule. The build workflow checks out both source submodules, applies all resources, runs the fail-closed source integration script and compiles the launcher and FusionHUD dependency. The integration script adds the optional patch manager, session panel, Xbox 360 touch defaults, settings handoff and landscape policy without committing changes into the upstream repository.

For local development, initialize submodules and run ./tools/apply-ui-overlay.sh. It refuses to apply when expected upstream IDs, strings, styles or pinned commits have changed.

## Verification status

The workflow result is the gate for Android/Kotlin/resource compilation. It does not imply native runtime compilation, signed APK packaging, on-device rendering or gameplay validation.
