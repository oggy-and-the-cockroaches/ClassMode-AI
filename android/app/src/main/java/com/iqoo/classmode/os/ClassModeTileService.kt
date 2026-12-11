package com.iqoo.classmode.os

import android.app.NotificationManager
import android.content.Context
import android.content.Intent
import android.os.Build
import android.provider.Settings
import android.service.quicksettings.Tile
import android.service.quicksettings.TileService

/**
 * OS-level Quick Settings Tile for 1-tap ClassMode AI activation.
 * Toggles Focus/DND (when granted) and launches the Floating Smart Pill service.
 */
class ClassModeTileService : TileService() {

    override fun onStartListening() {
        super.onStartListening()
        qsTile?.let { tile ->
            tile.state = if (FloatingPillService.isRunning) Tile.STATE_ACTIVE else Tile.STATE_INACTIVE
            tile.subtitle = if (FloatingPillService.isRunning) "DND + Capture ON" else "Tap for ClassMode"
            tile.updateTile()
        }
    }

    override fun onClick() {
        super.onClick()
        val activating = !FloatingPillService.isRunning
        toggleDndIfPermitted(activating)

        val svcIntent = Intent(this, FloatingPillService::class.java)
        if (activating) {
            if (Settings.canDrawOverlays(this)) {
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                    startForegroundService(svcIntent)
                } else {
                    startService(svcIntent)
                }
            }
        } else {
            stopService(svcIntent)
        }

        qsTile?.let { tile ->
            tile.state = if (activating) Tile.STATE_ACTIVE else Tile.STATE_INACTIVE
            tile.subtitle = if (activating) "DND + Capture ON" else "Tap for ClassMode"
            tile.updateTile()
        }
    }

    private fun toggleDndIfPermitted(enable: Boolean) {
        val nm = getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        if (nm.isNotificationPolicyAccessGranted) {
            nm.setInterruptionFilter(
                if (enable) NotificationManager.INTERRUPTION_FILTER_PRIORITY
                else NotificationManager.INTERRUPTION_FILTER_ALL
            )
        }
    }
}
