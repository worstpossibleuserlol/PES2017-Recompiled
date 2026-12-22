package com.pes2017.recomp

import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.widget.FrameLayout
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import androidx.appcompat.widget.SwitchCompat

/** Settings held in the session overlay until the player chooses Save & Restart. */
internal data class GameSessionSettingsDraft(
    val frameGeneration: Boolean,
    val prefer60Hz: Boolean,
    val audioEnabled: Boolean,
    val showStats: Boolean,
    val touchControls: Boolean,
    val gamepadEnabled: Boolean,
    val vibration: Boolean,
    val gamepadPauseEnabled: Boolean,
    val xbox360Style: Boolean,
)

internal class GameSessionPanel(
    context: android.content.Context,
    private val prefs: Prefs,
    private val gameDetails: () -> String,
    private val controllerDetails: () -> String,
    private val onResumeGame: () -> Unit,
    private val onMainMenu: () -> Unit,
    private val onExitApp: () -> Unit,
    private val onSaveRestart: (GameSessionSettingsDraft) -> Unit,
    private val onOpenSettings: (Int) -> Unit,
    private val onOpenSaveManager: () -> Unit,
    private val onOpenDrivers: () -> Unit,
    private val onOpenControls: () -> Unit,
    private val onDiagnostics: () -> Unit,
    private val onMenuPositionChanged: (Boolean) -> Unit,
    initialPage: Int = PAGE_HOME,
) : FrameLayout(context) {

    companion object {
        const val PAGE_HOME = 0
        const val PAGE_SETTINGS = 1
        const val PAGE_GAMEPAD = 2
        const val PAGE_DETAILS = 3
    }

    private val density = resources.displayMetrics.density
    private val card = LinearLayout(context)
    private val content = LinearLayout(context)
    private var page = initialPage.coerceIn(PAGE_HOME, PAGE_DETAILS)
    private var draft = readDraft()

    init {
        isFocusable = true
        isClickable = true
        setBackgroundColor(Color.argb(205, 2, 7, 16))
        setOnClickListener { onResumeGame() }

        card.orientation = LinearLayout.VERTICAL
        card.setPadding(dp(16), dp(12), dp(16), dp(12))
        card.background = GradientDrawable(
            GradientDrawable.Orientation.TOP_BOTTOM,
            intArrayOf(Color.rgb(13, 22, 36), Color.rgb(7, 13, 24)),
        ).apply {
            cornerRadius = dp(16).toFloat()
            setStroke(dp(1), Color.argb(150, 217, 35, 59))
        }
        card.elevation = dp(18).toFloat()
        card.setOnClickListener { }

        val width = minOf(dp(680), resources.displayMetrics.widthPixels - dp(28)).coerceAtLeast(dp(300))
        val height = minOf(dp(520), resources.displayMetrics.heightPixels - dp(28)).coerceAtLeast(dp(250))
        addView(
            card,
            FrameLayout.LayoutParams(width, height, Gravity.CENTER),
        )

        buildHeader()
        buildTabs()

        val scroll = ScrollView(context).apply {
            isFillViewport = true
            clipToPadding = false
            setPadding(0, dp(5), 0, dp(3))
        }
        content.orientation = LinearLayout.VERTICAL
        content.setPadding(dp(2), dp(2), dp(2), dp(5))
        scroll.addView(content, ScrollView.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT,
            ViewGroup.LayoutParams.WRAP_CONTENT,
        ))
        card.addView(scroll, LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f,
        ))
        refreshPage()
    }

    fun syncFromPrefs() {
        draft = readDraft()
        refreshPage()
    }

    private fun readDraft() = GameSessionSettingsDraft(
        frameGeneration = prefs.frameGeneration,
        prefer60Hz = prefs.prefer60Hz,
        audioEnabled = prefs.audioEnabled,
        showStats = prefs.showStats,
        touchControls = prefs.touchControls,
        gamepadEnabled = prefs.gamepadEnabled,
        vibration = prefs.vibration,
        gamepadPauseEnabled = prefs.gamepadPauseEnabled,
        xbox360Style = !prefs.playStationButtons,
    )

    private fun dp(value: Int): Int = (value * density).toInt()

    private fun text(
        value: String,
        size: Float,
        color: Int,
        bold: Boolean = false,
    ) = TextView(context).apply {
        text = value
        textSize = size
        setTextColor(color)
        if (bold) typeface = Typeface.DEFAULT_BOLD
        gravity = Gravity.CENTER_VERTICAL
    }

    private fun buildHeader() {
        val header = LinearLayout(context).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }
        val titles = LinearLayout(context).apply {
            orientation = LinearLayout.VERTICAL
        }
        titles.addView(text("PES 2017", 19f, Color.WHITE, true))
        titles.addView(text("SESSION PAUSED  /  APP MENU", 9f, Color.rgb(239, 91, 105), true))
        header.addView(titles, LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f))
        val close = text("×", 27f, Color.WHITE, true).apply {
            gravity = Gravity.CENTER
            background = rounded(Color.argb(180, 35, 47, 64), Color.argb(140, 100, 116, 139))
            setOnClickListener { onResumeGame() }
            contentDescription = "Resume game"
        }
        header.addView(close, LinearLayout.LayoutParams(dp(40), dp(38)))
        card.addView(header)
    }

    private fun buildTabs() {
        val tabs = LinearLayout(context).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(0, dp(9), 0, dp(7))
        }
        val labels = listOf("HOME", "SETTINGS", "XBOX 360", "DETAILS")
        labels.forEachIndexed { index, label ->
            val tab = text(label, 10f, Color.rgb(203, 213, 225), true).apply {
                gravity = Gravity.CENTER
                setPadding(dp(6), dp(8), dp(6), dp(8))
                background = rounded(
                    if (index == page) Color.rgb(115, 28, 43) else Color.rgb(24, 35, 51),
                    if (index == page) Color.rgb(239, 91, 105) else Color.rgb(55, 69, 88),
                )
                setOnClickListener {
                    page = index
                    refreshPage()
                    buildTabsState(tabs, labels)
                }
            }
            tabs.addView(tab, LinearLayout.LayoutParams(0, dp(34), 1f).apply {
                marginEnd = dp(5)
            })
        }
        card.addView(tabs)
    }

    private fun buildTabsState(tabs: LinearLayout, labels: List<String>) {
        for (i in 0 until tabs.childCount) {
            val tab = tabs.getChildAt(i) as? TextView ?: continue
            val selected = i == page
            tab.background = rounded(
                if (selected) Color.rgb(115, 28, 43) else Color.rgb(24, 35, 51),
                if (selected) Color.rgb(239, 91, 105) else Color.rgb(55, 69, 88),
            )
            tab.setTextColor(if (selected) Color.WHITE else Color.rgb(203, 213, 225))
        }
    }

    private fun refreshPage() {
        content.removeAllViews()
        when (page) {
            PAGE_HOME -> buildHome()
            PAGE_SETTINGS -> buildSettings()
            PAGE_GAMEPAD -> buildGamepad()
            else -> buildDetails()
        }
    }

    private fun heading(value: String) {
        content.addView(text(value, 10f, Color.rgb(245, 186, 83), true).apply {
            setPadding(dp(4), dp(8), dp(4), dp(5))
        })
    }

    private fun description(value: String) {
        content.addView(text(value, 11f, Color.rgb(174, 189, 207)).apply {
            setPadding(dp(4), dp(3), dp(4), dp(8))
        })
    }

    private fun rounded(fill: Int, stroke: Int) = GradientDrawable().apply {
        setColor(fill)
        cornerRadius = dp(9).toFloat()
        setStroke(dp(1), stroke)
    }

    private fun action(
        label: String,
        detail: String = "",
        prominent: Boolean = false,
        onClick: () -> Unit,
    ): View {
        val row = LinearLayout(context).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(11), dp(8), dp(11), dp(8))
            background = rounded(
                if (prominent) Color.rgb(125, 29, 47) else Color.rgb(20, 32, 48),
                if (prominent) Color.rgb(235, 92, 103) else Color.rgb(58, 74, 96),
            )
            isClickable = true
            isFocusable = true
            setOnClickListener { onClick() }
        }
        row.addView(text(label, 12f, Color.WHITE, true))
        if (detail.isNotEmpty()) {
            row.addView(text(detail, 9.5f, Color.rgb(172, 188, 207)))
        }
        return row
    }

    private fun actionRow(
        first: Pair<String, () -> Unit>,
        second: Pair<String, () -> Unit>,
    ) {
        val row = LinearLayout(context).apply { orientation = LinearLayout.HORIZONTAL }
        row.addView(
            action(first.first, onClick = first.second),
            LinearLayout.LayoutParams(0, dp(43), 1f).apply { marginEnd = dp(5) },
        )
        row.addView(
            action(second.first, onClick = second.second),
            LinearLayout.LayoutParams(0, dp(43), 1f).apply { marginStart = dp(5) },
        )
        content.addView(row, LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT,
        ).apply { bottomMargin = dp(7) })
    }

    private fun addSwitch(
        title: String,
        hint: String,
        checked: Boolean,
        changed: (Boolean) -> Unit,
    ) {
        val row = LinearLayout(context).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(dp(9), dp(5), dp(8), dp(5))
            background = rounded(Color.rgb(17, 29, 44), Color.rgb(43, 58, 77))
        }
        val labels = LinearLayout(context).apply { orientation = LinearLayout.VERTICAL }
        labels.addView(text(title, 11.5f, Color.WHITE, true))
        labels.addView(text(hint, 9f, Color.rgb(158, 175, 195)))
        row.addView(labels, LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f))
        val toggle = SwitchCompat(context).apply {
            isChecked = checked
            setOnCheckedChangeListener { _, value -> changed(value) }
        }
        row.addView(toggle)
        content.addView(row, LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT,
        ).apply { bottomMargin = dp(6) })
    }

    private fun buildHome() {
        heading("GAME SESSION")
        description("The renderer and audio are paused by the app overlay. This is separate from the match's own pause screen.")
        content.addView(action("RESUME MATCH", "Return to the live game without restarting.", true, onResumeGame),
            LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(46)).apply {
                bottomMargin = dp(8)
            })
        actionRow("MAIN MENU" to onMainMenu, "EXIT GAME" to onExitApp)
        heading("QUICK ACCESS")
        actionRow("GAME SETTINGS" to { onOpenSettings(SettingsActivity.TAB_GRAPHICS) },
            "SAVE MANAGER" to onOpenSaveManager)
        actionRow("IMPORT DRIVERS" to onOpenDrivers,
            "CONTROLLER MAPPING" to onOpenControls)
        actionRow("GAME DETAILS" to { page = PAGE_DETAILS; refreshPage() },
            "PERFORMANCE REPORT" to onDiagnostics)
        description("Settings opened from here return to this paused panel. Use Save & Restart after changing settings that need a new game session.")
    }

    private fun buildSettings() {
        heading("SESSION SETTINGS")
        description("These switches are staged here. Press Save & Restart to apply them to a fresh game session.")
        addSwitch("Optical-flow x2 frame generation", "The supported runtime backend; simulation remains at its native cadence.", draft.frameGeneration) {
            draft = draft.copy(frameGeneration = it)
        }
        addSwitch("Prefer 60 Hz display", "Requests a 60 Hz display mode when the device offers one.", draft.prefer60Hz) {
            draft = draft.copy(prefer60Hz = it)
        }
        addSwitch("Game audio", "Enable the game's audio output.", draft.audioEnabled) {
            draft = draft.copy(audioEnabled = it)
        }
        addSwitch("Performance HUD", "Show the native frame and system statistics overlay.", draft.showStats) {
            draft = draft.copy(showStats = it)
        }
        addSwitch("Settings icon on the left", "Off keeps the settings button at the top-right (default).", prefs.gameMenuOnLeft) {
            onMenuPositionChanged(it)
        }
        heading("FULL APP SETTINGS")
        actionRow("GRAPHICS & PERFORMANCE" to { onOpenSettings(SettingsActivity.TAB_GRAPHICS) },
            "CONTROLS & AUDIO" to { onOpenSettings(SettingsActivity.TAB_CONTROLS) })
        actionRow("ADVANCED OPTIONS" to { onOpenSettings(SettingsActivity.TAB_ADVANCED) },
            "FILES & STORAGE" to onOpenSaveManager)
        actionRow("DRIVER MANAGER" to onOpenDrivers,
            "IMPORT SAVE" to onOpenSaveManager)
        content.addView(action(
            "SAVE & RESTART GAME",
            "Save the selected settings, close this runtime session, and launch PES 2017 again.",
            true,
        ) { onSaveRestart(draft) }, LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, dp(48),
        ).apply { topMargin = dp(4); bottomMargin = dp(8) })
    }

    private fun buildGamepad() {
        heading("XBOX 360 GAMEPAD")
        description("Use the Xbox-style touch controller or connect a physical Bluetooth / USB gamepad.")
        addSwitch("Xbox 360 button layout", "Classic green A, red B, blue X and yellow Y labels.", draft.xbox360Style) {
            draft = draft.copy(xbox360Style = it)
        }
        addSwitch("On-screen touch controls", "Show the virtual sticks, D-pad, triggers and face buttons.", draft.touchControls) {
            draft = draft.copy(touchControls = it)
        }
        addSwitch("Physical controller input", "Listen for standard Android gamepad and joystick events.", draft.gamepadEnabled) {
            draft = draft.copy(gamepadEnabled = it)
        }
        addSwitch("Controller vibration", "Use haptic feedback where the device supports it.", draft.vibration) {
            draft = draft.copy(vibration = it)
        }
        addSwitch("START button opens app pause menu", "Use the Xbox controller START button to open this app menu.", draft.gamepadPauseEnabled) {
            draft = draft.copy(gamepadPauseEnabled = it)
        }
        heading("CONNECTED CONTROLLERS")
        description(controllerDetails())
        description("BUTTON MAP   A / B / X / Y   ·   LB / RB   ·   LT / RT   ·   LS / RS   ·   D-PAD   ·   START / BACK")
        content.addView(action("EDIT TOUCH LAYOUT", "Move, resize and hide individual controls.", false, onOpenControls),
            LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(43)).apply {
                bottomMargin = dp(7)
            })
        content.addView(action("SAVE & RESTART GAME", "Apply the selected controller options to the next run.", true) {
            onSaveRestart(draft)
        }, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(46)))
    }

    private fun buildDetails() {
        heading("GAME INFORMATION")
        content.addView(text(gameDetails(), 10f, Color.rgb(217, 228, 240)).apply {
            typeface = Typeface.MONOSPACE
            setPadding(dp(9), dp(9), dp(9), dp(9))
            background = rounded(Color.rgb(10, 19, 31), Color.rgb(47, 65, 87))
        }, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT))
        heading("SUPPORT")
        content.addView(action("SHARE PERFORMANCE REPORT", "Share live renderer stats and recent logs after reviewing the confirmation.", false, onDiagnostics),
            LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(46)).apply {
                topMargin = dp(8)
            })
    }
}