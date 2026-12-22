package com.pes2017.recomp

import android.content.Context
import java.io.File

/** Live override for the pinned renderer's documented files/framegen_off switch. */
internal object FrameGenerationControl {
    private const val OFF_FILE = "framegen_off"

    private fun offFile(context: Context): File =
        File(context.getExternalFilesDir(null) ?: context.filesDir, OFF_FILE)

    fun isLiveDisabled(context: Context): Boolean = offFile(context).isFile

    /** A new game run starts from the saved Settings switch, not a stale A/B override. */
    fun resetForNewSession(context: Context) {
        runCatching { offFile(context).delete() }
    }

    /** The renderer polls the switch while running; true means the file state was updated. */
    fun setLiveEnabled(context: Context, enabled: Boolean): Boolean {
        val file = offFile(context)
        return try {
            if (enabled) {
                !file.exists() || file.delete()
            } else {
                file.parentFile?.let { if (!it.exists()) it.mkdirs() }
                file.exists() || file.createNewFile()
            }
        } catch (_: Exception) {
            false
        }
    }
}
