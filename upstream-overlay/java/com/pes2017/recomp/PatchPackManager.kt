package com.pes2017.recomp

import android.content.Context
import android.net.Uri
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.io.FileInputStream
import java.io.FileOutputStream
import java.security.MessageDigest
import java.util.UUID
import java.util.zip.ZipFile

/**
 * Transactional, user-supplied asset patch packs.
 *
 * Packs contain patch.json plus payload files. Every payload declares source,
 * target and SHA-256. The manager stages and verifies every file before it
 * changes the game folder, backs up replaced files, and can restore one active
 * pack. Executables and default.xex are deliberately never patchable.
 */
internal object PatchPackManager {
    data class Result(val ok: Boolean, val message: String)

    private const val MAX_ARCHIVE_BYTES = 256L * 1024L * 1024L
    private const val MAX_TOTAL_BYTES = 512L * 1024L * 1024L
    private const val MAX_FILE_BYTES = 128L * 1024L * 1024L
    private const val MAX_FILES = 128
    private const val MAX_MANIFEST_BYTES = 256L * 1024L
    private val allowedExtensions = setOf(
        "cpk", "bin", "dat", "afs", "img", "dds", "png", "jpg", "jpeg", "webp",
        "fpk", "ftex", "awb", "acb", "str", "xml", "json", "txt", "ini", "cfg"
    )
    private val blockedExtensions = setOf("xex", "exe", "dll", "so", "elf", "apk", "dex", "jar", "class")

    private fun patchRoot(context: Context) = File(context.filesDir, "patches")
    private fun activeFile(context: Context) = File(patchRoot(context), "active.json")

    fun hasActive(context: Context): Boolean = readActive(context) != null

    fun status(context: Context): String {
        val active = readActive(context)
        if (active != null) {
            val count = active.optJSONArray("files")?.length() ?: 0
            return "Active patch: ${active.optString("name", "Unnamed")} ${active.optString("version")} · $count files. Restore originals before applying another pack."
        }
        val gamePath = Prefs(context).gameDirectory
        if (gamePath.isBlank()) return "Choose and install the supported game files before applying a patch pack."
        val game = File(gamePath)
        return if (game.isDirectory) {
            "No patch pack is active. Import a compatible asset-only ZIP; originals will be backed up before files change."
        } else {
            "Choose and install the supported game files before applying a patch pack."
        }
    }

