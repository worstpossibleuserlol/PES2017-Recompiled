package com.pes2017.recomp

import android.content.Intent
import android.os.Bundle
import android.widget.Button
import android.widget.TextView
import android.widget.Toast
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AlertDialog
import androidx.appcompat.app.AppCompatActivity
import kotlin.concurrent.thread

class PatchManagerActivity : AppCompatActivity() {
    private lateinit var status: TextView
    private lateinit var importButton: Button
    private lateinit var verifyButton: Button
    private lateinit var restoreButton: Button

    private val openPatch = registerForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) importPatch(uri)
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_patches)
        findViewById<android.view.View>(R.id.back_button).setOnClickListener { finish() }
        status = findViewById(R.id.patch_status)
        importButton = findViewById(R.id.patch_import)
        verifyButton = findViewById(R.id.patch_verify)
        restoreButton = findViewById(R.id.patch_restore)
        importButton.setOnClickListener {
            openPatch.launch(arrayOf("application/zip", "application/octet-stream"))
        }
        verifyButton.setOnClickListener { verifyPatch() }
        restoreButton.setOnClickListener {
            AlertDialog.Builder(this)
                .setTitle(R.string.patch_restore_title)
                .setMessage(R.string.patch_restore_confirm)
                .setNegativeButton(R.string.cancel, null)
                .setPositiveButton(R.string.patch_restore) { _, _ -> restorePatch() }
                .show()
        }
        refreshState()
    }

    private fun refreshState(message: String? = null) {
        status.text = message ?: PatchPackManager.status(this)
        verifyButton.isEnabled = getSharedActiveState()
        restoreButton.isEnabled = getSharedActiveState()
    }

    private fun getSharedActiveState(): Boolean =
        PatchPackManager.hasActive(this)

    private fun importPatch(uri: android.net.Uri) {
        setBusy(true)
        thread(name = "pes-patch-import") {
            val result = PatchPackManager.apply(this, uri)
            runOnUiThread {
                setBusy(false)
                refreshState(result.message)
                Toast.makeText(this, result.message, Toast.LENGTH_LONG).show()
                if (!result.ok) refreshState()
            }
        }
    }

    private fun verifyPatch() {
        setBusy(true)
        thread(name = "pes-patch-verify") {
            val result = PatchPackManager.verifyActive(this)
            runOnUiThread {
                setBusy(false)
                refreshState(result.message)
                Toast.makeText(this, result.message, Toast.LENGTH_LONG).show()
            }
        }
    }

    private fun restorePatch() {
        setBusy(true)
        thread(name = "pes-patch-restore") {
            val result = PatchPackManager.restore(this)
            runOnUiThread {
                setBusy(false)
                refreshState(result.message)
                Toast.makeText(this, result.message, Toast.LENGTH_LONG).show()
                if (!result.ok) refreshState()
            }
        }
    }

    private fun setBusy(busy: Boolean) {
        importButton.isEnabled = !busy
        verifyButton.isEnabled = !busy && getSharedActiveState()
        restoreButton.isEnabled = !busy && getSharedActiveState()
    }
}
