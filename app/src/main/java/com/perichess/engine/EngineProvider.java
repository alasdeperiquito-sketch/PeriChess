package com.perichess.engine;

import android.content.ContentProvider;
import android.content.ContentValues;
import android.content.res.AssetFileDescriptor;
import android.database.Cursor;
import android.net.Uri;
import android.os.ParcelFileDescriptor;

import java.io.File;
import java.io.FileNotFoundException;

public final class EngineProvider extends ContentProvider {
    private static final String MIME_TYPE = "application/x-chess-engine";

    @Override
    public boolean onCreate() {
        return true;
    }

    @Override
    public AssetFileDescriptor openAssetFile(Uri uri, String mode)
            throws FileNotFoundException {
        if (getContext() == null) {
            throw new FileNotFoundException("Engine context unavailable");
        }
        String fileName = uri.getLastPathSegment();
        if (!"libperichess.so".equals(fileName)) {
            throw new FileNotFoundException("Unknown engine: " + fileName);
        }

        File engine = new File(getContext().getApplicationInfo().nativeLibraryDir, fileName);
        if (!engine.isFile()) {
            throw new FileNotFoundException("Engine binary not installed: " + engine);
        }
        ParcelFileDescriptor descriptor = ParcelFileDescriptor.open(
                engine, ParcelFileDescriptor.MODE_READ_ONLY);
        return new AssetFileDescriptor(
                descriptor, 0, AssetFileDescriptor.UNKNOWN_LENGTH);
    }

    @Override
    public String getType(Uri uri) {
        return MIME_TYPE;
    }

    @Override
    public Cursor query(Uri uri, String[] projection, String selection,
                        String[] selectionArgs, String sortOrder) {
        return null;
    }

    @Override
    public Uri insert(Uri uri, ContentValues values) {
        throw new UnsupportedOperationException("Read-only engine provider");
    }

    @Override
    public int delete(Uri uri, String selection, String[] selectionArgs) {
        throw new UnsupportedOperationException("Read-only engine provider");
    }

    @Override
    public int update(Uri uri, ContentValues values, String selection,
                      String[] selectionArgs) {
        throw new UnsupportedOperationException("Read-only engine provider");
    }
}