    fun apply(context: Context, uri: Uri): Result {
        val prefs = Prefs(context)
        if (prefs.gameDirectory.isBlank()) return Result(false, "Choose and install the supported game files before applying a patch pack.")
        val gameRoot = try { File(prefs.gameDirectory).canonicalFile } catch (_: Exception) { return Result(false, "The installed game folder is unavailable.") }
        if (!gameRoot.isDirectory) return Result(false, "The installed game folder is unavailable.")
        if (activeFile(context).exists()) return Result(false, "Restore the active patch pack before applying another one.")

        val stageRoot = File(context.cacheDir, "patch-stage-${UUID.randomUUID()}")
        val archive = File(stageRoot, "incoming.zip")
        var backupRoot: File? = null
        try {
            if (!stageRoot.mkdirs()) throw IllegalStateException("Could not create patch staging folder.")
            context.contentResolver.openInputStream(uri)?.use { input ->
                FileOutputStream(archive).use { output ->
                    val buffer = ByteArray(64 * 1024)
                    var total = 0L
                    while (true) {
                        val read = input.read(buffer)
                        if (read < 0) break
                        total += read
                        if (total > MAX_ARCHIVE_BYTES) throw IllegalArgumentException("Patch ZIP is larger than 256 MB.")
                        output.write(buffer, 0, read)
                    }
                }
            } ?: throw IllegalArgumentException("The selected ZIP could not be opened.")

            ZipFile(archive).use { zip ->
                val manifestEntry = zip.getEntry("patch.json")
                    ?: throw IllegalArgumentException("The ZIP must contain patch.json at its root.")
                if (manifestEntry.size < 0 || manifestEntry.size > MAX_MANIFEST_BYTES) {
                    throw IllegalArgumentException("patch.json is too large or has an unknown size.")
                }
                val manifestText = zip.getInputStream(manifestEntry).bufferedReader(Charsets.UTF_8).use { it.readText() }
                val manifest = JSONObject(manifestText)
                if (manifest.optInt("format", -1) != 1) throw IllegalArgumentException("Unsupported patch format. Expected format 1.")
                val name = manifest.optString("name").trim().take(80)
                val version = manifest.optString("version").trim().take(32)
                if (name.isEmpty() || version.isEmpty()) throw IllegalArgumentException("The patch name and version are required.")
                val declared = manifest.optJSONArray("files") ?: throw IllegalArgumentException("The patch manifest has no files array.")
                if (declared.length() !in 1..MAX_FILES) throw IllegalArgumentException("A patch must contain 1 to $MAX_FILES files.")

                data class Staged(
                    val source: String,
                    val target: String,
                    val file: File,
                    val hash: String,
                    val baseHash: String,
                )
                val staged = ArrayList<Staged>(declared.length())
                val targetSet = HashSet<String>()
                var totalUnpacked = 0L
                for (index in 0 until declared.length()) {
                    val item = declared.optJSONObject(index) ?: throw IllegalArgumentException("Invalid file entry #${index + 1}.")
                    val source = safeRelative(item.optString("source"))
                    val target = safeRelative(item.optString("target"))
                    validateAssetTarget(target)
                    if (!targetSet.add(target.lowercase())) throw IllegalArgumentException("The patch declares the same target more than once: $target")
                    val expectedHash = item.optString("sha256").lowercase()
                    if (!expectedHash.matches(Regex("[0-9a-f]{64}"))) throw IllegalArgumentException("A valid payload SHA-256 is required for $source.")
                    val expectedBaseHash = item.optString("baseSha256").lowercase()
                    if (expectedBaseHash != "absent" && !expectedBaseHash.matches(Regex("[0-9a-f]{64}"))) {
                        throw IllegalArgumentException("A valid baseSha256 (or \"absent\" for a new file) is required for $target.")
                    }
                    val entry = zip.getEntry(source) ?: throw IllegalArgumentException("The ZIP is missing payload: $source")
                    if (entry.isDirectory) throw IllegalArgumentException("A payload must be a file: $source")
                    if (entry.size > MAX_FILE_BYTES) throw IllegalArgumentException("A patch file exceeds 128 MB: $source")

                    val stagedFile = File(stageRoot, "payload-$index")
                    val digest = MessageDigest.getInstance("SHA-256")
                    var fileBytes = 0L
                    zip.getInputStream(entry).use { input ->
                        FileOutputStream(stagedFile).use { output ->
                            val buffer = ByteArray(64 * 1024)
                            while (true) {
                                val read = input.read(buffer)
                                if (read < 0) break
                                fileBytes += read
                                totalUnpacked += read
                                if (fileBytes > MAX_FILE_BYTES || totalUnpacked > MAX_TOTAL_BYTES) {
                                    throw IllegalArgumentException("Patch payload exceeds the size limit.")
                                }
                                digest.update(buffer, 0, read)
                                output.write(buffer, 0, read)
                            }
                        }
                    }
                    val actualHash = digest.digest().joinToString("") { (it.toInt() and 0xff).toString(16).padStart(2, '0') }
                    if (actualHash != expectedHash) throw IllegalArgumentException("SHA-256 check failed for $source.")
                    staged += Staged(source, target, stagedFile, actualHash, expectedBaseHash)
                }

                // Resolve every destination before writing anything. Canonical paths prevent traversal
                // and symlink escapes outside the installed game folder.
                val destinations = staged.map { entry ->
                    val target = File(gameRoot, entry.target).canonicalFile
                    val rootPrefix = gameRoot.path.trimEnd(File.separatorChar) + File.separator
                    if (!target.path.startsWith(rootPrefix)) throw IllegalArgumentException("Patch target escapes the game folder: ${entry.target}")
                    if (target.exists() && !target.isFile) throw IllegalArgumentException("Patch target is not a regular file: ${entry.target}")
                    val existed = target.isFile
                    if (existed && entry.baseHash == "absent") {
                        throw IllegalArgumentException("The patch expects ${entry.target} to be new, but it already exists.")
                    }
                    if (!existed && entry.baseHash != "absent") {
                        throw IllegalArgumentException("The patch expects an existing base file at ${entry.target}, but none was found.")
                    }
                    if (existed && sha256(target) != entry.baseHash) {
                        throw IllegalArgumentException("The installed base file does not match the patch's expected SHA-256: ${entry.target}")
                    }
                    entry to target
                }

                val backupId = "backup-${UUID.randomUUID()}"
                backupRoot = File(patchRoot(context), backupId)
                if (!backupRoot.mkdirs()) throw IllegalStateException("Could not create the backup folder.")
                val metadataFiles = JSONArray()
                for ((entry, target) in destinations) {
                    val existed = target.isFile
                    if (existed) {
                        val backup = File(backupRoot, entry.target)
                        backup.parentFile?.mkdirs()
                        target.copyTo(backup, overwrite = true)
                    }
                    metadataFiles.put(
                        JSONObject()
                            .put("target", entry.target)
                            .put("existed", existed)
                            .put("sha256", entry.hash)
                            .put("baseSha256", entry.baseHash)
                    )
                }

                val root = patchRoot(context)
                if (!root.exists() && !root.mkdirs()) throw IllegalStateException("Could not create patch storage.")
                val active = JSONObject()
                    .put("format", 1)
                    .put("name", name)
                    .put("version", version)
                    .put("gameRoot", gameRoot.path)
                    .put("backupDir", backupId)
                    .put("files", metadataFiles)
                // Write the rollback journal only after every original has been backed up.
                writeAtomic(activeFile(context), active.toString(2))

                try {
                    for ((entry, target) in destinations) {
                        target.parentFile?.let { if (!it.exists() && !it.mkdirs()) throw IllegalStateException("Could not create folder for ${entry.target}") }
                        val temp = File(target.parentFile, ".${target.name}.patch-${UUID.randomUUID()}")
                        entry.file.inputStream().use { input ->
                            FileOutputStream(temp).use { output -> input.copyTo(output) }
                        }
                        if (target.exists() && !target.delete()) {
                            temp.delete()
                            throw IllegalStateException("Could not replace ${entry.target}")
                        }
                        if (!temp.renameTo(target)) {
                            temp.delete()
                            throw IllegalStateException("Could not finish writing ${entry.target}")
                        }
                    }
                } catch (error: Throwable) {
                    val rollback = restoreFromJournal(context, active, requireSameGameRoot = true, protectModifiedFiles = false)
                    if (rollback.ok) {
                        activeFile(context).delete()
                        backupRoot.deleteRecursively()
                    }
                    throw IllegalStateException(
                        if (rollback.ok) "Patch failed and the original files were restored: ${error.message}"
                        else "Patch failed; rollback also needs attention: ${error.message}. ${rollback.message}"
                    )
                }
                return Result(true, "Applied $name $version. Original files are backed up and can be restored from Patch Manager.")
            }
        } catch (error: Throwable) {
            return Result(false, error.message ?: "Patch import failed.")
        } finally {
            stageRoot.deleteRecursively()
        }
    }

