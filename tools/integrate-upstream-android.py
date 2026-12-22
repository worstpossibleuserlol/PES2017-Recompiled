#!/usr/bin/env python3
"""Apply the repository-owned Android feature layer to its pinned upstream checkout.

This is deliberately fail-closed: every source edit checks the upstream anchor
and expected cardinality so a future upstream change cannot silently drop a UI
handler or patch the wrong code.
"""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path

PES_REVISION = "8dd109b38f875774275e259550d066cefd618da0"
FUSION_REVISION = "0d05bb950e0ef6fd47308c382bd3d22b5c180a88"


def fail(message: str) -> None:
    raise SystemExit(f"error: {message}")


def replace_once(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    if new in text:
        return
    count = text.count(old)
    if count != 1:
        fail(f"{label}: expected one source anchor in {path}, found {count}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def replace_all(path: Path, old: str, new: str, minimum: int, label: str) -> int:
    text = path.read_text(encoding="utf-8")
    count = text.count(old)
    if count == 0 and new in text:
        return 0
    if count < minimum:
        fail(f"{label}: expected at least {minimum} source anchors in {path}, found {count}")
    path.write_text(text.replace(old, new), encoding="utf-8")
    return count


def verify_revision(directory: Path, expected: str, label: str) -> None:
    try:
        actual = subprocess.check_output(
            ["git", "-C", str(directory), "rev-parse", "HEAD"],
            text=True,
            stderr=subprocess.STDOUT,
        ).strip()
    except (OSError, subprocess.CalledProcessError) as exc:
        fail(f"cannot inspect pinned {label} submodule revision: {exc}")
    if actual != expected:
        fail(f"{label} submodule revision mismatch: expected {expected}, got {actual}")


def patch_manifest(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    activity_pattern = re.compile(r"<activity\b[^>]*>")
    matches = list(activity_pattern.finditer(text))
    if not matches:
        fail("Android manifest contains no activity declarations")

    rewritten = []
    cursor = 0
    changed = 0
    for match in matches:
        rewritten.append(text[cursor:match.start()])
        tag = match.group(0)
        orientation = re.search(r'android:screenOrientation="[^"]+"', tag)
        if orientation:
            if orientation.group(0) != 'android:screenOrientation="landscape"':
                tag = tag[:orientation.start()] + 'android:screenOrientation="landscape"' + tag[orientation.end():]
                changed += 1
        else:
            # The pinned manifest currently declares an orientation for every activity.
            fail(f"activity is missing an orientation attribute: {tag[:160]}")
        rewritten.append(tag)
        cursor = match.end()
    rewritten.append(text[cursor:])
    result = "".join(rewritten)
    if 'android:name=".PatchManagerActivity"' not in result:
        anchor = '        <activity\n            android:name=".FileBrowserActivity"'
        addition = '''        <activity
            android:name=".PatchManagerActivity"
            android:exported="false"
            android:parentActivityName=".SettingsActivity"
            android:screenOrientation="landscape"
            android:configChanges="orientation|screenSize|screenLayout|keyboardHidden|uiMode|density"
            tools:ignore="DiscouragedApi,LockedOrientationActivity" />

'''
        if result.count(anchor) != 1:
            fail("could not find FileBrowserActivity anchor to register PatchManagerActivity")
        result = result.replace(anchor, addition + anchor, 1)
    path.write_text(result, encoding="utf-8")
    if len(matches) < 8:
        fail(f"expected all app screens in the manifest; only found {len(matches)} activities")


def main() -> None:
    if len(sys.argv) != 2:
        fail("usage: integrate-upstream-android.py <pinned-pes-repo-path>")
    root = Path(__file__).resolve().parent.parent
    upstream = Path(sys.argv[1]).resolve()
    fusion = root / "vendor" / "fusionhud"
    verify_revision(upstream, PES_REVISION, "PES runtime")
    verify_revision(fusion, FUSION_REVISION, "FusionHUD")

    android = upstream / "android"
    app = android / "app"
    source = app / "src" / "main" / "java" / "com" / "pes2017" / "recomp"
    res = app / "src" / "main" / "res"
    if not source.is_dir() or not res.is_dir():
        fail("pinned upstream Android source tree is incomplete")

    # Add the pinned FusionHUD Android library as a sibling Gradle module.
    settings = android / "settings.gradle.kts"
    replace_once(
        settings,
        'include(":app")',
        'include(":app", ":fusionhud")\nproject(":fusionhud").projectDir = file("../../fusionhud/fusionhud")',
        "FusionHUD Gradle module",
    )
    root_gradle = android / "build.gradle.kts"
    replace_once(
        root_gradle,
        '    id("com.android.application") version "8.7.3" apply false',
        '    id("com.android.application") version "8.7.3" apply false\n'
        '    id("com.android.library") version "8.7.3" apply false',
        "Android library Gradle plugin",
    )
    app_gradle = app / "build.gradle.kts"
    replace_once(
        app_gradle,
        '    implementation("androidx.documentfile:documentfile:1.0.1")',
        '    implementation("androidx.documentfile:documentfile:1.0.1")\n'
        '    implementation(project(":fusionhud"))',
        "FusionHUD app dependency",
    )

    # Keep every screen, including Settings, file browser and patch manager, in landscape.
    patch_manifest(app / "src" / "main" / "AndroidManifest.xml")

    # The shared preferences are backward-compatible: FusionHUD is opt-in and uses safe defaults.
    prefs = source / "Prefs.kt"
    replace_once(
        prefs,
        '        set(value) = store.edit().putInt(KEY_HUD_LEVEL, value.coerceIn(HUD_OFF, HUD_COMPLETE)).apply()',
        '''        set(value) = store.edit().putInt(KEY_HUD_LEVEL, value.coerceIn(HUD_OFF, HUD_COMPLETE)).apply()

    /** Optional FusionHUD overlay; off by default so the existing lightweight HUD remains unchanged. */
    var fusionHudEnabled: Boolean
        get() = store.getBoolean(KEY_FUSION_HUD, false)
        set(value) = store.edit().putBoolean(KEY_FUSION_HUD, value).apply()

    /** The selected FusionHUD visual layout (Full, Tiles, Pill, Minimal, Mega or Bar). */
    var fusionHudSize: String
        get() = store.getString(KEY_FUSION_HUD_SIZE, "full")?.takeIf {
            it in setOf("full", "tiles", "pill", "minimal", "mega", "bar")
        } ?: "full"
        set(value) = store.edit().putString(
            KEY_FUSION_HUD_SIZE,
            value.takeIf { it in setOf("full", "tiles", "pill", "minimal", "mega", "bar") } ?: "full"
        ).apply()

    var fusionHudLocked: Boolean
        get() = store.getBoolean(KEY_FUSION_HUD_LOCKED, false)
        set(value) = store.edit().putBoolean(KEY_FUSION_HUD_LOCKED, value).apply()

    /** Persisted in dp so the overlay returns to the same place across device density changes. */
    var fusionHudXdp: Float
        get() = store.getFloat(KEY_FUSION_HUD_X, 12f).coerceIn(0f, 10000f)
        set(value) = store.edit().putFloat(KEY_FUSION_HUD_X, value.coerceIn(0f, 10000f)).apply()

    var fusionHudYdp: Float
        get() = store.getFloat(KEY_FUSION_HUD_Y, 12f).coerceIn(0f, 10000f)
        set(value) = store.edit().putFloat(KEY_FUSION_HUD_Y, value.coerceIn(0f, 10000f)).apply()''',
        "FusionHUD preferences",
    )
    replace_once(
        prefs,
        '        private const val KEY_HUD_LEVEL = "hudLevel"',
        '        private const val KEY_HUD_LEVEL = "hudLevel"\n'
        '        private const val KEY_FUSION_HUD = "fusionHudEnabled"\n'
        '        private const val KEY_FUSION_HUD_SIZE = "fusionHudSize"\n'
        '        private const val KEY_FUSION_HUD_LOCKED = "fusionHudLocked"\n'
        '        private const val KEY_FUSION_HUD_X = "fusionHudXdp"\n'
        '        private const val KEY_FUSION_HUD_Y = "fusionHudYdp"',
        "FusionHUD preference keys",
    )

    # Add the six library layouts to Performance settings. The library's view can also cycle sizes in-game.
    settings_activity = source / "SettingsActivity.kt"
    settings_text = settings_activity.read_text(encoding="utf-8")
    imports_anchor = "import android.widget.Button\nimport android.widget.SeekBar\nimport android.widget.TextView"
    imports_new = (
        "import android.widget.AdapterView\nimport android.widget.ArrayAdapter\n"
        "import android.widget.Button\nimport android.widget.SeekBar\n"
        "import android.widget.Spinner\nimport android.widget.TextView"
    )
    replace_once(settings_activity, imports_anchor, imports_new, "FusionHUD settings imports")
    settings_anchor = (
        '        hudLevel.setOnCheckedChangeListener { _, id -> hudLevel = hudChoices.indexOf(id).coerceAtLeast(0) }'
    )
    # Use the exact current statement from the upstream source (prefs.hudLevel).
    settings_anchor = (
        '        hudLevel.setOnCheckedChangeListener { _, id -> prefs.hudLevel = hudChoices.indexOf(id).coerceAtLeast(0) }'
    )
    settings_block = '''        hudLevel.setOnCheckedChangeListener { _, id -> prefs.hudLevel = hudChoices.indexOf(id).coerceAtLeast(0) }

        val fusionHudModes = listOf("full", "tiles", "pill", "minimal", "mega", "bar")
        val fusionHudSize: Spinner = findViewById(R.id.fusion_hud_size)
        fusionHudSize.adapter = ArrayAdapter.createFromResource(
            this, R.array.fusion_hud_sizes, android.R.layout.simple_spinner_item,
        ).also { it.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item) }
        fusionHudSize.setSelection(fusionHudModes.indexOf(prefs.fusionHudSize).coerceAtLeast(0))
        fusionHudSize.isEnabled = prefs.fusionHudEnabled
        fusionHudSize.onItemSelectedListener = object : AdapterView.OnItemSelectedListener {
            override fun onItemSelected(parent: AdapterView<*>?, view: android.view.View?, position: Int, id: Long) {
                fusionHudModes.getOrNull(position)?.let { prefs.fusionHudSize = it }
            }
            override fun onNothingSelected(parent: AdapterView<*>?) = Unit
        }
        val fusionHudSwitch: SwitchCompat = findViewById(R.id.fusion_hud)
        fusionHudSwitch.isChecked = prefs.fusionHudEnabled
        fusionHudSize.isEnabled = prefs.fusionHudEnabled
        fusionHudSwitch.setOnCheckedChangeListener { _, enabled ->
            prefs.fusionHudEnabled = enabled
            fusionHudSize.isEnabled = enabled
        }'''
    replace_once(settings_activity, settings_anchor, settings_block, "FusionHUD settings wiring")
    replace_once(
        settings_activity,
        '''        findViewById<Button>(R.id.manage_captures).setOnClickListener {
            startActivity(Intent(this, CapturesActivity::class.java))
        }''',
        '''        findViewById<Button>(R.id.manage_captures).setOnClickListener {
            startActivity(Intent(this, CapturesActivity::class.java))
        }
        findViewById<Button>(R.id.manage_patches).setOnClickListener {
            startActivity(Intent(this, PatchManagerActivity::class.java))
        }''',
        "Patch Manager settings entry",
    )

    # Add the data-patch manager action to the existing Files/Storage group.
    settings_layout = res / "layout" / "activity_settings.xml"
    replace_once(
        settings_layout,
        '''                    <Button
                        android:id="@+id/manage_captures"
                        android:layout_width="match_parent"
                        android:layout_height="wrap_content"
                        android:layout_marginTop="6dp"
                        android:text="@string/captures_open" />''',
        '''                    <Button
                        android:id="@+id/manage_captures"
                        android:layout_width="match_parent"
                        android:layout_height="wrap_content"
                        android:layout_marginTop="6dp"
                        android:text="@string/captures_open" />

                    <Button
                        android:id="@+id/manage_patches"
                        android:layout_width="match_parent"
                        android:layout_height="wrap_content"
                        android:layout_marginTop="6dp"
                        android:text="@string/manage_patches" />''',
        "Patch Manager button",
    )


    replace_once(
        settings_layout,
        '                        android:text="@string/manage_patches" />',
        '''                        android:text="@string/manage_patches" />

                    <TextView
                        style="@style/SettingLabel"
                        android:layout_width="match_parent"
                        android:layout_height="wrap_content"
                        android:text="@string/section_open_source" />

                    <TextView
                        style="@style/SettingHint"
                        android:layout_width="match_parent"
                        android:layout_height="wrap_content"
                        android:autoLink="web"
                        android:text="@string/third_party_credits" />''',
        "in-app third-party credits",
    )

    # Add a restrained broadcast accent to Settings and explain live frame generation.
    settings_layout = res / "layout" / "activity_settings.xml"
    replace_once(
        settings_layout,
        '    <include layout="@layout/view_back_bar" />',
        '''    <include layout="@layout/view_back_bar" />

    <LinearLayout
        android:layout_width="match_parent"
        android:layout_height="3dp"
        android:orientation="horizontal"
        android:background="@color/pes_line">
        <View
            android:layout_width="0dp"
            android:layout_height="match_parent"
            android:layout_weight="1"
            android:background="@color/pes_red" />
        <View
            android:layout_width="44dp"
            android:layout_height="match_parent"
            android:background="@color/pes_gold" />
    </LinearLayout>''',
        "settings broadcast accent",
    )
    replace_once(
        settings_layout,
        '                        android:text="@string/frame_gen_hint" />',
        '''                        android:text="@string/frame_gen_hint" />

                    <TextView
                        style="@style/SettingHint"
                        android:layout_width="match_parent"
                        android:layout_height="wrap_content"
                        android:text="@string/framegen_live_hint" />''',
        "live frame-generation hint",
    )

    # Add FusionHUD's toggle and layout picker next to the existing lightweight HUD levels.
    fusion_hud_anchor = '''                </LinearLayout>

                <TextView
                    style="@style/SectionHeading"
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:text="@string/section_frame_rate" />'''
    fusion_hud_layout = '''                </LinearLayout>

                <TextView
                    style="@style/SectionHeading"
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:text="@string/section_fusion_hud" />

                <LinearLayout style="@style/SettingGroup">

                    <androidx.appcompat.widget.SwitchCompat
                        android:id="@+id/fusion_hud"
                        style="@style/SettingSwitch"
                        android:layout_width="match_parent"
                        android:layout_height="wrap_content"
                        android:text="@string/fusion_hud" />

                    <TextView
                        style="@style/SettingHint"
                        android:layout_width="match_parent"
                        android:layout_height="wrap_content"
                        android:text="@string/fusion_hud_hint" />

                    <TextView
                        style="@style/SettingLabel"
                        android:layout_width="match_parent"
                        android:layout_height="wrap_content"
                        android:text="@string/fusion_hud_size_label" />

                    <Spinner
                        android:id="@+id/fusion_hud_size"
                        android:layout_width="match_parent"
                        android:layout_height="wrap_content"
                        android:spinnerMode="dropdown" />

                    <TextView
                        style="@style/SettingHint"
                        android:layout_width="match_parent"
                        android:layout_height="wrap_content"
                        android:autoLink="web"
                        android:text="@string/fusion_hud_credit" />

                </LinearLayout>

                <TextView
                    style="@style/SectionHeading"
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:text="@string/section_frame_rate" />'''
    replace_once(
        settings_layout,
        fusion_hud_anchor,
        fusion_hud_layout,
        "FusionHUD settings layout",
    )

    # SettingsActivity already uses the same view_back_bar and landscape style.
    # Add the new screen to the manifest after its source file is copied.
    manifest = app / "src" / "main" / "AndroidManifest.xml"
    manifest_text = manifest.read_text(encoding="utf-8")
    if 'android:name=".PatchManagerActivity"' not in manifest_text:
        anchor = '''        <activity
            android:name=".FileBrowserActivity"'''
        addition = '''        <activity
            android:name=".PatchManagerActivity"
            android:exported="false"
            android:parentActivityName=".SettingsActivity"
            android:screenOrientation="landscape"
            android:configChanges="orientation|screenSize|screenLayout|keyboardHidden|uiMode|density"
            tools:ignore="DiscouragedApi,LockedOrientationActivity" />

'''
        replace_once(manifest, anchor, addition + anchor, "Patch Manager manifest activity")

    # GameActivity: collect real native FPS samples into FusionHUD's shared counter.
    game_activity = source / "GameActivity.kt"
    framegen_control = source / "FrameGenerationControl.kt"
    game_diagnostics = source / "GameDiagnostics.kt"
    replace_once(
        game_activity,
        'import androidx.appcompat.widget.SwitchCompat\nimport androidx.core.view.WindowCompat',
        'import androidx.appcompat.widget.SwitchCompat\n'
        'import com.winlator.star.container.Container\n'
        'import com.winlator.star.core.GPUInformation\n'
        'import com.winlator.star.ui.theme.AppThemeState\n'
        'import com.winlator.star.widget.FpsCounter\n'
        'import com.winlator.star.widget.fusionhud.FusionHudView\n'
        'import androidx.core.view.WindowCompat',
        "FusionHUD game imports",
    )
    replace_once(
        game_activity,
        '    private lateinit var hudContainer: FrameLayout',
        '    private lateinit var hudContainer: FrameLayout\n'
        '    private val fusionFpsCounter = FpsCounter()\n'
        '    private var fusionHudView: FusionHudView? = null',
        "FusionHUD game fields",
    )
    replace_once(
        game_activity,
        '            if (prefs.showStats && NativeBridge.isLoaded()) {\n                NativeBridge.nativeStats(statsValues)',
        '            if ((prefs.showStats || prefs.fusionHudEnabled) && NativeBridge.isLoaded()) {\n'
        '                NativeBridge.nativeStats(statsValues)\n'
        '                if (prefs.fusionHudEnabled && statsValues[0] > 0f) fusionFpsCounter.reportRate(statsValues[0])',
        "FusionHUD native FPS feed",
    )
    replace_all(
        game_activity,
        'hudContainer.visibility = if (prefs.showStats) View.VISIBLE else View.GONE',
        'hudContainer.visibility = if (prefs.showStats && !prefs.fusionHudEnabled) View.VISIBLE else View.GONE',
        3,
        "avoid duplicate built-in HUD",
    )
    fusion_hud_block = '''        if (prefs.fusionHudEnabled) {
            val gpuName = runCatching { DeviceProfile.detect(this, prefs).specs.gpu }.getOrNull().orEmpty()
            if (gpuName.isNotBlank()) GPUInformation.setRenderer(gpuName)
            AppThemeState.setCurrentAccentArgb(0xFFD9233B.toInt())
            val hudConfig = Container.DEFAULT_FPS_COUNTER_CONFIG
                .replace("hudSize=full", "hudSize=${prefs.fusionHudSize}")
                .replace("hudLocked=0", "hudLocked=${if (prefs.fusionHudLocked) "1" else "0"}")
            val fusion = FusionHudView(this)
            fusion.setFpsCounter(fusionFpsCounter)
            fusion.setEngineLabel("PES 2017 · Native Vulkan")
            if (gpuName.isNotBlank()) fusion.setGpuModel(gpuName)
            fusion.setOnSizeCycledListener { prefs.fusionHudSize = it }
            fusion.setOnLockChangedListener { prefs.fusionHudLocked = it }
            fusion.setOnMovedListener { x, y ->
                val density = resources.displayMetrics.density
                prefs.fusionHudXdp = (x / density).coerceAtLeast(0f)
                prefs.fusionHudYdp = (y / density).coerceAtLeast(0f)
            }
            fusion.applyConfig(hudConfig)
            fusionHudView = fusion
            root.addView(
                fusion,
                FrameLayout.LayoutParams(
                    ViewGroup.LayoutParams.WRAP_CONTENT,
                    ViewGroup.LayoutParams.WRAP_CONTENT,
                    Gravity.TOP or Gravity.START,
                ),
            )
            fusion.post {
                val density = resources.displayMetrics.density
                fusion.x = prefs.fusionHudXdp * density
                fusion.y = prefs.fusionHudYdp * density
            }
        }

'''
    replace_once(
        game_activity,
        '''        // Icon only, a square of its own: a text Button keeps its minimum width.''',
        fusion_hud_block + '''        // Icon only, a square of its own: a text Button keeps its minimum width.''',
        "FusionHUD in-game overlay",
    )

    # Add persistent, named graphics profiles to the existing Quick Graphics dialog.
    quick_graphics = source / "QuickGraphics.kt"
    replace_once(
        quick_graphics,
        "import android.widget.CompoundButton\n",
        "import android.text.InputFilter\n"
        "import android.text.InputType\n"
        "import android.widget.Button\n"
        "import android.widget.CompoundButton\n"
        "import android.widget.EditText\n"
        "import android.widget.Toast\n",
        "graphics profile imports",
    )
    profile_controls = '''        column.addView(label(activity.getString(R.string.qg_profiles)))
        val profileRow = LinearLayout(activity).apply { orientation = LinearLayout.HORIZONTAL }
        fun profileButton(title: String, action: (View) -> Unit) =
            Button(activity).apply {
                text = title
                isAllCaps = false
                setOnClickListener { view -> action(view) }
            }
        val saveProfile = profileButton(activity.getString(R.string.qg_profile_save)) {
            val nameInput = EditText(activity).apply {
                hint = activity.getString(R.string.qg_profile_name_hint)
                inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_FLAG_CAP_SENTENCES
                filters = arrayOf(InputFilter.LengthFilter(GraphicsProfileStore.MAX_NAME_LENGTH))
                setSingleLine(true)
            }
            AlertDialog.Builder(activity)
                .setTitle(R.string.qg_profile_save_title)
                .setView(nameInput)
                .setNegativeButton(R.string.cancel, null)
                .setPositiveButton(R.string.qg_profile_save) { _, _ ->
                    val snapshot = GraphicsProfileStore.Snapshot(
                        v.scene, v.scale, v.msaa, v.fsr, v.fps,
                        v.heat, v.crowd, v.lowMemory, v.preset,
                    )
                    when (GraphicsProfileStore.save(activity, nameInput.text.toString(), snapshot)) {
                        GraphicsProfileStore.SaveResult.SAVED ->
                            Toast.makeText(activity, activity.getString(R.string.qg_profile_saved, nameInput.text.toString().trim()), Toast.LENGTH_SHORT).show()
                        GraphicsProfileStore.SaveResult.FULL ->
                            Toast.makeText(activity, R.string.qg_profile_full, Toast.LENGTH_LONG).show()
                        GraphicsProfileStore.SaveResult.INVALID_NAME ->
                            Toast.makeText(activity, R.string.qg_profile_invalid, Toast.LENGTH_LONG).show()
                        GraphicsProfileStore.SaveResult.STORAGE_ERROR ->
                            Toast.makeText(activity, R.string.qg_profile_storage_error, Toast.LENGTH_LONG).show()
                    }
                }
                .show()
        }
        val loadProfile = profileButton(activity.getString(R.string.qg_profile_load)) {
            val profiles = GraphicsProfileStore.list(activity)
            if (profiles.isEmpty()) {
                Toast.makeText(activity, R.string.qg_profile_empty, Toast.LENGTH_SHORT).show()
            } else {
                AlertDialog.Builder(activity)
                    .setTitle(R.string.qg_profile_load)
                    .setItems(profiles.map { it.name }.toTypedArray()) { _, which ->
                        profiles.getOrNull(which)?.let { profile ->
                            val saved = profile.snapshot
                            v.scene = saved.sceneScalePercent
                            v.scale = saved.renderScale
                            v.msaa = saved.multisampling
                            v.fsr = saved.fsr
                            v.fps = saved.fpsLimit
                            v.heat = saved.heatScale
                            v.crowd = saved.crowd
                            v.lowMemory = saved.lowMemory
                            v.preset = saved.preset
                            quiet = true
                            refresh()
                            quiet = false
                            Toast.makeText(activity, activity.getString(R.string.qg_profile_loaded, profile.name), Toast.LENGTH_LONG).show()
                        }
                    }
                    .setNegativeButton(R.string.cancel, null)
                    .show()
            }
        }
        val deleteProfile = profileButton(activity.getString(R.string.qg_profile_delete)) {
            val profiles = GraphicsProfileStore.list(activity)
            if (profiles.isEmpty()) {
                Toast.makeText(activity, R.string.qg_profile_empty, Toast.LENGTH_SHORT).show()
            } else {
                AlertDialog.Builder(activity)
                    .setTitle(R.string.qg_profile_delete)
                    .setItems(profiles.map { it.name }.toTypedArray()) { _, which ->
                        profiles.getOrNull(which)?.let { profile ->
                            AlertDialog.Builder(activity)
                                .setMessage(activity.getString(R.string.qg_profile_delete_confirm, profile.name))
                                .setNegativeButton(R.string.cancel, null)
                                .setPositiveButton(R.string.qg_profile_delete) { _, _ ->
                                    if (GraphicsProfileStore.delete(activity, profile.name)) {
                                        Toast.makeText(activity, activity.getString(R.string.qg_profile_deleted, profile.name), Toast.LENGTH_SHORT).show()
                                    }
                                }
                                .show()
                        }
                    }
                    .setNegativeButton(R.string.cancel, null)
                    .show()
            }
        }
        listOf(saveProfile, loadProfile, deleteProfile).forEach { button ->
            profileRow.addView(
                button,
                LinearLayout.LayoutParams(0, px(44), 1f).apply { marginEnd = px(4) },
            )
        }
        column.addView(profileRow)

        column.addView(scaleText); column.addView(scale)'''
    replace_once(
        quick_graphics,
        '        column.addView(scaleText); column.addView(scale)',
        profile_controls,
        "Quick Graphics profile controls",
    )

    # The pinned runtime checks externalFilesDir/framegen_off while a match is running.
    # This changes only the live request; the saved Settings switch remains the next-run default.
    replace_once(
        game_activity,
        '        NativeBridge.listener = this\n        NativeBridge.nativeInit(',
        '        FrameGenerationControl.resetForNewSession(this)\n'
        '        NativeBridge.listener = this\n'
        '        NativeBridge.nativeInit(',
        "reset stale live frame-generation override",
    )
    replace_once(
        game_activity,
        '''        labels.add(getString(R.string.qg_menu) to { _: android.content.DialogInterface ->
            QuickGraphics.show(this, prefs, onApply = { quit() }, onClose = { goFullscreen() })
        })
        labels.add(getString(R.string.hud_menu) to { _: android.content.DialogInterface -> pickHudLevel() })''',
        '''        labels.add(getString(R.string.qg_menu) to { _: android.content.DialogInterface ->
            QuickGraphics.show(this, prefs, onApply = { quit() }, onClose = { goFullscreen() })
        })
        if (prefs.frameGeneration) {
            val frameGenerationOff = FrameGenerationControl.isLiveDisabled(this)
            labels.add(getString(
                if (frameGenerationOff) R.string.framegen_live_enable else R.string.framegen_live_disable
            ) to { _: android.content.DialogInterface ->
                val enabled = frameGenerationOff
                if (FrameGenerationControl.setLiveEnabled(this, enabled)) {
                    toast(getString(if (enabled) R.string.framegen_live_enabled else R.string.framegen_live_disabled))
                } else {
                    toast(getString(R.string.framegen_live_toggle_failed))
                }
            })
        }
        labels.add(getString(R.string.diagnostics_share) to { _: android.content.DialogInterface ->
            GameDiagnostics.share(this, prefs)
        })
        labels.add(getString(R.string.hud_menu) to { _: android.content.DialogInterface -> pickHudLevel() })''',
        "pause menu live frame generation and diagnostics",
    )

    # Copy repository-owned feature sources into the pinned Android app tree.
    overlay_source = root / "upstream-overlay" / "java" / "com" / "pes2017" / "recomp"
    for name in ("PatchPackManager.kt", "PatchManagerActivity.kt", "GraphicsProfileStore.kt", "FrameGenerationControl.kt", "GameDiagnostics.kt"):
        origin = overlay_source / name
        if not origin.is_file():
            fail(f"missing feature source: {origin}")
        destination = source / name
        shutil.copy2(origin, destination)
        if destination.read_bytes() != origin.read_bytes():
            fail(f"copy verification failed for {name}")

    # Confirm the optional module and app feature wiring are all in place.
    required = [
        (settings, 'include(":app", ":fusionhud")'),
        (app_gradle, 'implementation(project(":fusionhud"))'),
        (settings_activity, 'R.id.fusion_hud'),
        (game_activity, 'FusionHudView(this)'),
        (manifest, 'android:name=".PatchManagerActivity"'),
        (quick_graphics, 'GraphicsProfileStore.SaveResult'),
        (quick_graphics, 'qg_profile_load'),
        (game_activity, 'FrameGenerationControl.resetForNewSession(this)'),
        (game_activity, 'GameDiagnostics.share(this, prefs)'),
        (framegen_control, 'framegen_off'),
        (game_diagnostics, 'nativeEngineReport()'),
    ]
    for path, token in required:
        if token not in path.read_text(encoding="utf-8"):
            fail(f"integration verification failed: {path} missing {token}")

    print("PES 2017 Android features integrated:")
    print("  - all activities locked to landscape")
    print("  - optional FusionHUD (six layouts, persisted size/lock/position)")
    print("  - user-supplied asset-only patch packs with SHA-256 checks and rollback")
    print("  - named graphics profiles, live x2 frame-generation control and shareable diagnostics")
    print("  - pinned upstream activity/runtime logic retained")


if __name__ == "__main__":
    main()
