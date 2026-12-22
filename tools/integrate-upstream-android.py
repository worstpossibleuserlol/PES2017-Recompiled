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


    # Make the touch overlay default to the Xbox 360 button legends on a new install.
    replace_once(
        prefs,
        '        get() = store.getString(KEY_BUTTON_STYLE, STYLE_PLAYSTATION) != STYLE_XBOX',
        '        get() = store.getString(KEY_BUTTON_STYLE, STYLE_XBOX) != STYLE_XBOX',
        "Xbox 360 default button legends",
    )
    replace_once(
        prefs,
        '        set(value) = store.edit().putString(KEY_BUTTON_STYLE, if (value) STYLE_PLAYSTATION else STYLE_XBOX).apply()',
        '''        set(value) = store.edit().putString(KEY_BUTTON_STYLE, if (value) STYLE_PLAYSTATION else STYLE_XBOX).apply()

    /** Put the in-game app settings button on the left; the right is the default. */
    var gameMenuOnLeft: Boolean
        get() = store.getBoolean(KEY_GAME_MENU_LEFT, false)
        set(value) = store.edit().putBoolean(KEY_GAME_MENU_LEFT, value).apply()''',
        "game menu button side preference",
    )
    replace_once(
        prefs,
        '        private const val KEY_BUTTON_STYLE = "buttonStyle"',
        '        private const val KEY_BUTTON_STYLE = "buttonStyle"\n        private const val KEY_GAME_MENU_LEFT = "gameMenuOnLeft"',
        "game menu button side preference key",
    )


    replace_once(
        prefs,
        'import android.content.Context',
        'import android.content.Context\nimport android.os.Bundle',
        "cross-process preference snapshot import",
    )
    replace_once(
        prefs,
        '        set(value) = store.edit().putBoolean(KEY_GAME_MENU_LEFT, value).apply()',
        '''        set(value) = store.edit().putBoolean(KEY_GAME_MENU_LEFT, value).apply()

    /** Opens the app-level pause panel when START is pressed on a physical gamepad. */
    var gamepadPauseEnabled: Boolean
        get() = store.getBoolean(KEY_GAMEPAD_PAUSE, true)
        set(value) = store.edit().putBoolean(KEY_GAMEPAD_PAUSE, value).apply()''',
        "gamepad START pause preference",
    )
    replace_once(
        prefs,
        '        private const val KEY_GAME_MENU_LEFT = "gameMenuOnLeft"',
        '        private const val KEY_GAME_MENU_LEFT = "gameMenuOnLeft"\n        private const val KEY_GAMEPAD_PAUSE = "gamepadPauseEnabled"\n        const val EXTRA_ACTIVITY_SNAPSHOT = "pes17.activity_snapshot"',
        "gamepad pause and snapshot preference keys",
    )
    replace_once(
        prefs,
        '    companion object {',
        '''    /** Export exact preferences to another Android process through an Intent Bundle. */
    fun exportSnapshot(): Bundle {
        val bundle = Bundle()
        store.all.forEach { (key, value) ->
            when (value) {
                is String -> bundle.putString(key, value)
                is Boolean -> bundle.putBoolean(key, value)
                is Int -> bundle.putInt(key, value)
                is Long -> bundle.putLong(key, value)
                is Float -> bundle.putFloat(key, value)
                is Set<*> -> bundle.putStringArrayList(key, ArrayList(value.filterIsInstance<String>()))
            }
        }
        return bundle
    }

    /** Refresh this process's SharedPreferences cache from an in-app handoff. */
    fun importSnapshot(bundle: Bundle) {
        val editor = store.edit().clear()
        bundle.keySet().forEach { key ->
            when (val value = bundle.get(key)) {
                is String -> editor.putString(key, value)
                is Boolean -> editor.putBoolean(key, value)
                is Int -> editor.putInt(key, value)
                is Long -> editor.putLong(key, value)
                is Float -> editor.putFloat(key, value)
                is ArrayList<*> -> editor.putStringSet(key, value.filterIsInstance<String>().toSet())
            }
        }
        editor.apply()
    }

    companion object {''',
        "cross-process preference snapshot methods",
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


    # The launcher stays underneath a game run. These return intents keep auto-launch
    # from immediately reopening the game when the player explicitly asks for Main Menu
    # or asks for the save manager (which must run after the game process has stopped).
    main_activity = source / "MainActivity.kt"
    replace_once(
        main_activity,
        '    private var hasAutoLaunched = false',
        '    private var hasAutoLaunched = false\n    private var pendingSettingsTab: Int? = null',
        "launcher return state",
    )
    replace_once(
        main_activity,
        '        prefs = Prefs(this)\n        relaunchRequested = QuickGraphics.takeRelaunch(intent, prefs)',
        '''        prefs = Prefs(this)
        hasAutoLaunched = intent.getBooleanExtra(EXTRA_RETURN_TO_MENU, false)
        intent.removeExtra(EXTRA_RETURN_TO_MENU)
        pendingSettingsTab = intent.getIntExtra(EXTRA_OPEN_SETTINGS_TAB, -1).takeIf {
            it in SettingsActivity.TAB_GRAPHICS..SettingsActivity.TAB_FILES
        }
        if (pendingSettingsTab != null) hasAutoLaunched = true
        relaunchRequested = QuickGraphics.takeRelaunch(intent, prefs)''',
        "launcher cold-start return intents",
    )
    replace_once(
        main_activity,
        '''        super.onNewIntent(intent)
        setIntent(intent)
        if (QuickGraphics.takeRelaunch(intent, prefs)) relaunchRequested = true''',
        '''        super.onNewIntent(intent)
        setIntent(intent)
        if (intent.getBooleanExtra(EXTRA_RETURN_TO_MENU, false)) {
            hasAutoLaunched = true
            intent.removeExtra(EXTRA_RETURN_TO_MENU)
        }
        pendingSettingsTab = intent.getIntExtra(EXTRA_OPEN_SETTINGS_TAB, -1).takeIf {
            it in SettingsActivity.TAB_GRAPHICS..SettingsActivity.TAB_FILES
        } ?: pendingSettingsTab
        if (pendingSettingsTab != null) hasAutoLaunched = true
        intent.removeExtra(EXTRA_OPEN_SETTINGS_TAB)
        if (QuickGraphics.takeRelaunch(intent, prefs)) relaunchRequested = true''',
        "launcher new-intent return routing",
    )
    replace_once(
        main_activity,
        '''        resumePendingFolder()
        refresh()
        pendingUpdateUrl?.let { url ->''',
        '''        resumePendingFolder()
        refresh()
        pendingSettingsTab?.let { tab ->
            pendingSettingsTab = null
            launchSettingsAfterGameStops(tab)
        }
        pendingUpdateUrl?.let { url ->''',
        "launcher save-manager routing",
    )
    replace_once(
        main_activity,
        '    private fun startGame() {',
        '''    private fun launchSettingsAfterGameStops(tab: Int, attempt: Int = 0) {
        val manager = getSystemService(ACTIVITY_SERVICE) as android.app.ActivityManager
        val gameProcess = packageName + ":game"
        val alive = manager.runningAppProcesses?.any { it.processName == gameProcess } == true
        if (alive && attempt < 50) {
            window.decorView.postDelayed({ launchSettingsAfterGameStops(tab, attempt + 1) }, 100)
            return
        }
        startActivity(
            Intent(this, SettingsActivity::class.java)
                .putExtra(SettingsActivity.EXTRA_TAB, tab)
        )
    }

    private fun startGame() {''',
        "wait for game process before opening save manager",
    )
    replace_once(
        main_activity,
        '''    companion object {
        // Where this port publishes releases; the check reads the latest one.''',
        '''    companion object {
        const val EXTRA_RETURN_TO_MENU = "pes17.return_to_menu"
        const val EXTRA_OPEN_SETTINGS_TAB = "pes17.open_settings_tab"

        // Where this port publishes releases; the check reads the latest one.''',
        "launcher return intent contract",
    )


    # Session panel: pause the native runtime without invoking PES's own match-pause UI.
    replace_once(
        game_activity,
        '    private var editPanel: ControlEditPanel? = null',
        '    private var editPanel: ControlEditPanel? = null\n    private var sessionPanel: GameSessionPanel? = null',
        "session panel state",
    )
    replace_once(
        game_activity,
        '''            override fun handleOnBackPressed() {
                if (overlay.editing) endEditing(save = true) else showMenu()
            }''',
        '''            override fun handleOnBackPressed() {
                when {
                    overlay.editing -> endEditing(save = true)
                    sessionPanel != null -> hideSessionPanel()
                    else -> showMenu()
                }
            }''',
        "back button dismisses app pause panel",
    )
    replace_once(
        game_activity,
        '''        menuButton = android.widget.ImageButton(this).apply {
            setImageResource(R.drawable.ic_menu_hamburger)
            setBackgroundColor(Color.argb(140, 60, 60, 60))
            scaleType = android.widget.ImageView.ScaleType.CENTER
            alpha = 0.55f
            contentDescription = getString(R.string.menu)
            setOnClickListener { showMenu() }
        }
        root.addView(
            menuButton,
            FrameLayout.LayoutParams(pad(38), pad(34), Gravity.TOP or Gravity.END)
                .apply { topMargin = pad(6); marginEnd = pad(6) }
        )''',
        '''        menuButton = TextView(this).apply {
            text = "⚙"
            textSize = 24f
            gravity = Gravity.CENTER
            setTextColor(Color.WHITE)
            background = GradientDrawable().apply {
                setColor(Color.argb(225, 16, 28, 44))
                cornerRadius = pad(10).toFloat()
                setStroke(pad(1), Color.argb(220, 217, 35, 59))
            }
            elevation = pad(4).toFloat()
            isClickable = true
            isFocusable = true
            contentDescription = "Game settings and menu"
            setOnClickListener { showMenu() }
        }
        root.addView(
            menuButton,
            FrameLayout.LayoutParams(pad(48), pad(44), Gravity.TOP or Gravity.END)
                .apply { topMargin = pad(6); marginEnd = pad(6) }
        )
        applyMenuButtonPosition()''',
        "medium settings gear button",
    )
    replace_once(
        game_activity,
        '''        if (!started) return
        NativeBridge.nativeSetPaused(false)
        setGameState(playing = true)''',
        '''        if (!started) return
        if (sessionPanel != null) {
            sessionPanel?.syncFromPrefs()
            overlay.playStation = prefs.playStationButtons
            overlay.visibility = if (prefs.touchControls) View.VISIBLE else View.GONE
            pads.setEnabled(prefs.gamepadEnabled)
            pads.refreshDevices()
            hudContainer.visibility = if (prefs.showStats) View.VISIBLE else View.GONE
            applyMenuButtonPosition()
            applyDeveloperTools()
            NativeBridge.nativeSetPaused(true)
            setGameState(playing = false)
            overlay.releaseEverything()
            handler.removeCallbacks(statsTick)
            return
        }
        NativeBridge.nativeSetPaused(false)
        setGameState(playing = true)''',
        "keep renderer paused while returning from settings",
    )
    replace_once(
        game_activity,
        '''        if (started && !overlay.editing && pads.onKey(event)) {''',
        '''        if (started && sessionPanel == null && !overlay.editing && pads.onKey(event)) {''',
        "prevent controller input passing through app pause panel",
    )
    replace_once(
        game_activity,
        '''        if (started && !overlay.editing && pads.onMotion(event)) return true''',
        '''        if (started && sessionPanel == null && !overlay.editing && pads.onMotion(event)) return true''',
        "prevent joystick input passing through app pause panel",
    )
    session_methods = '''    // ---- app-level pause panel -------------------------------------------------------

    private fun showSessionPanel() {
        if (sessionPanel != null) return
        NativeBridge.nativeSetPaused(true)
        setGameState(playing = false)
        overlay.releaseEverything()
        handler.removeCallbacks(statsTick)
        val panel = GameSessionPanel(
            context = this,
            prefs = prefs,
            gameDetails = { sessionGameDetails() },
            controllerDetails = { sessionControllerDetails() },
            onResumeGame = { hideSessionPanel() },
            onMainMenu = { returnToMainMenu() },
            onExitApp = { quit() },
            onSaveRestart = { saveAndRestart(it) },
            onOpenSettings = { openFullSettings(it) },
            onOpenSaveManager = { openSaveManager() },
            onOpenDrivers = { startActivity(Intent(this, DriverActivity::class.java)) },
            onOpenControls = { startActivity(Intent(this, ControlsEditorActivity::class.java)) },
            onDiagnostics = { GameDiagnostics.share(this, prefs) },
            onMenuPositionChanged = {
                prefs.gameMenuOnLeft = it
                applyMenuButtonPosition()
            },
        )
        sessionPanel = panel
        root.addView(
            panel,
            FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.MATCH_PARENT,
            ),
        )
        panel.bringToFront()
        panel.requestFocus()
    }

    private fun hideSessionPanel() {
        if (sessionPanel == null) return
        root.removeView(sessionPanel)
        sessionPanel = null
        touchHiddenByPad = false
        overlay.visibility = if (prefs.touchControls) View.VISIBLE else View.GONE
        overlay.playStation = prefs.playStationButtons
        hudContainer.visibility = if (prefs.showStats) View.VISIBLE else View.GONE
        pads.setEnabled(prefs.gamepadEnabled)
        pads.refreshDevices()
        applyMenuButtonPosition()
        applyDeveloperTools()
        NativeBridge.nativeSetPaused(false)
        setGameState(playing = true)
        NativeBridge.nativeRestoreMemory()
        goFullscreen()
        handler.post(statsTick)
    }

    private fun applyMenuButtonPosition() {
        if (!::menuButton.isInitialized) return
        val params = menuButton.layoutParams as? FrameLayout.LayoutParams ?: return
        params.gravity = Gravity.TOP or (if (prefs.gameMenuOnLeft) Gravity.START else Gravity.END)
        params.topMargin = pad(6)
        params.marginStart = if (prefs.gameMenuOnLeft) pad(6) else 0
        params.marginEnd = if (prefs.gameMenuOnLeft) 0 else pad(6)
        menuButton.layoutParams = params
    }

    private fun openFullSettings(tab: Int) {
        startActivity(
            Intent(this, SettingsActivity::class.java)
                .putExtra(SettingsActivity.EXTRA_TAB, tab)
        )
    }

    /** Save restore is destructive to the live saves folder, so end the game process first. */
    private fun openSaveManager() {
        overlay.layout.save(this)
        startActivity(
            Intent(this, MainActivity::class.java)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP or Intent.FLAG_ACTIVITY_SINGLE_TOP)
                .putExtra(MainActivity.EXTRA_OPEN_SETTINGS_TAB, SettingsActivity.TAB_FILES)
        )
        finish()
    }

    private fun returnToMainMenu() {
        overlay.layout.save(this)
        startActivity(
            Intent(this, MainActivity::class.java)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP or Intent.FLAG_ACTIVITY_SINGLE_TOP)
                .putExtra(MainActivity.EXTRA_RETURN_TO_MENU, true)
        )
        finish()
    }

    private fun saveAndRestart(draft: GameSessionSettingsDraft) {
        prefs.frameGeneration = draft.frameGeneration
        prefs.prefer60Hz = draft.prefer60Hz
        prefs.audioEnabled = draft.audioEnabled
        prefs.showStats = draft.showStats
        prefs.touchControls = draft.touchControls
        prefs.gamepadEnabled = draft.gamepadEnabled
        prefs.vibration = draft.vibration
        prefs.gamepadPauseEnabled = draft.gamepadPauseEnabled
        prefs.playStationButtons = !draft.xbox360Style
        overlay.layout.save(this)
        startActivity(
            Intent(this, MainActivity::class.java)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP or Intent.FLAG_ACTIVITY_SINGLE_TOP)
                .putExtra(QuickGraphics.EXTRA_RELAUNCH, true)
        )
        finish()
    }

    private fun sessionControllerDetails(): String {
        val devices = android.view.InputDevice.getDeviceIds().asSequence().mapNotNull { id ->
            val device = android.view.InputDevice.getDevice(id) ?: return@mapNotNull null
            val sources = device.sources
            val gamepad = sources and android.view.InputDevice.SOURCE_GAMEPAD == android.view.InputDevice.SOURCE_GAMEPAD
            val joystick = sources and android.view.InputDevice.SOURCE_JOYSTICK == android.view.InputDevice.SOURCE_JOYSTICK
            if (!device.isVirtual && (gamepad || joystick)) device.name else null
        }.distinct().toList()
        return if (devices.isEmpty()) {
            "No physical controller detected. Connect an Xbox 360-compatible Bluetooth or USB gamepad."
        } else {
            devices.joinToString("\\n")
        }
    }

    private fun sessionGameDetails(): String = buildString {
        append("TITLE       PES 2017\\n")
        append("PLATFORM    Xbox 360 recompilation / Android ARM64\\n")
        append("DEVICE      ")
        append(Build.MANUFACTURER)
        append(" ")
        append(Build.MODEL)
        append("\\nANDROID     ")
        append(Build.VERSION.RELEASE)
        append(" (API ")
        append(Build.VERSION.SDK_INT)
        append(")\\n")
        append("GAME PATH   ")
        append(prefs.gameDirectory.ifEmpty { "Not installed" })
        append("\\nBUTTONS     ")
        append(if (prefs.playStationButtons) "PlayStation legends" else "Xbox 360 legends")
        append("\\nFRAME GEN   ")
        append(if (prefs.frameGeneration) "Optical-flow x2 enabled" else "Off")
        append("\\nRENDERER    ")
        append(runCatching { NativeBridge.nativeRendererInfo() }.getOrDefault("Unavailable"))
        append("\\nENGINE\\n")
        append(runCatching { NativeBridge.nativeEngineReport() }.getOrDefault("Not available").take(2400))
    }

    private fun showMenu() {
        showSessionPanel()
    }

'''
    replace_once(
        game_activity,
        '    // ---- the pause menu ----------------------------------------------------------',
        session_methods + '    // ---- the pause menu ----------------------------------------------------------',
        "app-level pause panel and launcher actions",
    )
    # Replace the legacy PES-pause AlertDialog with the separate app panel. The
    # panel pauses NativeBridge directly, not the title's own in-game pause menu.
    game_text = game_activity.read_text(encoding="utf-8")
    menu_start = game_text.find("    private fun showMenu() {")
    menu_end = game_text.find("    /** A physical pad took over:", menu_start)
    if menu_start < 0 or menu_end < 0:
        fail("session panel: could not locate the legacy pause-menu function")
    new_menu = "    private fun showMenu() {\n        showSessionPanel()\n    }\n\n"
    if game_text[menu_start:menu_end] != new_menu:
        game_text = game_text[:menu_start] + new_menu + game_text[menu_end:]
        game_activity.write_text(game_text, encoding="utf-8")

    # Copy repository-owned feature sources into the pinned Android app tree.
    overlay_source = root / "upstream-overlay" / "java" / "com" / "pes2017" / "recomp"
    for name in ("PatchPackManager.kt", "PatchManagerActivity.kt", "GraphicsProfileStore.kt", "FrameGenerationControl.kt", "GameDiagnostics.kt", "GameSessionPanel.kt"):
        origin = overlay_source / name
        if not origin.is_file():
            fail(f"missing feature source: {origin}")
        destination = source / name
        shutil.copy2(origin, destination)
        if destination.read_bytes() != origin.read_bytes():
            fail(f"copy verification failed for {name}")


    # Utility screens run in the launcher process. Return a complete preference
    # snapshot so the paused :game process never relies on cross-process caches.
    replace_once(
        settings_activity,
        '    override fun onResume() {',
        '''    override fun finish() {
        if (::prefs.isInitialized) {
            setResult(android.app.Activity.RESULT_OK, Intent().putExtra(Prefs.EXTRA_ACTIVITY_SNAPSHOT, prefs.exportSnapshot()))
        }
        super.finish()
    }

    override fun onResume() {''',
        "settings result snapshot",
    )
    driver_activity = source / "DriverActivity.kt"
    replace_once(
        driver_activity,
        '    private fun refresh() {',
        '''    override fun finish() {
        if (::prefs.isInitialized) {
            setResult(Activity.RESULT_OK, Intent().putExtra(Prefs.EXTRA_ACTIVITY_SNAPSHOT, prefs.exportSnapshot()))
        }
        super.finish()
    }

    private fun refresh() {''',
        "driver result snapshot",
    )
    controls_activity = source / "ControlsEditorActivity.kt"
    replace_once(
        controls_activity,
        'package com.pes2017.recomp\n\n',
        'package com.pes2017.recomp\n\nimport android.content.Intent\n',
        "controls editor settings-result Intent import",
    )
    replace_once(
        controls_activity,
        '    private lateinit var overlay: TouchOverlayView',
        '    private lateinit var prefs: Prefs\n    private lateinit var overlay: TouchOverlayView',
        "controls editor preference state",
    )
    replace_once(
        controls_activity,
        '        val prefs = Prefs(this)',
        '        prefs = Prefs(this)',
        "controls editor shared preference state",
    )
    replace_once(
        controls_activity,
        '    override fun onResume() {',
        '''    override fun finish() {
        if (::prefs.isInitialized) {
            setResult(android.app.Activity.RESULT_OK, Intent().putExtra(Prefs.EXTRA_ACTIVITY_SNAPSHOT, prefs.exportSnapshot()))
        }
        super.finish()
    }

    override fun onResume() {''',
        "controls editor result snapshot",
    )
    replace_once(
        main_activity,
        '        prefs = Prefs(this)\n        hasAutoLaunched = intent.getBooleanExtra(EXTRA_RETURN_TO_MENU, false)',
        '''        prefs = Prefs(this)
        intent.getBundleExtra(Prefs.EXTRA_ACTIVITY_SNAPSHOT)?.let(prefs::importSnapshot)
        hasAutoLaunched = intent.getBooleanExtra(EXTRA_RETURN_TO_MENU, false)''',
        "launcher receives preference snapshot on create",
    )
    replace_once(
        main_activity,
        '        setIntent(intent)\n        if (intent.getBooleanExtra(EXTRA_RETURN_TO_MENU, false)) {',
        '''        setIntent(intent)
        intent.getBundleExtra(Prefs.EXTRA_ACTIVITY_SNAPSHOT)?.let(prefs::importSnapshot)
        if (intent.getBooleanExtra(EXTRA_RETURN_TO_MENU, false)) {''',
        "launcher receives preference snapshot on new intent",
    )
    replace_once(
        main_activity,
        '''        if (alive && attempt < 50) {
            window.decorView.postDelayed({ launchSettingsAfterGameStops(tab, attempt + 1) }, 100)
            return
        }
        startActivity(''',
        '''        if (alive) {
            if (attempt < 80) {
                window.decorView.postDelayed({ launchSettingsAfterGameStops(tab, attempt + 1) }, 100)
            } else {
                android.widget.Toast.makeText(
                    this,
                    "The game session is still stopping. Save manager was not opened.",
                    android.widget.Toast.LENGTH_LONG,
                ).show()
            }
            return
        }
        startActivity(''',
        "save manager fail-closed wait",
    )


    # Activity Results keep settings and driver changes made in the launcher process
    # synchronized with the paused game process before Resume or Save & Restart.
    replace_once(
        game_activity,
        'import androidx.activity.OnBackPressedCallback',
        'import androidx.activity.OnBackPressedCallback\nimport androidx.activity.result.contract.ActivityResultContracts',
        "utility activity-result import",
    )
    replace_once(
        game_activity,
        '    private var sessionPanel: GameSessionPanel? = null',
        '''    private var sessionPanel: GameSessionPanel? = null
    private val utilityScreen = registerForActivityResult(ActivityResultContracts.StartActivityForResult()) { result ->
        result.data?.getBundleExtra(Prefs.EXTRA_ACTIVITY_SNAPSHOT)?.let(prefs::importSnapshot)
        sessionPanel?.syncFromPrefs()
        if (::overlay.isInitialized) {
            overlay.playStation = prefs.playStationButtons
            overlay.visibility = if (prefs.touchControls) View.VISIBLE else View.GONE
        }
        pads.setEnabled(prefs.gamepadEnabled)
        pads.refreshDevices()
        if (::hudContainer.isInitialized) hudContainer.visibility = if (prefs.showStats) View.VISIBLE else View.GONE
        applyMenuButtonPosition()
    }''',
        "utility result handler",
    )
    replace_once(
        game_activity,
        '''            onOpenDrivers = { startActivity(Intent(this, DriverActivity::class.java)) },
            onOpenControls = { startActivity(Intent(this, ControlsEditorActivity::class.java)) },''',
        '''            onOpenDrivers = { utilityScreen.launch(Intent(this, DriverActivity::class.java)) },
            onOpenControls = { utilityScreen.launch(Intent(this, ControlsEditorActivity::class.java)) },''',
        "driver and controls result routing",
    )
    replace_once(
        game_activity,
        '''    private fun openFullSettings(tab: Int) {
        startActivity(
            Intent(this, SettingsActivity::class.java)
                .putExtra(SettingsActivity.EXTRA_TAB, tab)
        )
    }''',
        '''    private fun openFullSettings(tab: Int) {
        utilityScreen.launch(
            Intent(this, SettingsActivity::class.java)
                .putExtra(SettingsActivity.EXTRA_TAB, tab)
        )
    }''',
        "settings activity result routing",
    )
    replace_once(
        game_activity,
        '''                .putExtra(MainActivity.EXTRA_OPEN_SETTINGS_TAB, SettingsActivity.TAB_FILES)
        )''',
        '''                .putExtra(MainActivity.EXTRA_OPEN_SETTINGS_TAB, SettingsActivity.TAB_FILES)
                .putExtra(Prefs.EXTRA_ACTIVITY_SNAPSHOT, prefs.exportSnapshot())
        )''',
        "save manager preference snapshot",
    )
    replace_once(
        game_activity,
        '''                .putExtra(MainActivity.EXTRA_RETURN_TO_MENU, true)
        )''',
        '''                .putExtra(MainActivity.EXTRA_RETURN_TO_MENU, true)
                .putExtra(Prefs.EXTRA_ACTIVITY_SNAPSHOT, prefs.exportSnapshot())
        )''',
        "main menu preference snapshot",
    )
    replace_once(
        game_activity,
        '''                .putExtra(QuickGraphics.EXTRA_RELAUNCH, true)
        )
        finish()''',
        '''                .putExtra(QuickGraphics.EXTRA_RELAUNCH, true)
                .putExtra(Prefs.EXTRA_ACTIVITY_SNAPSHOT, prefs.exportSnapshot())
        )
        finish()''',
        "restart preference snapshot",
    )
    replace_once(
        game_activity,
        '''        if (started && sessionPanel == null && !overlay.editing && pads.onKey(event)) {''',
        '''        val fromPhysicalPad = event.isFromSource(android.view.InputDevice.SOURCE_GAMEPAD) ||
            event.isFromSource(android.view.InputDevice.SOURCE_JOYSTICK)
        if (started && fromPhysicalPad &&
            (event.keyCode == KeyEvent.KEYCODE_BUTTON_START || event.keyCode == KeyEvent.KEYCODE_MENU) &&
            prefs.gamepadPauseEnabled
        ) {
            if (event.action == KeyEvent.ACTION_DOWN && event.repeatCount == 0 && sessionPanel == null) {
                showSessionPanel()
            } else if (event.action == KeyEvent.ACTION_DOWN && event.repeatCount == 0 && sessionPanel != null) {
                hideSessionPanel()
            }
            return true
        }
        val isSessionNavigationKey = when (event.keyCode) {
            KeyEvent.KEYCODE_BUTTON_A,
            KeyEvent.KEYCODE_BUTTON_B,
            KeyEvent.KEYCODE_DPAD_UP,
            KeyEvent.KEYCODE_DPAD_DOWN,
            KeyEvent.KEYCODE_DPAD_LEFT,
            KeyEvent.KEYCODE_DPAD_RIGHT,
            KeyEvent.KEYCODE_DPAD_CENTER,
            KeyEvent.KEYCODE_ENTER -> true
            else -> false
        }
        if (started && sessionPanel != null && fromPhysicalPad && !isSessionNavigationKey) return true
        if (started && sessionPanel == null && !overlay.editing && pads.onKey(event)) {''',
        "Xbox START pause-panel shortcut",
    )
    replace_once(
        game_activity,
        '''        if (started && sessionPanel == null && !overlay.editing && pads.onMotion(event)) return true''',
        '''        if (started && sessionPanel != null &&
            event.isFromSource(android.view.InputDevice.SOURCE_JOYSTICK)
        ) return true
        if (started && sessionPanel == null && !overlay.editing && pads.onMotion(event)) return true''',
        "block analogue passthrough under app pause panel",
    )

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
        (game_activity, 'GameSessionPanel('),
        (game_activity, 'EXTRA_OPEN_SETTINGS_TAB'),
        (game_activity, 'onOpenSaveManager = { openSaveManager() }'),
        (game_activity, 'showSessionPanel()'),
        (game_activity, 'utilityScreen.launch'),
        (game_activity, 'KEYCODE_BUTTON_START'),
        (game_activity, 'isSessionNavigationKey'),
        (game_activity, 'EXTRA_ACTIVITY_SNAPSHOT'),
        (game_activity, 'onOpenSaveManager = { openSaveManager() }'),
        (game_activity, 'prefs.gamepadPauseEnabled = draft.gamepadPauseEnabled'),
        (main_activity, 'EXTRA_RETURN_TO_MENU'),
        (main_activity, 'launchSettingsAfterGameStops(tab)'),
        (main_activity, 'Prefs.EXTRA_ACTIVITY_SNAPSHOT'),
        (prefs, 'fun importSnapshot(bundle: Bundle)'),
        (prefs, 'fun exportSnapshot(): Bundle'),
        (prefs, 'exportSnapshot()'),
        (settings_activity, 'Prefs.EXTRA_ACTIVITY_SNAPSHOT'),
        (driver_activity, 'Prefs.EXTRA_ACTIVITY_SNAPSHOT'),
        (controls_activity, 'Prefs.EXTRA_ACTIVITY_SNAPSHOT'),
        (prefs, 'KEY_GAME_MENU_LEFT'),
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
    print("  - app-level pause panel, safe Main Menu / exit / restart and save-manager handoff")
    print("  - Xbox 360-default touch legends, physical controller info, START-to-pause and configurable menu button side")
    print("  - pinned upstream activity/runtime logic retained")


if __name__ == "__main__":
    main()