    fun verifyActive(context: Context): Result {
        val active = readActive(context) ?: return Result(false, "No active patch pack to verify.")
        return try {
            val gameRoot = File(Prefs(context).gameDirectory).canonicalFile
            val savedRoot = File(active.getString("gameRoot")).canonicalFile
            if (gameRoot.path != savedRoot.path) {
                throw IllegalStateException("The currently selected game folder differs from the one patched.")
            }
            val files = active.getJSONArray("files")
            val modified = ArrayList<String>()
            val missing = ArrayList<String>()
            var verified = 0
            for (index in 0 until files.length()) {
                val item = files.getJSONObject(index)
                val relative = safeRelative(item.getString("target"))
                validateAssetTarget(relative)
                val target = File(gameRoot, relative).canonicalFile
                val rootPrefix = gameRoot.path.trimEnd(File.separatorChar) + File.separator
                if (!target.path.startsWith(rootPrefix)) {
                    throw IllegalStateException("Unsafe integrity-check target: $relative")
                }
                val expectedHash = item.optString("sha256").lowercase()
                if (!expectedHash.matches(Regex("[0-9a-f]{64}"))) {
                    throw IllegalStateException("Invalid patch journal hash for $relative.")
                }
                when {
                    !target.exists() -> missing += relative
                    !target.isFile || sha256(target) != expectedHash -> modified += relative
                    else -> verified++
                }
            }
            if (modified.isEmpty() && missing.isEmpty()) {
                Result(true, "Integrity OK: " + verified + " patched files match their recorded SHA-256.")
            } else {
                val findings = ArrayList<String>()
                if (modified.isNotEmpty()) findings += "modified: " + modified.take(3).joinToString(", ")
                if (missing.isNotEmpty()) findings += "missing: " + missing.take(3).joinToString(", ")
                Result(
                    false,
                    "Integrity check found " + findings.joinToString("; ") +
                        ". Restore will not overwrite modified files; missing files can be recovered from backups."
                )
            }
        } catch (error: Throwable) {
            Result(false, error.message ?: "Patch integrity check failed.")
        }
    }

    fun restore(context: Context): Result {
        val active = readActive(context) ?: return Result(false, "No active patch pack to restore.")
        val result = restoreFromJournal(context, active, requireSameGameRoot = true, protectModifiedFiles = true)
        if (result.ok) {
            activeFile(context).delete()
            val backupName = active.optString("backupDir")
            if (backupName.isNotBlank()) File(patchRoot(context), backupName).deleteRecursively()
        }
        return result
    }

