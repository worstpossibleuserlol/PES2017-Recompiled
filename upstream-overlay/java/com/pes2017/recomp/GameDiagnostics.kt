package com.pes2017.recomp

import android.app.Activity
import android.content.Intent
import android.os.Build
import androidx.appcompat.app.AlertDialog
import java.util.Locale

/** Builds a player-initiated, path-redacted diagnostics report from the live game process. */
internal object GameDiagnostics {
    private const val MAX_LOG_CHARS = 18_000

    fun share(activity: Activity, prefs: Prefs) {
        val report = buildReport(activity, prefs)
        AlertDialog.Builder(activity)
            .setTitle(R.string.diagnostics_share_title)
            .setMessage(R.string.diagnostics_share_message)
            .setNegativeButton(R.string.cancel, null)
            .setPositiveButton(R.string.diagnostics_share) { _, _ ->
                val send = Intent(Intent.ACTION_SEND).apply {
                    type = "text/plain"
                    putExtra(Intent.EXTRA_SUBJECT, activity.getString(R.string.diagnostics_subject))
                    putExtra(Intent.EXTRA_TEXT, report)
                }
                activity.startActivity(
                    Intent.createChooser(send, activity.getString(R.string.diagnostics_chooser))
                )
            }
            .show()
    }

    private fun buildReport(activity: Activity, prefs: Prefs): String {
        val stats = FloatArray(6)
        val hasStats = runCatching { NativeBridge.nativeStats(stats) }.isSuccess
        val renderer = runCatching { NativeBridge.nativeRendererInfo() }.getOrElse { "Unavailable: ${it.message}" }
        val engine = runCatching { NativeBridge.nativeEngineReport() }.getOrElse { "Unavailable: ${it.message}" }
        val rawLog = runCatching { NativeBridge.nativeLogTail() }.getOrElse { "Unavailable: ${it.message}" }

        val paths = listOf(
            prefs.gameDirectory to "<game-folder>",
            activity.filesDir.absolutePath to "<app-files>",
            activity.cacheDir.absolutePath to "<app-cache>",
            (activity.getExternalFilesDir(null)?.absolutePath ?: "") to "<app-external-files>",
        ).filter { it.first.isNotBlank() }.sortedByDescending { it.first.length }

        fun redact(value: String): String {
            var clean = value
            for ((path, replacement) in paths) clean = clean.replace(path, replacement)
            return clean
        }
        fun number(value: Float): String =
            if (value.isFinite()) String.format(Locale.US, "%.1f", value) else "n/a"

        return buildString {
            appendLine("PES 2017 Recompiled — diagnostics")
            appendLine("Device: ${Build.MANUFACTURER} ${Build.MODEL} (${Build.DEVICE})")
            appendLine("Android: ${Build.VERSION.RELEASE} / API ${Build.VERSION.SDK_INT}")
            appendLine("Frame generation requested: ${prefs.frameGeneration}")
            appendLine("Live frame-generation override: ${if (FrameGenerationControl.isLiveDisabled(activity)) "suspended" else "not suspended"}")
            appendLine()
            appendLine("Live performance snapshot:")
            if (hasStats) {
                appendLine("FPS: ${number(stats[0])}")
                appendLine("Frame time: ${number(stats[4])} ms")
                appendLine("Render target: ${stats[2].toInt()} x ${stats[3].toInt()}")
                appendLine("Texture memory: ${number(stats[1])} MB")
                appendLine("Presented frames: ${stats[5].toLong()}")
            } else {
                appendLine("Native statistics unavailable.")
            }
            appendLine()
            appendLine("Renderer info:")
            appendLine(redact(renderer).takeLast(MAX_LOG_CHARS))
            appendLine()
            appendLine("Engine report (includes the renderer's current frame-generation status when available):")
            appendLine(redact(engine).takeLast(MAX_LOG_CHARS))
            appendLine()
            appendLine("Recent game log:")
            appendLine(redact(rawLog).takeLast(MAX_LOG_CHARS))
        }
    }
}
