package com.pes2017.recomp

import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.graphics.drawable.StateListDrawable
import android.view.Gravity
import android.view.KeyEvent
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
    private var transitionToken = 0
    private var tabBar: LinearLayout? = null

    private val white = Color.rgb(248, 248, 248)
    private val secondary = Color.rgb(180, 180, 180)
    private val muted = Color.rgb(132, 132, 132)
    private val black = Color.rgb(0, 0, 0)
    private val surface = Color.rgb(16, 16, 16)
    private val surfaceRaised = Color.rgb(27, 27, 27)
    private val border = Color.rgb(52, 52, 52)
    private val accent = Color.rgb(190, 34, 49)

    init {
        isFocusable = true
        isClickable = true
        setBackgroundColor(Color.argb(224, 0, 0, 0))
        setOnClickListener { onResumeGame() }

        card.orientation = LinearLayout.VERTICAL
        card.setPadding(dp(18), dp(13), dp(18), dp(10))
        card.background = rounded(Color.rgb(7, 7, 7), Color.rgb(58, 58, 58))
        card.elevation = dp(18).toFloat()
        card.setOnClickListener { }

        val width = minOf(dp(720), resources.displayMetrics.widthPixels - dp(28)).coerceAtLeast(dp(300))
        val height = minOf(dp(540), resources.displayMetrics.heightPixels - dp(24)).coerceAtLeast(dp(250))
        addView(card, FrameLayout.LayoutParams(width, height, Gravity.CENTER))

        val accentLine = View(context).apply { setBackgroundColor(accent) }
        card.addView(accentLine, LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT,
            dp(2),
        ))

        buildHeader()
        buildTabs()

        val scroll = ScrollView(context).apply {
            isFillViewport = true
            clipToPadding = false
            isFocusable = false
            isFocusableInTouchMode = false
            setPadding(0, dp(7), 0, dp(5))
            descendantFocusability = ViewGroup.FOCUS_AFTER_DESCENDANTS
        }
        content.orientation = LinearLayout.VERTICAL
        content.setPadding(dp(2), dp(2), dp(2), dp(7))
        scroll.addView(content, FrameLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT,
            ViewGroup.LayoutParams.WRAP_CONTENT,
        ))
        card.addView(scroll, LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT,
            0,
            1f,
        ))

        val footer = text("A  SELECT     B  BACK     D-PAD  NAVIGATE", 9f, muted, true).apply {
            gravity = Gravity.CENTER
            setPadding(0, dp(6), 0, 0)
        }
        card.addView(footer, LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT,
            dp(22),
        ))

        refreshPage()
    }

    fun syncFromPrefs() {
        draft = readDraft()
        refreshPage()
    }

    override fun dispatchKeyEvent(event: KeyEvent): Boolean {
        if (event.action == KeyEvent.ACTION_DOWN) {
            when (event.keyCode) {
                KeyEvent.KEYCODE_BUTTON_A -> {
                    val focused = findFocus()
                    if (focused != null && focused !== this && focused.performClick()) return true
                }
                KeyEvent.KEYCODE_BUTTON_B -> {
                    if (page != PAGE_HOME) {
                        selectPage(PAGE_HOME)
                    } else {
                        onResumeGame()
                    }
                    return true
                }
            }
        }
        return super.dispatchKeyEvent(event)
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
        includeFontPadding = false
    }

    private fun rounded(fill: Int, stroke: Int) = GradientDrawable().apply {
        setColor(fill)
        cornerRadius = dp(7).toFloat()
        setStroke(dp(1), stroke)
    }

    private fun interactiveBackground(
        normalFill: Int = surface,
        focusedFill: Int = surfaceRaised,
        normalStroke: Int = border,
    ) = StateListDrawable().apply {
        addState(
            intArrayOf(android.R.attr.state_focused),
            rounded(focusedFill, white),
        )
        addState(
            intArrayOf(android.R.attr.state_pressed),
            rounded(Color.rgb(42, 42, 42), accent),
        )
        addState(
            intArrayOf(),
            rounded(normalFill, normalStroke),
        )
    }

    private fun addFocusFeedback(view: View) {
        view.isFocusable = true
        view.isFocusableInTouchMode = false
        view.isClickable = true
        view.setOnFocusChangeListener { focusedView, hasFocus ->
            focusedView.animate().cancel()
            focusedView.animate()
                .scaleX(if (hasFocus) 1.015f else 1f)
                .scaleY(if (hasFocus) 1.015f else 1f)
                .translationZ(if (hasFocus) dp(3).toFloat() else 0f)
                .setDuration(105)
                .start()
        }
    }

    private fun buildHeader() {
        val header = LinearLayout(context).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(0, dp(8), 0, dp(5))
        }
        val titles = LinearLayout(context).apply {
            orientation = LinearLayout.VERTICAL
        }
        titles.addView(text("PES 2017", 19f, white, true))
        titles.addView(text("GAME PAUSED  /  SESSION MENU", 9f, secondary, true))
        header.addView(titles, LinearLayout.LayoutParams(
            0,
            ViewGroup.LayoutParams.WRAP_CONTENT,
            1f,
        ))

        val close = text("×", 25f, white, true).apply {
            gravity = Gravity.CENTER
            background = interactiveBackground(Color.rgb(20, 20, 20))
            contentDescription = "Resume game"
            setOnClickListener { onResumeGame() }
        }
        addFocusFeedback(close)
        header.addView(close, LinearLayout.LayoutParams(dp(44), dp(40)))
        card.addView(header)
    }

    private fun buildTabs() {
        val tabs = LinearLayout(context).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(0, dp(7), 0, dp(8))
        }
        val labels = listOf("HOME", "SETTINGS", "XBOX 360", "DETAILS")
        labels.forEachIndexed { index, label ->
            val tab = text(label, 10.5f, if (index == page) white else secondary, true).apply {
                gravity = Gravity.CENTER
                setPadding(dp(5), dp(10), dp(5), dp(10))
                background = interactiveBackground(
                    normalFill = if (index == page) Color.rgb(38, 15, 18) else surface,
                    focusedFill = if (index == page) Color.rgb(55, 20, 24) else surfaceRaised,
                    normalStroke = if (index == page) accent else border,
                )
                contentDescription = "$label tab"
                setOnClickListener { selectPage(index) }
                addFocusFeedback(this)
                setOnFocusChangeListener { view, focused ->
                    (view as? TextView)?.setTextColor(if (focused || page == index) white else secondary)
                    view.animate().cancel()
                    view.animate()
                        .scaleX(if (focused) 1.015f else 1f)
                        .scaleY(if (focused) 1.015f else 1f)
                        .translationZ(if (focused) dp(3).toFloat() else 0f)
                        .setDuration(105)
                        .start()
                }
            }
            tabs.addView(tab, LinearLayout.LayoutParams(
                0,
                dp(40),
                1f,
            ).apply { marginEnd = dp(6) })
        }
        tabBar = tabs
        card.addView(tabs)
    }

    private fun selectPage(nextPage: Int) {
        if (nextPage !in PAGE_HOME..PAGE_DETAILS || page == nextPage) return
        page = nextPage
        updateTabSelection()
        refreshPage(animate = true)
    }

    private fun updateTabSelection() {
        val tabs = tabBar ?: return
        for (index in 0 until tabs.childCount) {
            val tab = tabs.getChildAt(index) as? TextView ?: continue
            val selected = index == page
            tab.background = interactiveBackground(
                normalFill = if (selected) Color.rgb(38, 15, 18) else surface,
                focusedFill = if (selected) Color.rgb(55, 20, 24) else surfaceRaised,
                normalStroke = if (selected) accent else border,
            )
            tab.setTextColor(if (selected || tab.hasFocus()) white else secondary)
        }
    }

    private fun refreshPage(animate: Boolean = false) {
        val token = ++transitionToken
        content.animate().cancel()

        val rebuild = {
            if (token == transitionToken) {
                content.removeAllViews()
                when (page) {
                    PAGE_HOME -> buildHome()
                    PAGE_SETTINGS -> buildSettings()
                    PAGE_GAMEPAD -> buildGamepad()
                    else -> buildDetails()
                }
                content.alpha = if (animate) 0f else 1f
                content.translationY = if (animate) dp(4).toFloat() else 0f
                content.animate().cancel()
                if (animate) {
                    content.animate()
                        .alpha(1f)
                        .translationY(0f)
                        .setDuration(145)
                        .start()
                }
                content.post {
                    if (token == transitionToken) findFirstFocusable(content)?.requestFocus()
                }
            }
        }

        if (animate) {
            content.animate()
                .alpha(0.15f)
                .translationY(dp(4).toFloat())
                .setDuration(75)
                .withEndAction { rebuild() }
                .start()
        } else {
            rebuild()
        }
    }

    private fun findFirstFocusable(group: ViewGroup): View? {
        for (index in 0 until group.childCount) {
            val child = group.getChildAt(index)
            if (child.visibility != View.VISIBLE) continue
            if (child.isFocusable) return child
            if (child is ViewGroup) {
                val nested = findFirstFocusable(child)
                if (nested != null) return nested
            }
        }
        return null
    }

    private fun heading(value: String) {
        content.addView(text(value, 10.5f, white, true).apply {
            setPadding(dp(4), dp(9), dp(4), dp(6))
            letterSpacing = 0.08f
        })
    }

    private fun description(value: String): TextView {
        val label = text(value, 11f, secondary).apply {
            setPadding(dp(4), dp(2), dp(4), dp(9))
        }
        content.addView(label)
        return label
    }

    private fun action(
        label: String,
        detail: String = "",
        prominent: Boolean = false,
        onClick: () -> Unit,
    ): View {
        val row = LinearLayout(context).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(dp(12), dp(7), dp(12), dp(7))
            background = interactiveBackground(
                normalFill = if (prominent) Color.rgb(35, 13, 16) else surface,
                focusedFill = if (prominent) Color.rgb(58, 19, 24) else surfaceRaised,
                normalStroke = if (prominent) accent else border,
            )
            contentDescription = if (detail.isEmpty()) label else "$label. $detail"
            setOnClickListener { onClick() }
        }
        row.addView(text(label, 12f, white, true))
        if (detail.isNotEmpty()) {
            row.addView(text(detail, 9.5f, secondary))
        }
        addFocusFeedback(row)
        return row
    }

    private fun actionRow(
        first: Pair<String, () -> Unit>,
        second: Pair<String, () -> Unit>,
    ) {
        val row = LinearLayout(context).apply { orientation = LinearLayout.HORIZONTAL }
        row.addView(
            action(first.first, onClick = first.second),
            LinearLayout.LayoutParams(0, dp(50), 1f).apply { marginEnd = dp(5) },
        )
        row.addView(
            action(second.first, onClick = second.second),
            LinearLayout.LayoutParams(0, dp(50), 1f).apply { marginStart = dp(5) },
        )
        content.addView(row, LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT,
            ViewGroup.LayoutParams.WRAP_CONTENT,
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
            setPadding(dp(12), dp(7), dp(10), dp(7))
            background = interactiveBackground()
            contentDescription = "$title. $hint"
            minimumHeight = dp(58)
        }
        val labels = LinearLayout(context).apply {
            orientation = LinearLayout.VERTICAL
        }
        labels.addView(text(title, 11.5f, white, true))
        labels.addView(text(hint, 9.5f, secondary))
        row.addView(labels, LinearLayout.LayoutParams(
            0,
            ViewGroup.LayoutParams.WRAP_CONTENT,
            1f,
        ))

        val toggle = SwitchCompat(context).apply {
            isChecked = checked
            isClickable = false
            isFocusable = false
            isFocusableInTouchMode = false
            setOnCheckedChangeListener { _, value -> changed(value) }
        }
        row.addView(toggle)
        row.setOnClickListener { toggle.isChecked = !toggle.isChecked }
        addFocusFeedback(row)

        content.addView(row, LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT,
            ViewGroup.LayoutParams.WRAP_CONTENT,
        ).apply { bottomMargin = dp(7) })
    }

    private fun buildHome() {
        heading("GAME SESSION")
        description("The game is paused by the app menu. Your match state stays in memory while this panel is open.")
        content.addView(action(
            "RESUME MATCH",
            "Return to the live game.",
            true,
            onResumeGame,
        ), LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT,
            dp(54),
        ).apply { bottomMargin = dp(8) })

        actionRow("MAIN MENU" to onMainMenu, "EXIT GAME" to onExitApp)
        heading("QUICK ACCESS")
        actionRow(
            "GAME SETTINGS" to { selectPage(PAGE_SETTINGS) },
            "XBOX 360 CONTROLS" to { selectPage(PAGE_GAMEPAD) },
        )
        actionRow("SAVE MANAGER" to onOpenSaveManager, "IMPORT DRIVERS" to onOpenDrivers)
        actionRow("CONTROLLER MAPPING" to onOpenControls, "GAME DETAILS" to { selectPage(PAGE_DETAILS) })
        content.addView(action(
            "PERFORMANCE REPORT",
            "Review and share renderer statistics and recent logs.",
            false,
            onDiagnostics,
        ), LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT,
            dp(50),
        ))
    }

    private fun buildSettings() {
        heading("SESSION SETTINGS")
        description("Changes stay staged until you choose Save & Restart.")
        addSwitch(
            "Optical-flow x2 frame generation",
            "The supported backend; game simulation stays at its native rate.",
            draft.frameGeneration,
        ) { draft = draft.copy(frameGeneration = it) }
        addSwitch(
            "Prefer 60 Hz display",
            "Request 60 Hz when the device exposes that display mode.",
            draft.prefer60Hz,
        ) { draft = draft.copy(prefer60Hz = it) }
        addSwitch(
            "Game audio",
            "Enable the game's audio output.",
            draft.audioEnabled,
        ) { draft = draft.copy(audioEnabled = it) }
        addSwitch(
            "Performance HUD",
            "Show the native frame and system statistics overlay.",
            draft.showStats,
        ) { draft = draft.copy(showStats = it) }
        addSwitch(
            "Settings button on the left",
            "Off keeps the button in the top-right corner.",
            prefs.gameMenuOnLeft,
        ) { onMenuPositionChanged(it) }

        heading("FULL APP SETTINGS")
        actionRow(
            "GRAPHICS & PERFORMANCE" to { onOpenSettings(SettingsActivity.TAB_GRAPHICS) },
            "CONTROLS & AUDIO" to { onOpenSettings(SettingsActivity.TAB_CONTROLS) },
        )
        actionRow(
            "ADVANCED OPTIONS" to { onOpenSettings(SettingsActivity.TAB_ADVANCED) },
            "FILES & STORAGE" to onOpenSaveManager,
        )
        actionRow("DRIVER MANAGER" to onOpenDrivers, "IMPORT SAVE" to onOpenSaveManager)
        content.addView(action(
            "SAVE & RESTART GAME",
            "Apply staged options and start a fresh game session.",
            true,
        ) { onSaveRestart(draft) }, LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT,
            dp(54),
        ).apply { topMargin = dp(4); bottomMargin = dp(8) })
    }

    private fun buildGamepad() {
        heading("XBOX 360 GAMEPAD")
        description("Use the on-screen Xbox controller or connect a compatible Bluetooth / USB gamepad.")
        addSwitch(
            "Xbox 360 button layout",
            "Green A, red B, blue X and yellow Y legends.",
            draft.xbox360Style,
        ) { draft = draft.copy(xbox360Style = it) }
        addSwitch(
            "On-screen touch controls",
            "Show the virtual sticks, D-pad, triggers and face buttons.",
            draft.touchControls,
        ) { draft = draft.copy(touchControls = it) }
        addSwitch(
            "Physical controller input",
            "Accept Android gamepad and joystick events.",
            draft.gamepadEnabled,
        ) { draft = draft.copy(gamepadEnabled = it) }
        addSwitch(
            "Controller vibration",
            "Use haptic feedback where the device supports it.",
            draft.vibration,
        ) { draft = draft.copy(vibration = it) }
        addSwitch(
            "START button opens app menu",
            "Open this panel with the controller START button.",
            draft.gamepadPauseEnabled,
        ) { draft = draft.copy(gamepadPauseEnabled = it) }

        heading("CONNECTED CONTROLLERS")
        val connectedControllerInfo = description(controllerDetails())
        content.addView(action(
            "REFRESH CONNECTED DEVICES",
            "Rescan USB and Bluetooth gamepads.",
            false,
        ) { connectedControllerInfo.text = controllerDetails() }, LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT,
            dp(42),
        ).apply { bottomMargin = dp(7) })
        description("BUTTONS   A / B / X / Y   ·   LB / RB   ·   LT / RT   ·   LS / RS   ·   D-PAD   ·   START / BACK")
        content.addView(action(
            "EDIT TOUCH LAYOUT",
            "Move, resize and hide individual controls.",
            false,
            onOpenControls,
        ), LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT,
            dp(52),
        ).apply { bottomMargin = dp(8) })
        content.addView(action(
            "SAVE & RESTART GAME",
            "Apply the selected controller options to the next run.",
            true,
        ) { onSaveRestart(draft) }, LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT,
            dp(54),
        ))
    }

    private fun buildDetails() {
        heading("GAME INFORMATION")
        content.addView(text(gameDetails(), 10f, secondary).apply {
            typeface = Typeface.MONOSPACE
            setPadding(dp(11), dp(10), dp(11), dp(10))
            background = rounded(Color.rgb(12, 12, 12), border)
        }, LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT,
            ViewGroup.LayoutParams.WRAP_CONTENT,
        ))
        heading("SUPPORT")
        content.addView(action(
            "SHARE PERFORMANCE REPORT",
            "Share renderer stats and recent logs after reviewing the confirmation.",
            false,
            onDiagnostics,
        ), LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT,
            dp(54),
        ).apply { topMargin = dp(8) })
    }
}