    private fun restoreFromJournal(
        context: Context,
        active: JSONObject,
        requireSameGameRoot: Boolean,
        protectModifiedFiles: Boolean,
    ): Result {
        return try {
            val gameRoot = File(Prefs(context).gameDirectory).canonicalFile
            val savedRoot = File(active.getString("gameRoot")).canonicalFile
            if (requireSameGameRoot && gameRoot.path != savedRoot.path) {
                throw IllegalStateException("The currently selected game folder differs from the one patched. Re-select the original folder before restoring.")
            }
            val backupRoot = File(patchRoot(context), active.getString("backupDir")).canonicalFile
            val patchBase = patchRoot(context).canonicalFile.path + File.separator
            if (!backupRoot.path.startsWith(patchBase)) throw IllegalStateException("Invalid backup location.")
            val files = active.getJSONArray("files")
            val restoreItems = ArrayList<Triple<File, Boolean, File?>>()
            for (index in 0 until files.length()) {
                val item = files.getJSONObject(index)
                val relative = safeRelative(item.getString("target"))
                validateAssetTarget(relative)
                val target = File(gameRoot, relative).canonicalFile
                val rootPrefix = gameRoot.path.trimEnd(File.separatorChar) + File.separator
                if (!target.path.startsWith(rootPrefix)) throw IllegalStateException("Unsafe restore target: $relative")
                if (protectModifiedFiles && target.exists()) {
                    val expectedPatchHash = item.optString("sha256").lowercase()
                    if (!target.isFile || !expectedPatchHash.matches(Regex("[0-9a-f]{64}")) ||
                        sha256(target) != expectedPatchHash
                    ) {
                        throw IllegalStateException(
                            "Restore blocked: " + relative +
                                " has changed since patch installation. Back up the edited file and move it out of the game folder, then retry."
                        )
                    }
                }
                val existed = item.getBoolean("existed")
                val backup = if (existed) File(backupRoot, relative).canonicalFile else null
                if (backup != null && (!backup.path.startsWith(backupRoot.path + File.separator) || !backup.isFile)) {
                    throw IllegalStateException("A required backup is missing for $relative.")
                }
                restoreItems += Triple(target, existed, backup)
            }
            for ((target, existed, backup) in restoreItems) {
                if (existed) {
                    target.parentFile?.let { if (!it.exists() && !it.mkdirs()) throw IllegalStateException("Could not recreate ${target.parent}") }
                    val temp = File(target.parentFile, ".${target.name}.restore-${UUID.randomUUID()}")
                    backup!!.inputStream().use { input -> FileOutputStream(temp).use { output -> input.copyTo(output) } }
                    if (target.exists() && !target.delete()) {
                        temp.delete()
                        throw IllegalStateException("Could not restore ${target.name}")
                    }
                    if (!temp.renameTo(target)) {
                        temp.delete()
                        throw IllegalStateException("Could not finish restoring ${target.name}")
                    }
                } else if (target.exists() && !target.delete()) {
                    throw IllegalStateException("Could not remove newly installed file ${target.name}")
                }
            }
            Result(true, "Original game files restored.")
        } catch (error: Throwable) {
            Result(false, error.message ?: "Restore failed.")
        }
    }

    private fun sha256(file: File): String {
        val digest = MessageDigest.getInstance("SHA-256")
        FileInputStream(file).use { input ->
            val buffer = ByteArray(64 * 1024)
            while (true) {
                val read = input.read(buffer)
                if (read < 0) break
                digest.update(buffer, 0, read)
            }
        }
        return digest.digest().joinToString("") { (it.toInt() and 0xff).toString(16).padStart(2, '0') }
    }

    private fun safeRelative(value: String): String {
        val path = value.trim().replace('\\', '/')
        if (path.isEmpty() || path.startsWith("/") || path.matches(Regex("^[A-Za-z]:.*"))) {
            throw IllegalArgumentException("Absolute or empty paths are not allowed.")
        }
        val parts = path.split('/')
        if (parts.any { it.isBlank() || it == "." || it == ".." || it.any { ch -> ch.code < 32 } }) {
            throw IllegalArgumentException("Unsafe relative path: $value")
        }
        return parts.joinToString("/")
    }

    private fun validateAssetTarget(target: String) {
        if (target.substringAfterLast('/').equals("default.xex", ignoreCase = true)) {
            throw IllegalArgumentException("Patches may not replace default.xex.")
        }
        val extension = target.substringAfterLast('.', "").lowercase()
        if (extension in blockedExtensions || extension !in allowedExtensions) {
            throw IllegalArgumentException("Only known game data/assets can be patched: $target")
        }
    }

    private fun readActive(context: Context): JSONObject? = try {
        activeFile(context).takeIf { it.isFile }?.readText(Charsets.UTF_8)?.let(::JSONObject)
    } catch (_: Throwable) {
        null
    }

    private fun writeAtomic(target: File, text: String) {
        target.parentFile?.mkdirs()
        val temp = File(target.parentFile, target.name + ".tmp")
        temp.writeText(text, Charsets.UTF_8)
        if (target.exists() && !target.delete()) throw IllegalStateException("Could not update patch state.")
        if (!temp.renameTo(target)) {
            temp.delete()
            throw IllegalStateException("Could not save patch state.")
        }
    }
}
