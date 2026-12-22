package com.pes2017.recomp

import android.content.Context
import org.json.JSONArray
import org.json.JSONObject

/** Small, app-private library of named graphics configurations. */
internal object GraphicsProfileStore {
    data class Snapshot(
        val sceneScalePercent: Int,
        val renderScale: Int,
        val multisampling: Boolean,
        val fsr: Boolean,
        val fpsLimit: Int,
        val heatScale: Boolean,
        val crowd: Boolean,
        val lowMemory: Boolean,
        val preset: String,
    )

    data class Profile(val name: String, val snapshot: Snapshot)

    enum class SaveResult { SAVED, FULL, INVALID_NAME, STORAGE_ERROR }

    private const val STORE = "pes17_graphics_profiles"
    private const val KEY_PROFILES = "profiles"
    const val MAX_PROFILES = 6
    const val MAX_NAME_LENGTH = 32

    private fun preferences(context: Context) =
        context.getSharedPreferences(STORE, Context.MODE_PRIVATE)

    fun list(context: Context): List<Profile> {
        val raw = preferences(context).getString(KEY_PROFILES, null) ?: return emptyList()
        return try {
            val array = JSONArray(raw)
            val result = ArrayList<Profile>()
            val names = HashSet<String>()
            for (index in 0 until array.length()) {
                val item = array.optJSONObject(index) ?: continue
                val name = item.optString("name").trim()
                val values = item.optJSONObject("settings") ?: continue
                if (name.isEmpty() || name.length > MAX_NAME_LENGTH || !names.add(name.lowercase())) continue
                result += Profile(name, normalize(
                    Snapshot(
                        sceneScalePercent = values.optInt("sceneScalePercent", 80),
                        renderScale = values.optInt("renderScale", 1),
                        multisampling = values.optBoolean("multisampling", false),
                        fsr = values.optBoolean("fsr", false),
                        fpsLimit = values.optInt("fpsLimit", 60),
                        heatScale = values.optBoolean("heatScale", true),
                        crowd = values.optBoolean("crowd", true),
                        lowMemory = values.optBoolean("lowMemory", false),
                        preset = values.optString("preset").take(32),
                    )
                ))
                if (result.size >= MAX_PROFILES) break
            }
            result
        } catch (_: Exception) {
            emptyList()
        }
    }

    fun save(context: Context, rawName: String, snapshot: Snapshot): SaveResult {
        val name = rawName.trim()
        if (name.isEmpty() || name.length > MAX_NAME_LENGTH || name.any { it.isISOControl() }) {
            return SaveResult.INVALID_NAME
        }
        val profiles = list(context).toMutableList()
        val existing = profiles.indexOfFirst { it.name.equals(name, ignoreCase = true) }
        val profile = Profile(name, normalize(snapshot))
        if (existing >= 0) {
            profiles[existing] = profile
        } else {
            if (profiles.size >= MAX_PROFILES) return SaveResult.FULL
            profiles += profile
        }
        return if (write(context, profiles)) SaveResult.SAVED else SaveResult.STORAGE_ERROR
    }

    fun delete(context: Context, name: String): Boolean {
        val profiles = list(context).toMutableList()
        val removed = profiles.removeAll { it.name.equals(name, ignoreCase = true) }
        return removed && write(context, profiles)
    }

    private fun normalize(value: Snapshot) = value.copy(
        sceneScalePercent = 50 + ((value.sceneScalePercent.coerceIn(50, 100) - 50) / 5) * 5,
        renderScale = value.renderScale.coerceIn(1, 3),
        fpsLimit = 30 + ((value.fpsLimit.coerceIn(30, 60) - 30) / 5) * 5,
        preset = value.preset.trim().take(32),
    )

    private fun write(context: Context, profiles: List<Profile>): Boolean {
        return try {
            val array = JSONArray()
            for (profile in profiles.take(MAX_PROFILES)) {
                val value = profile.snapshot
                val settings = JSONObject()
                    .put("sceneScalePercent", value.sceneScalePercent)
                    .put("renderScale", value.renderScale)
                    .put("multisampling", value.multisampling)
                    .put("fsr", value.fsr)
                    .put("fpsLimit", value.fpsLimit)
                    .put("heatScale", value.heatScale)
                    .put("crowd", value.crowd)
                    .put("lowMemory", value.lowMemory)
                    .put("preset", value.preset)
                array.put(JSONObject().put("name", profile.name).put("settings", settings))
            }
            preferences(context).edit().putString(KEY_PROFILES, array.toString()).commit()
        } catch (_: Exception) {
            false
        }
    }
}
