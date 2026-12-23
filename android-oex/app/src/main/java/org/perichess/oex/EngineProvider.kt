package org.perichess.oex

import android.content.ContentProvider
import android.content.ContentValues
import android.content.res.AssetFileDescriptor
import android.database.Cursor
import android.net.Uri
import android.os.ParcelFileDescriptor
import java.io.File
import java.io.FileNotFoundException

/**
 * OEX provider: makes the ABI-specific executable in nativeLibraryDir
 * available to compatible chess GUIs through content:// URIs.
 */
class EngineProvider : ContentProvider() {
    override fun onCreate(): Boolean = true

    override fun getType(uri: Uri): String = "application/x-chess-engine"

    override fun openAssetFile(uri: Uri, mode: String): AssetFileDescriptor {
        if (mode != "r") throw FileNotFoundException("Engine is read-only")
        val fileName = uri.lastPathSegment
            ?: throw FileNotFoundException("Missing engine filename")
        if (fileName != ENGINE_FILE) throw FileNotFoundException("Unknown engine")
        val context = context ?: throw FileNotFoundException("Provider unavailable")
        val engine = File(context.applicationInfo.nativeLibraryDir, ENGINE_FILE)
        if (!engine.isFile || !engine.canRead()) {
            throw FileNotFoundException("PeriChess binary is not installed for this CPU architecture")
        }
        val descriptor = ParcelFileDescriptor.open(engine, ParcelFileDescriptor.MODE_READ_ONLY)
        return AssetFileDescriptor(descriptor, 0, AssetFileDescriptor.UNKNOWN_LENGTH)
    }

    override fun query(
        uri: Uri, projection: Array<out String>?, selection: String?,
        selectionArgs: Array<out String>?, sortOrder: String?
    ): Cursor? = throw UnsupportedOperationException("OEX provider does not support query")

    override fun insert(uri: Uri, values: ContentValues?): Uri? =
        throw UnsupportedOperationException("OEX provider is read-only")

    override fun update(
        uri: Uri, values: ContentValues?, selection: String?,
        selectionArgs: Array<out String>?
    ): Int = throw UnsupportedOperationException("OEX provider is read-only")

    override fun delete(uri: Uri, selection: String?, selectionArgs: Array<out String>?): Int =
        throw UnsupportedOperationException("OEX provider is read-only")

    companion object {
        private const val ENGINE_FILE = "libperichess.so"
    }
}
