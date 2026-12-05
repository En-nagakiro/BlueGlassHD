# -*- coding: utf-8 -*-
"""
Deterministic, idempotent patcher for Ren'Py 8.6.x RAPT PythonSDLActivity.java.

Injects Contract B (Android SAF File Picker & Storage Bridge) and Contract C
(On-Device Raw Tsukihime Image/SPB Conversion Bridge) into
`org.renpy.android.PythonSDLActivity`:
  Contract B:
  - public static boolean bghdOpenPackPicker()
  - public static String  bghdGetPickerState()
  - public static String  bghdGetPickedName()
  - public static long    bghdGetPickedSize()
  - public static int     bghdDetachPickedFd()
  - public static String  bghdGetPickerError()
  - public static void    bghdClearPickerState()
  - public static long    bghdGetAvailableStorageBytes()
  Contract C:
  - public static int     bghdConvertImageToWebp(String inPath, String outPath, int maxW, int maxH, int quality, boolean lossless)
  - public static int     bghdSplitNscripterAlphaToWebp(String inPath, String outPath, int quality, boolean lossless)
  - public static int     bghdMakePortraitPng(String inPath, String outPath, int tw, int th, float heightZoom)
  - public static int     bghdMakeSimpleTitleWebp(String inPath, String outPath, int quality)
  - public static int     bghdMakeTitleArtSet(String inPath, String outMainWebp, String outEclipseMoonPng, String outEclipseKanjiPng, int quality)
  - public static int     bghdDecompressSpb(String inPath, String outPath)

Also intercepts requestCode == 42101 in onActivityResult(...) BEFORE Ren'Py's
stock Log.v(..., resultData.toString()) call (which NPEs when resultData is null
on RESULT_CANCELED) and makes the stock log line null-safe.
"""

import argparse
import os
import re
import sys

IMPORTS_BEGIN = "// === BGHD SAF IMPORTS BEGIN ==="
IMPORTS_END = "// === BGHD SAF IMPORTS END ==="
BRIDGE_BEGIN = "    // === BGHD SAF BRIDGE BEGIN ==="
BRIDGE_END = "    // === BGHD SAF BRIDGE END ==="
HOOK_BEGIN = "        // === BGHD SAF RESULT HOOK BEGIN ==="
HOOK_END = "        // === BGHD SAF RESULT HOOK END ==="

IMPORTS_BLOCK = f"""{IMPORTS_BEGIN}
import android.database.Cursor;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.PorterDuff;
import android.graphics.PorterDuffXfermode;
import android.graphics.RectF;
import android.os.ParcelFileDescriptor;
import android.os.StatFs;
import android.provider.OpenableColumns;
import java.util.Arrays;
import java.util.Random;
{IMPORTS_END}
"""

BRIDGE_BLOCK = f"""{BRIDGE_BEGIN}
    private static final int BGHD_PICK_PACK_REQUEST = 42101;
    private static final Object BGHD_LOCK = new Object();

    private static String sBghdPickerState = "idle";
    private static Uri sBghdPickedUri = null;
    private static String sBghdPickedName = "";
    private static long sBghdPickedSize = -1L;
    private static String sBghdPickerError = "";

    public static boolean bghdOpenPackPicker() {{
        final PythonSDLActivity act = mActivity;
        if (act == null) {{
            synchronized (BGHD_LOCK) {{
                sBghdPickerState = "error";
                sBghdPickedUri = null;
                sBghdPickedName = "";
                sBghdPickedSize = -1L;
                sBghdPickerError = "PythonSDLActivity.mActivity is null";
            }}
            return false;
        }}

        synchronized (BGHD_LOCK) {{
            sBghdPickerState = "picking";
            sBghdPickedUri = null;
            sBghdPickedName = "";
            sBghdPickedSize = -1L;
            sBghdPickerError = "";
        }}

        act.runOnUiThread(new Runnable() {{
            @Override
            public void run() {{
                try {{
                    Intent intent = new Intent(Intent.ACTION_OPEN_DOCUMENT);
                    intent.addCategory(Intent.CATEGORY_OPENABLE);
                    intent.setType("*/*");
                    intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                    act.startActivityForResult(intent, BGHD_PICK_PACK_REQUEST);
                }} catch (Exception e) {{
                    Log.e("PythonSDLActivity", "bghdOpenPackPicker failed", e);
                    synchronized (BGHD_LOCK) {{
                        sBghdPickerState = "error";
                        sBghdPickedUri = null;
                        sBghdPickedName = "";
                        sBghdPickedSize = -1L;
                        sBghdPickerError = e.toString();
                    }}
                }}
            }}
        }});

        return true;
    }}

    public static String bghdGetPickerState() {{
        synchronized (BGHD_LOCK) {{
            return sBghdPickerState;
        }}
    }}

    public static String bghdGetPickedName() {{
        synchronized (BGHD_LOCK) {{
            return sBghdPickedName != null ? sBghdPickedName : "";
        }}
    }}

    public static long bghdGetPickedSize() {{
        synchronized (BGHD_LOCK) {{
            return sBghdPickedSize;
        }}
    }}

    public static int bghdDetachPickedFd() {{
        final PythonSDLActivity act = mActivity;
        final Uri uri;
        synchronized (BGHD_LOCK) {{
            uri = sBghdPickedUri;
        }}

        if (act == null || uri == null) {{
            synchronized (BGHD_LOCK) {{
                sBghdPickerState = "error";
                sBghdPickerError = "No picked document URI available";
            }}
            return -1;
        }}

        try {{
            ParcelFileDescriptor pfd = act.getContentResolver().openFileDescriptor(uri, "r");
            if (pfd == null) {{
                synchronized (BGHD_LOCK) {{
                    sBghdPickerState = "error";
                    sBghdPickerError = "openFileDescriptor returned null";
                }}
                return -1;
            }}
            return pfd.detachFd();
        }} catch (Exception e) {{
            Log.e("PythonSDLActivity", "bghdDetachPickedFd failed", e);
            synchronized (BGHD_LOCK) {{
                sBghdPickerState = "error";
                sBghdPickerError = e.toString();
            }}
            return -1;
        }}
    }}

    public static String bghdGetPickerError() {{
        synchronized (BGHD_LOCK) {{
            return sBghdPickerError != null ? sBghdPickerError : "";
        }}
    }}

    public static void bghdClearPickerState() {{
        synchronized (BGHD_LOCK) {{
            sBghdPickerState = "idle";
            sBghdPickedUri = null;
            sBghdPickedName = "";
            sBghdPickedSize = -1L;
            sBghdPickerError = "";
        }}
    }}

    public static long bghdGetAvailableStorageBytes() {{
        final PythonSDLActivity act = mActivity;
        if (act == null) {{
            return -1L;
        }}
        try {{
            File dir = act.getFilesDir();
            if (dir == null) {{
                return -1L;
            }}
            StatFs stat = new StatFs(dir.getAbsolutePath());
            return stat.getAvailableBytes();
        }} catch (Exception e) {{
            Log.e("PythonSDLActivity", "bghdGetAvailableStorageBytes failed", e);
            return -1L;
        }}
    }}

    private void bghdHandlePackPickerResult(int resultCode, Intent resultData) {{
        if (resultCode == Activity.RESULT_CANCELED) {{
            synchronized (BGHD_LOCK) {{
                sBghdPickedUri = null;
                sBghdPickedName = "";
                sBghdPickedSize = -1L;
                sBghdPickerError = "";
                sBghdPickerState = "cancelled";
            }}
            return;
        }}

        if (resultCode != Activity.RESULT_OK || resultData == null || resultData.getData() == null) {{
            synchronized (BGHD_LOCK) {{
                sBghdPickedUri = null;
                sBghdPickedName = "";
                sBghdPickedSize = -1L;
                sBghdPickerError = "Picker returned no file (resultCode=" + resultCode + ")";
                sBghdPickerState = "error";
            }}
            return;
        }}

        Uri uri = resultData.getData();
        String displayName = "";
        long fileSize = -1L;

        Cursor cursor = null;
        try {{
            cursor = getContentResolver().query(
                uri,
                new String[] {{ OpenableColumns.DISPLAY_NAME, OpenableColumns.SIZE }},
                null,
                null,
                null
            );
            if (cursor != null && cursor.moveToFirst()) {{
                int nameIdx = cursor.getColumnIndex(OpenableColumns.DISPLAY_NAME);
                if (nameIdx >= 0 && !cursor.isNull(nameIdx)) {{
                    displayName = cursor.getString(nameIdx);
                }}
                int sizeIdx = cursor.getColumnIndex(OpenableColumns.SIZE);
                if (sizeIdx >= 0 && !cursor.isNull(sizeIdx)) {{
                    fileSize = cursor.getLong(sizeIdx);
                }}
            }}
        }} catch (Exception e) {{
            Log.w("PythonSDLActivity", "Failed to query OpenableColumns for " + uri, e);
        }} finally {{
            if (cursor != null) {{
                try {{
                    cursor.close();
                }} catch (Exception ignored) {{
                }}
            }}
        }}

        if (displayName == null || displayName.isEmpty()) {{
            String seg = uri.getLastPathSegment();
            displayName = seg != null ? seg : "selected_pack.bghd.zip";
        }}

        synchronized (BGHD_LOCK) {{
            sBghdPickedUri = uri;
            sBghdPickedName = displayName;
            sBghdPickedSize = fileSize;
            sBghdPickerError = "";
            sBghdPickerState = "ready";
        }}
        Log.i("PythonSDLActivity", "BGHD SAF picked: " + displayName + " (" + fileSize + " bytes)");
    }}
""" + r"""
    // === BGHD CONTRACT C IMAGE & SPB HELPERS ===

    @SuppressWarnings("deprecation")
    private static Bitmap.CompressFormat bghdWebpFormat(boolean lossless) {
        if (Build.VERSION.SDK_INT >= 30) {
            return lossless ? Bitmap.CompressFormat.WEBP_LOSSLESS : Bitmap.CompressFormat.WEBP_LOSSY;
        }
        return Bitmap.CompressFormat.WEBP;
    }

    private static int bghdWriteBitmap(Bitmap bm, String outPath, Bitmap.CompressFormat fmt, int quality) {
        if (bm == null || outPath == null || outPath.isEmpty()) {
            return -1;
        }
        File outFile = new File(outPath);
        File parent = outFile.getParentFile();
        if (parent != null && !parent.exists()) {
            parent.mkdirs();
        }
        FileOutputStream fos = null;
        try {
            fos = new FileOutputStream(outFile);
            boolean ok = bm.compress(fmt, quality, fos);
            fos.flush();
            fos.close();
            fos = null;
            if (!ok) {
                return -1;
            }
            long len = outFile.length();
            return (len > 0 && len <= Integer.MAX_VALUE) ? (int) len : -1;
        } catch (Exception e) {
            Log.e("PythonSDLActivity", "bghdWriteBitmap failed: " + outPath, e);
            return -1;
        } finally {
            if (fos != null) {
                try {
                    fos.close();
                } catch (Exception ignored) {
                }
            }
        }
    }

    public static int bghdConvertImageToWebp(
            String inPath, String outPath, int maxW, int maxH, int quality, boolean lossless) {
        if (inPath == null || inPath.isEmpty() || outPath == null || outPath.isEmpty()) {
            return -1;
        }
        Bitmap src = null;
        Bitmap scaled = null;
        try {
            BitmapFactory.Options opts = new BitmapFactory.Options();
            opts.inScaled = false;
            opts.inPreferredConfig = Bitmap.Config.ARGB_8888;
            src = BitmapFactory.decodeFile(inPath, opts);
            if (src == null) {
                return -1;
            }
            Bitmap target = src;
            int w = src.getWidth();
            int h = src.getHeight();
            if (maxW > 0 && maxH > 0 && w > 0 && h > 0) {
                double sx = (double) maxW / (double) w;
                double sy = (double) maxH / (double) h;
                double scale = Math.min(sx, sy);
                if (scale < 1.0) {
                    int nw = Math.max(1, (int) Math.round(w * scale));
                    int nh = Math.max(1, (int) Math.round(h * scale));
                    scaled = Bitmap.createScaledBitmap(src, nw, nh, true);
                    target = scaled;
                }
            }
            int q = Math.max(0, Math.min(100, quality));
            if (lossless && Build.VERSION.SDK_INT < 30) {
                q = 100;
            }
            return bghdWriteBitmap(target, outPath, bghdWebpFormat(lossless), q);
        } catch (Throwable t) {
            Log.e("PythonSDLActivity", "bghdConvertImageToWebp failed: " + inPath, t);
            return -1;
        } finally {
            if (scaled != null && scaled != src) {
                scaled.recycle();
            }
            if (src != null) {
                src.recycle();
            }
        }
    }

    public static int bghdSplitNscripterAlphaToWebp(
            String inPath, String outPath, int quality, boolean lossless) {
        if (inPath == null || inPath.isEmpty() || outPath == null || outPath.isEmpty()) {
            return -1;
        }
        Bitmap src = null;
        Bitmap out = null;
        try {
            BitmapFactory.Options opts = new BitmapFactory.Options();
            opts.inScaled = false;
            opts.inPreferredConfig = Bitmap.Config.ARGB_8888;
            opts.inPremultiplied = false;
            src = BitmapFactory.decodeFile(inPath, opts);
            if (src == null) {
                return -1;
            }
            int w = src.getWidth();
            int h = src.getHeight();
            int half = w / 2;
            if (half <= 0 || h <= 0) {
                return -1;
            }
            int[] srcPx = new int[w * h];
            int[] dstPx = new int[half * h];
            src.getPixels(srcPx, 0, w, 0, 0, w, h);
            for (int y = 0; y < h; y++) {
                int sRow = y * w;
                int dRow = y * half;
                for (int x = 0; x < half; x++) {
                    int m = srcPx[sRow + half + x];
                    int mr = (m >>> 16) & 0xFF;
                    int mg = (m >>> 8) & 0xFF;
                    int mb = m & 0xFF;
                    int luma = (77 * mr + 150 * mg + 29 * mb) >> 8;
                    int a = 255 - luma;
                    if (a < 12) {
                        a = 0;
                    } else if (a > 243) {
                        a = 255;
                    }
                    dstPx[dRow + x] = (a << 24) | (srcPx[sRow + x] & 0x00FFFFFF);
                }
            }
            out = Bitmap.createBitmap(half, h, Bitmap.Config.ARGB_8888);
            out.setPixels(dstPx, 0, half, 0, 0, half, h);
            int q = Math.max(0, Math.min(100, quality));
            if (lossless && Build.VERSION.SDK_INT < 30) {
                q = 100;
            }
            return bghdWriteBitmap(out, outPath, bghdWebpFormat(lossless), q);
        } catch (Throwable t) {
            Log.e("PythonSDLActivity", "bghdSplitNscripterAlphaToWebp failed: " + inPath, t);
            return -1;
        } finally {
            if (out != null) {
                out.recycle();
            }
            if (src != null) {
                src.recycle();
            }
        }
    }

    public static int bghdMakePortraitPng(
            String inPath, String outPath, int tw, int th, float heightZoom) {
        if (inPath == null || inPath.isEmpty() || outPath == null || outPath.isEmpty() || tw <= 0 || th <= 0) {
            return -1;
        }
        Bitmap src = null;
        Bitmap cropped = null;
        Bitmap scaled = null;
        Bitmap canvasBm = null;
        Bitmap maskBm = null;
        try {
            BitmapFactory.Options opts = new BitmapFactory.Options();
            opts.inScaled = false;
            opts.inPreferredConfig = Bitmap.Config.ARGB_8888;
            src = BitmapFactory.decodeFile(inPath, opts);
            if (src == null) {
                return -1;
            }
            int sw = src.getWidth();
            int origH = src.getHeight();
            if (sw <= 0 || origH <= 0) {
                return -1;
            }
            int[] srcPx = new int[sw * origH];
            src.getPixels(srcPx, 0, sw, 0, 0, sw, origH);
            int minX = sw;
            int minY = origH;
            int maxX = -1;
            int maxY = -1;
            for (int y = 0; y < origH; y++) {
                int row = y * sw;
                for (int x = 0; x < sw; x++) {
                    if (((srcPx[row + x] >>> 24) & 0xFF) > 0) {
                        if (x < minX) minX = x;
                        if (x > maxX) maxX = x;
                        if (y < minY) minY = y;
                        if (y > maxY) maxY = y;
                    }
                }
            }
            int cropX, cropY, cropW, cropH;
            if (maxX >= minX && maxY >= minY) {
                cropX = minX;
                cropY = minY;
                cropW = maxX - minX + 1;
                cropH = maxY - minY + 1;
            } else {
                cropX = 0;
                cropY = 0;
                cropW = sw;
                cropH = origH;
            }
            cropped = Bitmap.createBitmap(src, cropX, cropY, cropW, cropH);

            float scale = ((float) th / (float) origH) * heightZoom;
            int nw = Math.max(1, Math.round(cropW * scale));
            int nh = Math.max(1, Math.round(cropH * scale));
            scaled = Bitmap.createScaledBitmap(cropped, nw, nh, true);

            int topH = Math.max(1, (int) (nh * 0.28f));
            if (topH > nh) {
                topH = nh;
            }
            int[] topPx = new int[nw * topH];
            scaled.getPixels(topPx, 0, nw, 0, 0, nw, topH);
            int headMinX = nw;
            int headMaxX = -1;
            int headCount = 0;
            for (int i = 0; i < topPx.length; i++) {
                if (((topPx[i] >>> 24) & 0xFF) > 40) {
                    int x = i % nw;
                    if (x < headMinX) headMinX = x;
                    if (x > headMaxX) headMaxX = x;
                    headCount++;
                }
            }
            float headCx = (headCount > 20) ? ((headMinX + headMaxX) * 0.5f) : (nw * 0.5f);
            int pasteX = Math.round(tw * 0.5f - headCx);
            int pasteY = Math.round(th * 0.06f);

            canvasBm = Bitmap.createBitmap(tw, th, Bitmap.Config.ARGB_8888);
            Canvas c = new Canvas(canvasBm);
            Paint drawPaint = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.FILTER_BITMAP_FLAG);
            c.drawBitmap(scaled, pasteX, pasteY, drawPaint);

            // Bottom 38-row soft alpha feather matching np.linspace(1.0, 0.0, 38) ** 1.3
            int fRows = Math.min(38, th);
            int[] rowBuf = new int[tw];
            for (int y = th - fRows; y < th; y++) {
                double t = (fRows > 1) ? ((double) (th - 1 - y) / (double) (fRows - 1)) : 0.0;
                double mult = Math.pow(t, 1.3);
                canvasBm.getPixels(rowBuf, 0, tw, 0, y, tw, 1);
                for (int x = 0; x < tw; x++) {
                    int px = rowBuf[x];
                    int a = (px >>> 24) & 0xFF;
                    if (a > 0) {
                        int na = (int) Math.round(a * mult);
                        if (na < 0) na = 0;
                        if (na > 255) na = 255;
                        rowBuf[x] = (na << 24) | (px & 0x00FFFFFF);
                    }
                }
                canvasBm.setPixels(rowBuf, 0, tw, 0, y, tw, 1);
            }

            // Anti-aliased rounded-rect clip (radius = 14f) via DST_IN
            maskBm = Bitmap.createBitmap(tw, th, Bitmap.Config.ARGB_8888);
            Canvas mc = new Canvas(maskBm);
            Paint mp = new Paint(Paint.ANTI_ALIAS_FLAG);
            mp.setColor(0xFFFFFFFF);
            mc.drawRoundRect(new RectF(0f, 0f, (float) tw, (float) th), 14f, 14f, mp);
            Paint xfer = new Paint(Paint.ANTI_ALIAS_FLAG);
            xfer.setXfermode(new PorterDuffXfermode(PorterDuff.Mode.DST_IN));
            c.drawBitmap(maskBm, 0f, 0f, xfer);

            return bghdWriteBitmap(canvasBm, outPath, Bitmap.CompressFormat.PNG, 100);
        } catch (Throwable t) {
            Log.e("PythonSDLActivity", "bghdMakePortraitPng failed: " + inPath, t);
            return -1;
        } finally {
            if (maskBm != null) maskBm.recycle();
            if (canvasBm != null) canvasBm.recycle();
            if (scaled != null && scaled != cropped) scaled.recycle();
            if (cropped != null && cropped != src) cropped.recycle();
            if (src != null) src.recycle();
        }
    }

    private static float bghdClamp(float v, float lo, float hi) {
        return v < lo ? lo : (v > hi ? hi : v);
    }

    private static float bghdSmoothstep(float e0, float e1, float x) {
        float denom = e1 - e0;
        if (Math.abs(denom) < 1e-6f) {
            return x >= e1 ? 1f : 0f;
        }
        float t = bghdClamp((x - e0) / denom, 0f, 1f);
        return t * t * (3f - 2f * t);
    }

    private static float bghdPercentile(float[] vals, int count, float pct) {
        if (count <= 0) return 0f;
        float[] copy = Arrays.copyOf(vals, count);
        Arrays.sort(copy);
        float idx = (pct / 100f) * (count - 1);
        int i0 = (int) Math.floor(idx);
        int i1 = Math.min(count - 1, i0 + 1);
        float frac = idx - i0;
        return copy[i0] * (1f - frac) + copy[i1] * frac;
    }

    private static void bghdSafeDelete(String path) {
        if (path == null || path.isEmpty()) return;
        try {
            File f = new File(path);
            if (f.exists()) {
                f.delete();
            }
        } catch (Throwable ignored) {
        }
    }

    private static void bghdBoxBlur2DInPlace(float[] cur, float[] tmp, int w, int h, int radius, int passes) {
        if (w <= 0 || h <= 0 || radius <= 0 || passes <= 0) {
            return;
        }
        float invK = 1f / (2 * radius + 1);
        for (int p = 0; p < passes; p++) {
            for (int y = 0; y < h; y++) {
                int off = y * w;
                float sum = cur[off] * (radius + 1);
                for (int i = 1; i <= radius; i++) {
                    sum += cur[off + Math.min(w - 1, i)];
                }
                for (int x = 0; x < w; x++) {
                    tmp[off + x] = sum * invK;
                    int xAdd = Math.min(w - 1, x + radius + 1);
                    int xSub = Math.max(0, x - radius);
                    sum += cur[off + xAdd] - cur[off + xSub];
                }
            }
            for (int x = 0; x < w; x++) {
                float sum = tmp[x] * (radius + 1);
                for (int i = 1; i <= radius; i++) {
                    sum += tmp[Math.min(h - 1, i) * w + x];
                }
                for (int y = 0; y < h; y++) {
                    cur[y * w + x] = sum * invK;
                    int yAdd = Math.min(h - 1, y + radius + 1);
                    int ySub = Math.max(0, y - radius);
                    sum += tmp[yAdd * w + x] - tmp[ySub * w + x];
                }
            }
        }
    }

    private static float[] bghdBoxBlur2D(float[] src, int w, int h, int radius, int passes) {
        if (w <= 0 || h <= 0 || radius <= 0) {
            return Arrays.copyOf(src, src.length);
        }
        float[] cur = Arrays.copyOf(src, w * h);
        float[] tmp = new float[w * h];
        bghdBoxBlur2DInPlace(cur, tmp, w, h, radius, passes);
        return cur;
    }

    private static float bghdCubicW(float t) {
        float a = Math.abs(t);
        if (a <= 1f) return (1.5f * a - 2.5f) * a * a + 1f;
        if (a < 2f) return ((-0.5f * a + 2.5f) * a - 4f) * a + 2f;
        return 0f;
    }

    private static float bghdSampleBicubic(float[] img, int w, int h, float fx, float fy) {
        int ix = (int) Math.floor(fx);
        int iy = (int) Math.floor(fy);
        float dx = fx - ix;
        float dy = fy - iy;
        float sum = 0f;
        for (int m = -1; m <= 2; m++) {
            int sy = Math.max(0, Math.min(h - 1, iy + m));
            float wy = bghdCubicW(m - dy);
            float row = 0f;
            int off = sy * w;
            for (int n = -1; n <= 2; n++) {
                int sx = Math.max(0, Math.min(w - 1, ix + n));
                row += img[off + sx] * bghdCubicW(n - dx);
            }
            sum += row * wy;
        }
        return sum;
    }

    private static float bghdSampleBilinear1D(float[] ch, int w, int h, float fx, float fy) {
        float cx = bghdClamp(fx, 0f, Math.max(0f, w - 1.001f));
        float cy = bghdClamp(fy, 0f, Math.max(0f, h - 1.001f));
        int x0 = (int) cx;
        int y0 = (int) cy;
        int x1 = Math.min(w - 1, x0 + 1);
        int y1 = Math.min(h - 1, y0 + 1);
        float tx = cx - x0;
        float ty = cy - y0;
        int i00 = y0 * w + x0, i10 = y0 * w + x1, i01 = y1 * w + x0, i11 = y1 * w + x1;
        return ch[i00] * ((1f - tx) * (1f - ty))
             + ch[i10] * (tx * (1f - ty))
             + ch[i01] * ((1f - tx) * ty)
             + ch[i11] * (tx * ty);
    }

    private static void bghdSampleBilinearPackedRgb(
            int[] px, int w, int h, float fx, float fy, float[] out) {
        float cx = bghdClamp(fx, 0f, Math.max(0f, w - 1.001f));
        float cy = bghdClamp(fy, 0f, Math.max(0f, h - 1.001f));
        int x0 = (int) cx;
        int y0 = (int) cy;
        int x1 = Math.min(w - 1, x0 + 1);
        int y1 = Math.min(h - 1, y0 + 1);
        float tx = cx - x0;
        float ty = cy - y0;
        int p00 = px[y0 * w + x0];
        int p10 = px[y0 * w + x1];
        int p01 = px[y1 * w + x0];
        int p11 = px[y1 * w + x1];
        float w00 = (1f - tx) * (1f - ty);
        float w10 = tx * (1f - ty);
        float w01 = (1f - tx) * ty;
        float w11 = tx * ty;
        out[0] = ((p00 >>> 16) & 0xFF) * w00 + ((p10 >>> 16) & 0xFF) * w10
               + ((p01 >>> 16) & 0xFF) * w01 + ((p11 >>> 16) & 0xFF) * w11;
        out[1] = ((p00 >>> 8) & 0xFF) * w00 + ((p10 >>> 8) & 0xFF) * w10
               + ((p01 >>> 8) & 0xFF) * w01 + ((p11 >>> 8) & 0xFF) * w11;
        out[2] = (p00 & 0xFF) * w00 + (p10 & 0xFF) * w10
               + (p01 & 0xFF) * w01 + (p11 & 0xFF) * w11;
    }

    private static void bghdEdt1D(double[] f, double[] d, int[] v, double[] z, int n) {
        int k = 0;
        v[0] = 0;
        z[0] = -1e20;
        z[1] = 1e20;
        for (int q = 1; q < n; q++) {
            double fq = f[q];
            int vk = v[k];
            double s = ((fq + (double) q * q) - (f[vk] + (double) vk * vk)) / (2.0 * (q - vk));
            while (k > 0 && s <= z[k]) {
                k--;
                vk = v[k];
                s = ((fq + (double) q * q) - (f[vk] + (double) vk * vk)) / (2.0 * (q - vk));
            }
            k++;
            v[k] = q;
            z[k] = s;
            z[k + 1] = 1e20;
        }
        k = 0;
        for (int q = 0; q < n; q++) {
            while (z[k + 1] < q) {
                k++;
            }
            int diff = q - v[k];
            d[q] = (double) diff * diff + f[v[k]];
        }
    }

    private static float[] bghdExactEdt2D(boolean[] seed, boolean invert, int w, int h, float maxDist) {
        final double INF = 1e12;
        final float INF_F = 1e12f;
        int maxN = Math.max(w, h);
        double[] f = new double[maxN];
        double[] d = new double[maxN];
        int[] v = new int[maxN];
        double[] z = new double[maxN + 1];
        // Max grid dim <= 1340 -> 1340^2 = 1,795,600 < 2^24, so float stores squared dists bit-exactly
        float[] tmp = new float[w * h];

        for (int x = 0; x < w; x++) {
            for (int y = 0; y < h; y++) {
                boolean isSeed = invert ? !seed[y * w + x] : seed[y * w + x];
                f[y] = isSeed ? 0.0 : INF;
            }
            bghdEdt1D(f, d, v, z, h);
            for (int y = 0; y < h; y++) {
                double dv = d[y];
                tmp[y * w + x] = dv >= INF * 0.5 ? INF_F : (float) dv;
            }
        }

        // Write final Euclidean distances in-place into tmp (avoids second w*h float array)
        for (int y = 0; y < h; y++) {
            int off = y * w;
            for (int x = 0; x < w; x++) {
                float tv = tmp[off + x];
                f[x] = tv >= INF_F * 0.5f ? INF : (double) tv;
            }
            bghdEdt1D(f, d, v, z, w);
            for (int x = 0; x < w; x++) {
                double dist2 = d[x];
                if (dist2 >= INF * 0.5) {
                    tmp[off + x] = maxDist;
                } else {
                    float dist = (float) Math.sqrt(Math.max(0.0, dist2));
                    tmp[off + x] = dist > maxDist ? maxDist : dist;
                }
            }
        }
        return tmp;
    }

    private static float[] bghdDetectMoonParams(float[] sLum, int sw, int sh) {
        // Adaptive full-moon circle detection (matches build_ui_theme.py:_detect_moon_circle)
        int skyRows = Math.min(sh, Math.max(4, (int) (sh * 0.06f)));
        float[] skyVals = new float[skyRows * sw];
        int skyCnt = 0;
        for (int y = 0; y < skyRows; y++) {
            System.arraycopy(sLum, y * sw, skyVals, skyCnt, sw);
            skyCnt += sw;
        }
        float skyL = bghdPercentile(skyVals, skyCnt, 50f);

        int cpY0 = Math.max(0, (int) (sh * 0.22f)), cpY1 = Math.min(sh, (int) (sh * 0.48f));
        int cpX0 = Math.max(0, (int) (sw * 0.22f)), cpX1 = Math.min(sw, (int) (sw * 0.78f));
        int coreCap = Math.max(1, Math.max(0, cpY1 - cpY0) * Math.max(0, cpX1 - cpX0));
        float[] coreVals = new float[coreCap];
        int coreCnt = 0;
        for (int y = cpY0; y < cpY1; y++) {
            for (int x = cpX0; x < cpX1; x++) {
                coreVals[coreCnt++] = sLum[y * sw + x];
            }
        }
        float moonL = coreCnt > 0 ? bghdPercentile(coreVals, coreCnt, 92f) : 235f;
        float dyn = moonL - skyL;

        float srcCx = sw * 0.4992f;
        float srcCy = sh * 0.5115f;
        float srcR = sw * 0.3211f;
        if (dyn >= 42f) {
            float brightTh = skyL + 0.64f * dyn;
            int minBx = sw, maxBx = -1, minBy = sh, bCnt = 0;
            int yLim = Math.min(sh, (int) (sh * 0.52f));
            int xLo = Math.max(0, (int) (sw * 0.14f)), xHi = Math.min(sw, (int) (sw * 0.86f));
            for (int y = 0; y < yLim; y++) {
                int off = y * sw;
                for (int x = xLo; x < xHi; x++) {
                    if (sLum[off + x] > brightTh) {
                        if (x < minBx) minBx = x;
                        if (x > maxBx) maxBx = x;
                        if (y < minBy) minBy = y;
                        bCnt++;
                    }
                }
            }
            if (bCnt > Math.max(80, (int) (sw * sh * 0.002f))) {
                float candCx = (minBx + maxBx) * 0.5f;
                float candR = (maxBx - minBx) * 0.5f;
                if (candR >= sw * 0.18f && candR <= sw * 0.46f) {
                    srcCx = candCx;
                    srcR = candR;
                    srcCy = minBy + candR;
                }
            }
        }
        return new float[] { skyL, moonL, dyn, srcCx, srcCy, srcR };
    }

    private static float[] bghdExtractKanjiSdf(
            float[] sLum, int sw, int sh,
            float skyL, float moonL, float dyn, float srcCx, float srcCy, float srcR,
            int wsE, int hsE, int ss) {
        int kx0 = Math.max(0, Math.round(srcCx - srcR * 0.30f));
        int kx1 = Math.min(sw, Math.round(srcCx + srcR * 0.30f));
        int ky0 = Math.max(0, Math.round(srcCy - srcR * 1.08f));
        int ky1 = Math.min(sh, Math.round(sh * 0.680f));
        int kw = kx1 - kx0;
        int kh = ky1 - ky0;
        if (dyn < 32f || kw < 10 || kh < 20) {
            return null;
        }
        float dynSafe = Math.max(1f, dyn);

        int gapYCut = ky1;
        float gapBrightTh = skyL + 0.68f * dynSafe;
        int rStart = Math.max(ky0, Math.round(sh * 0.63f));
        int rEnd = Math.min(ky1, Math.round(sh * 0.685f));
        for (int rAbs = rStart; rAbs < rEnd; rAbs++) {
            float rowMin = 255f;
            boolean any = false;
            for (int cAbs = kx0; cAbs < kx1; cAbs++) {
                if (Math.abs(cAbs - srcCx) <= srcR * 0.24f) {
                    any = true;
                    float lv = sLum[rAbs * sw + cAbs];
                    if (lv < rowMin) rowMin = lv;
                }
            }
            if (any && rowMin > gapBrightTh) {
                gapYCut = rAbs;
                break;
            }
        }

        boolean[] isSky = new boolean[kw * kh];
        boolean[] darkSky = new boolean[kw * kh];
        float skyTh = skyL + 0.56f * dynSafe;
        int[] stack = new int[kw * kh];
        int sp = 0;
        for (int r = 0; r < kh; r++) {
            float ay = ky0 + r;
            for (int c = 0; c < kw; c++) {
                float ax = kx0 + c;
                float dist = (float) Math.hypot(ax - srcCx, ay - srcCy);
                if (sLum[(ky0 + r) * sw + (kx0 + c)] < skyTh && dist >= srcR * 0.996f) {
                    darkSky[r * kw + c] = true;
                }
            }
        }
        for (int c = 0; c < kw; c++) {
            if (darkSky[c]) { isSky[c] = true; stack[sp++] = c; }
        }
        int sideMaxR = Math.min(kh, Math.max(14, Math.round(kh * 0.30f)));
        for (int r = 0; r < sideMaxR; r++) {
            int iL = r * kw, iR = r * kw + (kw - 1);
            if (darkSky[iL] && !isSky[iL]) { isSky[iL] = true; stack[sp++] = iL; }
            if (darkSky[iR] && !isSky[iR]) { isSky[iR] = true; stack[sp++] = iR; }
        }
        while (sp > 0) {
            int cur = stack[--sp];
            int cr = cur / kw, cc = cur % kw;
            if (cr > 0) { int ni = cur - kw; if (darkSky[ni] && !isSky[ni]) { isSky[ni] = true; stack[sp++] = ni; } }
            if (cr + 1 < kh) { int ni = cur + kw; if (darkSky[ni] && !isSky[ni]) { isSky[ni] = true; stack[sp++] = ni; } }
            if (cc > 0) { int ni = cur - 1; if (darkSky[ni] && !isSky[ni]) { isSky[ni] = true; stack[sp++] = ni; } }
            if (cc + 1 < kw) { int ni = cur + 1; if (darkSky[ni] && !isSky[ni]) { isSky[ni] = true; stack[sp++] = ni; } }
        }
        darkSky = null;

        float bgFloor = skyL + 0.64f * dynSafe;
        float[] inkF = new float[kw * kh];
        float[] coreInkVals = new float[kw * kh];
        int ciCnt = 0;
        for (int r = 0; r < kh; r++) {
            float ay = ky0 + r;
            if (ay > gapYCut) continue;
            for (int c = 0; c < kw; c++) {
                float ax = kx0 + c;
                float dist = (float) Math.hypot(ax - srcCx, ay - srcCy);
                if (!isSky[r * kw + c] && dist < srcR * 0.85f && Math.abs(ax - srcCx) <= srcR * 0.25f) {
                    coreInkVals[ciCnt++] = sLum[(ky0 + r) * sw + (kx0 + c)];
                }
            }
        }
        float inkFloor = ciCnt > 40 ? bghdPercentile(coreInkVals, ciCnt, 3f) : (skyL + 0.04f * dynSafe);
        coreInkVals = null;
        inkFloor = Math.min(inkFloor, skyL + 0.25f * dynSafe);
        float moonRef = Math.max(bgFloor, moonL * 0.96f);

        for (int r = 0; r < kh; r++) {
            float ay = ky0 + r;
            if (ay > gapYCut) continue;
            for (int c = 0; c < kw; c++) {
                float ax = kx0 + c;
                float dist = (float) Math.hypot(ax - srcCx, ay - srcCy);
                if (!isSky[r * kw + c] && dist < srcR * 0.9985f && Math.abs(ax - srcCx) <= srcR * 0.25f) {
                    float lv = sLum[(ky0 + r) * sw + (kx0 + c)];
                    inkF[r * kw + c] = bghdClamp((moonRef - lv) / Math.max(38f, moonRef - inkFloor), 0f, 1f);
                }
            }
        }
        isSky = null;

        float scaleRef = sw / 640f;
        int minComp = Math.max(14, Math.round(22f * scaleRef * scaleRef));
        boolean[] vis = new boolean[kw * kh];
        boolean[] keep = new boolean[kw * kh];
        int[] comp = new int[kw * kh];
        for (int i = 0; i < kw * kh; i++) {
            if (inkF[i] > 0.38f && !vis[i]) {
                sp = 0; int cp = 0;
                vis[i] = true; stack[sp++] = i;
                boolean touchesInner = false;
                while (sp > 0) {
                    int cur = stack[--sp];
                    comp[cp++] = cur;
                    int cr = cur / kw, cc = cur % kw;
                    float dist = (float) Math.hypot((kx0 + cc) - srcCx, (ky0 + cr) - srcCy);
                    if (dist < srcR * 0.94f) touchesInner = true;
                    if (cr > 0) { int ni = cur - kw; if (inkF[ni] > 0.38f && !vis[ni]) { vis[ni] = true; stack[sp++] = ni; } }
                    if (cr + 1 < kh) { int ni = cur + kw; if (inkF[ni] > 0.38f && !vis[ni]) { vis[ni] = true; stack[sp++] = ni; } }
                    if (cc > 0) { int ni = cur - 1; if (inkF[ni] > 0.38f && !vis[ni]) { vis[ni] = true; stack[sp++] = ni; } }
                    if (cc + 1 < kw) { int ni = cur + 1; if (inkF[ni] > 0.38f && !vis[ni]) { vis[ni] = true; stack[sp++] = ni; } }
                }
                if (cp >= minComp && touchesInner) {
                    for (int k = 0; k < cp; k++) keep[comp[k]] = true;
                }
            }
        }
        vis = null;
        stack = null;
        comp = null;

        int kMinX = kw, kMaxX = -1, kMinY = kh, kMaxY = -1, kCount = 0;
        float[] inkClean = new float[kw * kh];
        for (int r = 0; r < kh; r++) {
            for (int c = 0; c < kw; c++) {
                boolean nearKeep = false;
                for (int dr = -1; dr <= 1 && !nearKeep; dr++) {
                    int nr = r + dr;
                    if (nr < 0 || nr >= kh) continue;
                    for (int dc = -1; dc <= 1; dc++) {
                        int nc = c + dc;
                        if (nc >= 0 && nc < kw && keep[nr * kw + nc]) { nearKeep = true; break; }
                    }
                }
                if (nearKeep) {
                    float v = inkF[r * kw + c];
                    inkClean[r * kw + c] = v;
                    if (v > 0.38f) {
                        if (c < kMinX) kMinX = c;
                        if (c > kMaxX) kMaxX = c;
                        if (r < kMinY) kMinY = r;
                        if (r > kMaxY) kMaxY = r;
                        kCount++;
                    }
                }
            }
        }
        keep = null;
        inkF = null;

        // Fallback matching build_ui_theme.py:960-969 if dark sky bridged into moon rim
        if (kCount < Math.max(40, minComp * 2)) {
            Arrays.fill(inkClean, 0f);
            kMinX = kw; kMaxX = -1; kMinY = kh; kMaxY = -1; kCount = 0;
            for (int r = 0; r < kh; r++) {
                float ay = ky0 + r;
                if (ay > gapYCut) continue;
                for (int c = 0; c < kw; c++) {
                    float ax = kx0 + c;
                    float dist = (float) Math.hypot(ax - srcCx, ay - srcCy);
                    if (dist < srcR * 0.96f && Math.abs(ax - srcCx) <= srcR * 0.25f) {
                        float lv = sLum[(ky0 + r) * sw + (kx0 + c)];
                        float v = bghdClamp((bgFloor - lv) / Math.max(38f, bgFloor - inkFloor), 0f, 1f);
                        inkClean[r * kw + c] = v;
                        if (v > 0.38f) {
                            if (c < kMinX) kMinX = c;
                            if (c > kMaxX) kMaxX = c;
                            if (r < kMinY) kMinY = r;
                            if (r > kMaxY) kMaxY = r;
                            kCount++;
                        }
                    }
                }
            }
        }

        if (kCount < 10 || kMaxX <= kMinX || kMaxY <= kMinY) {
            return null;
        }

        int pad = Math.max(6, Math.round(8f * scaleRef));
        int bx0 = Math.max(0, kMinX - pad), bx1 = Math.min(kw, kMaxX + pad + 1);
        int by0 = Math.max(0, kMinY - pad), by1 = Math.min(kh, kMaxY + pad + 1);
        int bw = bx1 - bx0, bh = by1 - by0;
        float tightH = (float) (kMaxY - kMinY + 1);
        float sc2 = (574f * ss) / Math.max(1f, tightH);
        int rawW2 = Math.round(bw * sc2);
        int rawH2 = Math.round(bh * sc2);
        int ksW2 = Math.max(60, Math.min(wsE, rawW2));
        int ksH2 = Math.max(120, Math.min(hsE, rawH2));
        float xCropOff = rawW2 > ksW2 ? (rawW2 - ksW2) * 0.5f : 0f;
        float yCropOff = rawH2 > ksH2 ? (rawH2 - ksH2) * 0.5f : 0f;

        float[] sub = new float[bw * bh];
        for (int r = 0; r < bh; r++) {
            System.arraycopy(inkClean, (by0 + r) * kw + bx0, sub, r * bw, bw);
        }
        inkClean = null;

        float[] upInk2 = new float[ksW2 * ksH2];
        for (int y = 0; y < ksH2; y++) {
            float fy = (y + yCropOff + 0.5f) / sc2 - 0.5f;
            int off = y * ksW2;
            for (int x = 0; x < ksW2; x++) {
                float fx = (x + xCropOff + 0.5f) / sc2 - 0.5f;
                upInk2[off + x] = bghdClamp(bghdSampleBicubic(sub, bw, bh, fx, fy), 0f, 1f);
            }
        }
        sub = null;

        float[] smInk2 = bghdBoxBlur2D(upInk2, ksW2, ksH2, 1, 2);
        upInk2 = null;

        // Place centered in 2x-SS Eclipse Kanji canvas (720x1340, +3*SS vertical offset)
        int nE = wsE * hsE;
        float[] inkCanvas = new float[nE];
        int oxE = (wsE - ksW2) / 2;
        int oyE = (hsE - ksH2) / 2 + 3 * ss;
        int cyStart = Math.max(0, oyE), cyEnd = Math.min(hsE, oyE + ksH2);
        int cxStart = Math.max(0, oxE), cxEnd = Math.min(wsE, oxE + ksW2);
        for (int y = cyStart; y < cyEnd; y++) {
            System.arraycopy(smInk2, (y - oyE) * ksW2 + (cxStart - oxE), inkCanvas, y * wsE + cxStart, cxEnd - cxStart);
        }
        smInk2 = null;

        // Threshold + cull tiny subpixel rim specks matching build_ui_theme.py:995-1027
        final float ISO = 0.495f;
        boolean[] inside = new boolean[nE];
        int insideCount = 0;
        for (int i = 0; i < nE; i++) {
            if (inkCanvas[i] >= ISO) {
                inside[i] = true;
                insideCount++;
            }
        }
        if (insideCount < 500 * ss * ss) {
            return null;
        }
        int minSsComp = 45 * ss * ss;
        boolean[] visI = new boolean[nE];
        boolean[] cleanInside = new boolean[nE];
        int[] ssStack = new int[nE];
        int[] ssComp = new int[nE];
        int cleanCount = 0;
        for (int i = 0; i < nE; i++) {
            if (inside[i] && !visI[i]) {
                int ssp = 0, scp = 0;
                visI[i] = true;
                ssStack[ssp++] = i;
                while (ssp > 0) {
                    int cur = ssStack[--ssp];
                    ssComp[scp++] = cur;
                    int cr = cur / wsE, cc = cur % wsE;
                    if (cr > 0) { int ni = cur - wsE; if (inside[ni] && !visI[ni]) { visI[ni] = true; ssStack[ssp++] = ni; } }
                    if (cr + 1 < hsE) { int ni = cur + wsE; if (inside[ni] && !visI[ni]) { visI[ni] = true; ssStack[ssp++] = ni; } }
                    if (cc > 0) { int ni = cur - 1; if (inside[ni] && !visI[ni]) { visI[ni] = true; ssStack[ssp++] = ni; } }
                    if (cc + 1 < wsE) { int ni = cur + 1; if (inside[ni] && !visI[ni]) { visI[ni] = true; ssStack[ssp++] = ni; } }
                }
                if (scp >= minSsComp) {
                    cleanCount += scp;
                    for (int k = 0; k < scp; k++) cleanInside[ssComp[k]] = true;
                }
            }
        }
        if (cleanCount > 0) {
            inside = cleanInside;
        }
        // Release CC buffers before running 2D EDT to keep peak Java heap low
        visI = null;
        cleanInside = null;
        ssStack = null;
        ssComp = null;

        // Exact 2D Euclidean Distance Transform + subpixel zero-contour refinement (in-place into dOut)
        float[] dOut = bghdExactEdt2D(inside, false, wsE, hsE, 30f * ss);
        float[] dIn = bghdExactEdt2D(inside, true, wsE, hsE, 18f * ss);
        for (int y = 0; y < hsE; y++) {
            int off = y * wsE;
            int yU = Math.max(0, y - 1);
            int yD = Math.min(hsE - 1, y + 1);
            for (int x = 0; x < wsE; x++) {
                int idx = off + x;
                float sdfBin = inside[idx] ? -(dIn[idx] - 0.5f) : (dOut[idx] - 0.5f);
                float nw = bghdSmoothstep(2.2f, 0f, Math.abs(sdfBin));
                if (nw > 0.001f) {
                    int xL = Math.max(0, x - 1);
                    int xR = Math.min(wsE - 1, x + 1);
                    float gx = (inkCanvas[off + xR] - inkCanvas[off + xL]) * 0.5f;
                    float gy = (inkCanvas[yD * wsE + x] - inkCanvas[yU * wsE + x]) * 0.5f;
                    float gmag = (float) Math.hypot(gx, gy);
                    float sdfSub = bghdClamp((ISO - inkCanvas[idx]) / Math.max(gmag, 0.14f), -2f, 2f);
                    dOut[idx] = sdfBin * (1f - nw) + sdfSub * nw;
                } else {
                    dOut[idx] = sdfBin;
                }
            }
        }
        return dOut;
    }

    private static int[] bghdBuildEclipseKanjiPixels(float[] sdfE, int Ws, int Hs, int kwOut, int khOut, int S) {
        int total = Ws * Hs;
        float[] rimA = new float[total];
        float fillScale = 1f / (0.55f * S);
        float rimW = 2.25f * S;
        float rimInv = 1f / (0.65f * S);
        for (int i = 0; i < total; i++) {
            rimA[i] = bghdClamp((rimW - sdfE[i]) * rimInv, 0f, 1f) * 0.97f;
        }

        // 3-pass box blur with a single reused scratch buffer (saves ~19 MB vs separate pmRGBA arrays!)
        float[] blurTmp = new float[total];
        float[] glowInner = Arrays.copyOf(rimA, total);
        bghdBoxBlur2DInPlace(glowInner, blurTmp, Ws, Hs, Math.max(2, Math.round(4.4f * S)), 3);
        float[] auraWide = Arrays.copyOf(rimA, total);
        bghdBoxBlur2DInPlace(auraWide, blurTmp, Ws, Hs, Math.max(6, Math.round(14.5f * S)), 3);
        blurTmp = null;

        // Composite premultiplied RGBA directly inside the SxS area downsample loop (zero dark edge fringes!)
        int[] outPx = new int[kwOut * khOut];
        float invH = 1f / Math.max(1, Hs - 1);
        float invS2 = 1f / (float) (S * S);

        for (int y = 0; y < khOut; y++) {
            int sy0 = y * S;
            int oOff = y * kwOut;
            for (int x = 0; x < kwOut; x++) {
                int sx0 = x * S;
                float sr = 0f, sg = 0f, sb = 0f, sa = 0f;
                for (int dy = 0; dy < S; dy++) {
                    int sy = sy0 + dy;
                    float ny = sy * invH;
                    float auraR = 74f + 52f * ny;
                    float auraG = 152f - 48f * ny;
                    float fR = bghdClamp(255f - 6f * ny, 0f, 255f);
                    float fG = bghdClamp(255f - 3f * ny, 0f, 255f);
                    int sOff = sy * Ws + sx0;
                    for (int dx = 0; dx < S; dx++) {
                        int idx = sOff + dx;
                        // Layer 1: Wide ethereal cyan-amethyst outer aura
                        float aOut = bghdClamp(auraWide[idx] * 0.36f, 0f, 1f);
                        float pr = auraR * aOut;
                        float pg = auraG * aOut;
                        float pb = 255f * aOut;

                        // Layer 2: Symmetric cobalt-indigo inner glow
                        float a2 = bghdClamp(glowInner[idx] * 0.44f, 0f, 1f);
                        if (a2 > 0f) {
                            float inv2 = 1f - a2;
                            pr = 16f * a2 + pr * inv2;
                            pg = 32f * a2 + pg * inv2;
                            pb = 114f * a2 + pb * inv2;
                            aOut = a2 + aOut * inv2;
                        }

                        // Layer 3: Crisp uniform deep sapphire-navy contour (~2.25 target px)
                        float a3 = rimA[idx];
                        if (a3 > 0f) {
                            float inv3 = 1f - a3;
                            pr = 11f * a3 + pr * inv3;
                            pg = 21f * a3 + pg * inv3;
                            pb = 74f * a3 + pb * inv3;
                            aOut = a3 + aOut * inv3;
                        }

                        // Layer 4: Pure radiant alabaster snow-pearl interior
                        float a4 = bghdClamp(0.5f - sdfE[idx] * fillScale, 0f, 1f);
                        if (a4 > 0f) {
                            float inv4 = 1f - a4;
                            pr = fR * a4 + pr * inv4;
                            pg = fG * a4 + pg * inv4;
                            pb = 255f * a4 + pb * inv4;
                            aOut = a4 + aOut * inv4;
                        }

                        sr += pr;
                        sg += pg;
                        sb += pb;
                        sa += aOut;
                    }
                }
                sa *= invS2;
                if (sa <= 0.002f) {
                    outPx[oOff + x] = 0;
                } else {
                    sr *= invS2;
                    sg *= invS2;
                    sb *= invS2;
                    float invA = 1f / sa;
                    int ir = Math.max(0, Math.min(255, Math.round(sr * invA)));
                    int ig = Math.max(0, Math.min(255, Math.round(sg * invA)));
                    int ib = Math.max(0, Math.min(255, Math.round(sb * invA)));
                    int ia = Math.max(0, Math.min(255, Math.round(sa * 255f)));
                    outPx[oOff + x] = (ia << 24) | (ir << 16) | (ig << 8) | ib;
                }
            }
        }
        return outPx;
    }

    private static byte[] bghdBuildKanjiHealMask(
            float[] sLum, int sw, int sh, float skyL, float dyn, float srcCx, float srcCy, float srcR) {
        int n = sw * sh;
        float[] kHull = new float[n];
        float inkHealTh = skyL + 0.56f * Math.max(40f, dyn);
        int healYMax = Math.min(sh, Math.round(sh * 0.672f));
        float rMax2 = (srcR * 0.968f) * (srcR * 0.968f);
        int padX = Math.max(4, Math.round(5f * (sw / 640f)));
        int xLo = Math.max(0, (int) (srcCx - srcR * 0.24f));
        int xHi = Math.min(sw - 1, (int) (srcCx + srcR * 0.24f));
        for (int y = 0; y < healYMax; y++) {
            float dy = y - srcCy;
            float dy2 = dy * dy;
            int minIx = sw, maxIx = -1;
            int off = y * sw;
            for (int x = xLo; x <= xHi; x++) {
                float dx = x - srcCx;
                if (dx * dx + dy2 < rMax2 && sLum[off + x] < inkHealTh) {
                    if (x < minIx) minIx = x;
                    if (x > maxIx) maxIx = x;
                }
            }
            if (maxIx >= minIx) {
                int sL = Math.max(0, minIx - padX);
                int sR_ = Math.min(sw - 1, maxIx + padX);
                for (int x = sL; x <= sR_; x++) {
                    kHull[off + x] = 1f;
                }
            }
        }
        float[] kMaskSoft = bghdBoxBlur2D(kHull, sw, sh, Math.max(4, Math.round(5f * (sw / 640f))), 2);
        byte[] kMaskB = new byte[n];
        for (int i = 0; i < n; i++) {
            float m = bghdClamp(Math.max(kHull[i], kMaskSoft[i] * 1.7f), 0f, 1f);
            float sm = m * m * (3f - 2f * m);
            kMaskB[i] = (byte) Math.round(sm * 255f);
        }
        return kMaskB;
    }

    private static int[] bghdHealTitleSourcePixels(
            int[] srcPx, byte[] kMaskB, int sw, int sh, float srcCx, float srcCy, float srcR) {
        int n = sw * sh;
        int rNear = Math.max(8, Math.round(14f * (sw / 640f)));
        int rFar = Math.max(18, Math.round(34f * (sw / 640f)));
        float rValid2 = (srcR * 0.945f) * (srcR * 0.945f);
        int yValidMax = Math.min(sh, Math.round(sh * 0.605f));

        // Reuse 3 float[N] scratch buffers across all 3 channels (cuts 1280x960 heap ~4x!)
        float[] bufA = new float[n];
        float[] bufB = new float[n];
        float[] bufTmp = new float[n];

        for (int y = 0; y < yValidMax; y++) {
            float dy = y - srcCy;
            float dy2 = dy * dy;
            int off = y * sw;
            for (int x = 0; x < sw; x++) {
                float dx = x - srcCx;
                int idx = off + x;
                if ((kMaskB[idx] & 0xFF) < 13 && dx * dx + dy2 < rValid2) {
                    bufA[idx] = 1f;
                }
            }
        }
        float[] vwNear = Arrays.copyOf(bufA, n);
        bghdBoxBlur2DInPlace(vwNear, bufTmp, sw, sh, rNear, 3);
        float[] vwFar = Arrays.copyOf(bufA, n);
        bghdBoxBlur2DInPlace(vwFar, bufTmp, sw, sh, rFar, 3);

        int[] hPx = new int[n];
        Arrays.fill(hPx, 0xFF000000);

        final int[] shifts = { 16, 8, 0 };
        final float[] fallbacks = { 237f, 236f, 247f };
        final float botY0 = sh * 0.578f;
        final float botSpan = Math.max(1f, sh * 0.084f);
        final float rBot2 = (srcR * 1.05f) * (srcR * 1.05f);
        final int N_ANG = 360;
        float[] ring = new float[N_ANG];
        float[] smRing = new float[N_ANG];
        final float rSamp = srcR * 0.895f;
        final float inv255 = 1f / 255f;

        for (int chIdx = 0; chIdx < 3; chIdx++) {
            int shift = shifts[chIdx];
            float fbVal = fallbacks[chIdx];

            // (a) 2D multi-scale normalized harmonic diffusion strictly from spotless upper lunar pixels
            Arrays.fill(bufA, 0f);
            for (int y = 0; y < yValidMax; y++) {
                float dy = y - srcCy;
                float dy2 = dy * dy;
                int off = y * sw;
                for (int x = 0; x < sw; x++) {
                    float dx = x - srcCx;
                    int idx = off + x;
                    if ((kMaskB[idx] & 0xFF) < 13 && dx * dx + dy2 < rValid2) {
                        bufA[idx] = (float) ((srcPx[idx] >>> shift) & 0xFF);
                    }
                }
            }
            System.arraycopy(bufA, 0, bufB, 0, n);
            bghdBoxBlur2DInPlace(bufB, bufTmp, sw, sh, rNear, 3); // bufB = cNear
            bghdBoxBlur2DInPlace(bufA, bufTmp, sw, sh, rFar, 3);  // bufA = cFar

            for (int i = 0; i < n; i++) {
                float sVal = (float) ((srcPx[i] >>> shift) & 0xFF);
                int mByte = kMaskB[i] & 0xFF;
                if (mByte == 0) {
                    bufA[i] = sVal;
                } else {
                    float m = mByte * inv255;
                    float vn = vwNear[i];
                    float vf = vwFar[i];
                    float nm = bghdSmoothstep(0.04f, 0.28f, vn);
                    float fc = bghdClamp(vf / 0.008f, 0f, 1f);
                    float eFar = (vf > 1e-6f ? bufA[i] / vf : fbVal) * fc + fbVal * (1f - fc);
                    float eNear = vn > 1e-6f ? bufB[i] / vn : eFar;
                    float fVal = bghdClamp(eNear * nm + eFar * (1f - nm), 0f, 255f);
                    bufA[i] = sVal * (1f - m) + fVal * m;
                }
            }

            // (b) Heal ENTIRE lower UI/subtitle/button/copyright/cloud zone (y > 0.578*sh) strictly from upper hemisphere
            System.arraycopy(bufA, 0, bufB, 0, n);
            for (int y = Math.max(0, (int) botY0); y < sh; y++) {
                float bt = bghdSmoothstep(botY0, botY0 + botSpan, (float) y);
                float dy = y - srcCy;
                float dy2 = dy * dy;
                int off = y * sw;
                for (int x = 0; x < sw; x++) {
                    float dx = x - srcCx;
                    if (dx * dx + dy2 < rBot2) {
                        float sdx = -dx * 0.78f + srcR * 0.16f;
                        float sdy = -Math.abs(dy) * 0.88f - srcR * 0.04f;
                        float srad = (float) Math.hypot(sdx, sdy);
                        float scl = srad > srcR * 0.87f ? (srcR * 0.87f) / Math.max(srad, 1e-4f) : 1f;
                        float samp = bghdSampleBilinear1D(bufB, sw, sh, srcCx + sdx * scl, srcCy + sdy * scl);
                        bufA[off + x] = bufA[off + x] * (1f - bt) + samp * bt;
                    }
                }
            }

            // (c) Azimuthally-smoothed outer rim completion (r > 0.895*srcR) -> zero dark-sky or cloud bleed
            for (int a = 0; a < N_ANG; a++) {
                double ang = -Math.PI + (2.0 * Math.PI * a) / N_ANG;
                ring[a] = bghdSampleBilinear1D(
                    bufA, sw, sh,
                    srcCx + (float) Math.cos(ang) * rSamp,
                    srcCy + (float) Math.sin(ang) * rSamp
                );
            }
            for (int a = 0; a < N_ANG; a++) {
                float acc = 0f, swt = 0f;
                for (int k = -18; k <= 18; k++) {
                    float wt = (float) Math.exp(-0.5 * (k / 7.5) * (k / 7.5));
                    int idx = (a + k + N_ANG) % N_ANG;
                    acc += ring[idx] * wt;
                    swt += wt;
                }
                smRing[a] = acc / swt;
            }
            for (int y = 0; y < sh; y++) {
                float dy = y - srcCy;
                int off = y * sw;
                for (int x = 0; x < sw; x++) {
                    float dx = x - srcCx;
                    float dist = (float) Math.hypot(dx, dy);
                    if (dist > srcR * 0.895f && dist < srcR * 1.12f) {
                        float rb = bghdSmoothstep(srcR * 0.895f, srcR * 0.963f, dist);
                        int ai = ((int) Math.floor((Math.atan2(dy, dx) + Math.PI) / (2.0 * Math.PI) * N_ANG)) % N_ANG;
                        if (ai < 0) ai += N_ANG;
                        bufA[off + x] = bufA[off + x] * (1f - rb) + smRing[ai] * rb;
                    }
                }
            }

            // Pack healed channel directly into hPx
            for (int i = 0; i < n; i++) {
                int iv = Math.max(0, Math.min(255, Math.round(bufA[i])));
                hPx[i] |= (iv << shift);
            }
        }
        return hPx;
    }

    private static float[] bghdComputeMoonLumStats(
            int[] hPx, int sw, int sh, float srcCx, float srcCy, float srcR) {
        // Exact 256-bin histogram percentiles (zero float[sw*sh] allocation!)
        int[] hist = new int[256];
        int total = 0;
        float rLim2 = (srcR * 0.92f) * (srcR * 0.92f);
        for (int y = 0; y < sh; y++) {
            float dy = y - srcCy;
            float dy2 = dy * dy;
            int off = y * sw;
            for (int x = 0; x < sw; x++) {
                float dx = x - srcCx;
                if (dx * dx + dy2 < rLim2) {
                    int p = hPx[off + x];
                    int lum = Math.max(0, Math.min(255,
                        Math.round(0.299f * ((p >>> 16) & 0xFF) + 0.587f * ((p >>> 8) & 0xFF) + 0.114f * (p & 0xFF))));
                    hist[lum]++;
                    total++;
                }
            }
        }
        if (total <= 50) {
            return new float[] { 198f, 50f };
        }
        int targetLo = (int) Math.round(0.04 * (total - 1));
        int targetHi = (int) Math.round(0.96 * (total - 1));
        int cum = 0;
        float dpLo = 198f, dpHi = 248f;
        boolean gotLo = false;
        for (int b = 0; b < 256; b++) {
            cum += hist[b];
            if (!gotLo && cum > targetLo) {
                dpLo = (float) b;
                gotLo = true;
            }
            if (cum > targetHi) {
                dpHi = (float) b;
                break;
            }
        }
        return new float[] { dpLo, Math.max(28f, dpHi - dpLo) };
    }

    private static int[] bghdBuildEclipseMoonPixels(
            int[] hPx, int sw, int sh,
            float srcCx, float srcCy, float srcR, float dpLo, float dpSpan) {
        final int CW = 960;
        final float HALF = CW * 0.5f;
        final float MR = 346.0f;
        final float moonScale = srcR / MR;

        // Precompute exact radial LUTs matching build_ui_theme.py:1425-1455
        final int LUT_N = 520;
        float[] limbLut = new float[LUT_N];
        float[] haloALut = new float[LUT_N];
        float[] hRLut = new float[LUT_N];
        float[] hGLut = new float[LUT_N];
        for (int d = 0; d < LUT_N; d++) {
            double dd = (double) d;
            double inB = Math.exp(-Math.pow(dd / 24.0, 1.55));
            double inCore = Math.exp(-Math.pow(dd / 8.5, 1.70));
            limbLut[d] = bghdClamp((float) (inB * 0.68 + inCore * 0.32), 0f, 1f);

            double ha = 0.54 * Math.exp(-Math.pow(dd / 24.0, 1.50))
                      + 0.34 * Math.exp(-Math.pow(dd / 66.0, 1.45))
                      + 0.12 * Math.exp(-Math.pow(dd / 128.0, 1.50));
            haloALut[d] = (float) ha;

            double tAq = 1.0 - Math.exp(-Math.pow(dd / 22.0, 1.35));
            double tCy = 1.0 - Math.exp(-Math.pow(dd / 74.0, 1.30));
            hRLut[d] = (float) (254.0 * (1.0 - tAq) + (140.0 * (1.0 - tCy) + 56.0 * tCy) * tAq);
            hGLut[d] = (float) (255.0 * (1.0 - tAq) + (246.0 * (1.0 - tCy) + 186.0 * tCy) * tAq);
        }

        int[] outPx = new int[CW * CW];
        float[] tmpRgb = new float[3];
        for (int y = 0; y < CW; y++) {
            float dy = y - HALF;
            float dy2 = dy * dy;
            int oOff = y * CW;
            for (int x = 0; x < CW; x++) {
                float dx = x - HALF;
                float cdist = (float) Math.sqrt(dx * dx + dy2);
                if (cdist >= HALF) {
                    outPx[oOff + x] = 0;
                    continue;
                }
                float edgeFade = bghdSmoothstep(HALF, HALF - 56f, cdist);
                int dOutI = Math.min(LUT_N - 1, Math.max(0, (int) (cdist - MR + 0.5f)));
                float haloA = haloALut[dOutI] * edgeFade;
                float discC = bghdSmoothstep(MR + 1.5f, MR - 2.5f, cdist);
                float totA = discC + (1f - discC) * haloA;
                if (totA <= 0.002f) {
                    outPx[oOff + x] = 0;
                    continue;
                }

                float hr = hRLut[dOutI];
                float hg = hGLut[dOutI];
                float hb = 255f;

                float r = hr, g = hg, b = hb;
                if (discC > 0f) {
                    bghdSampleBilinearPackedRgb(hPx, sw, sh, srcCx + dx * moonScale, srcCy + dy * moonScale, tmpRgb);
                    float mLum = 0.299f * tmpRgb[0] + 0.587f * tmpRgb[1] + 0.114f * tmpRgb[2];
                    float mareT = bghdClamp((mLum - dpLo) / dpSpan, 0f, 1f);
                    mareT = 0.18f + 0.82f * (float) Math.pow(mareT, 0.92);
                    float mrC = bghdClamp((170f + 66f * mareT) * 0.84f + tmpRgb[0] * 0.90f * 0.16f, 0f, 250f);
                    float mgC = bghdClamp((180f + 61f * mareT) * 0.84f + tmpRgb[1] * 0.90f * 0.16f, 0f, 250f);
                    float mbC = bghdClamp((214f + 38f * mareT) * 0.84f + tmpRgb[2] * 0.90f * 0.16f, 0f, 250f);

                    int dInI = Math.min(LUT_N - 1, Math.max(0, (int) (MR - cdist + 0.5f)));
                    float limbW = limbLut[dInI];
                    mrC = mrC * (1f - limbW) + 254f * limbW;
                    mgC = mgC * (1f - limbW) + 255f * limbW;
                    mbC = mbC * (1f - limbW) + 255f * limbW;

                    r = hr * (1f - discC) + mrC * discC;
                    g = hg * (1f - discC) + mgC * discC;
                    b = hb * (1f - discC) + mbC * discC;
                }

                int ir = Math.max(0, Math.min(255, Math.round(r)));
                int ig = Math.max(0, Math.min(255, Math.round(g)));
                int ib = Math.max(0, Math.min(255, Math.round(b)));
                int ia = Math.max(0, Math.min(255, Math.round(totA * 255f)));
                outPx[oOff + x] = (ia << 24) | (ir << 16) | (ig << 8) | ib;
            }
        }
        return outPx;
    }

    private static int[] bghdBuildMainMenuPixels(
            int[] hPx, float[] defFillKanji, int sw, int sh,
            float srcCx, float srcCy, float srcR, float dpLo, float dpSpan,
            int kwOut, int khOut, int kanjiXpos, int kanjiYpos) {
        final int W = 1920;
        final int H = 1080;
        final float MCX = 1330.5f;
        final float MCY = 495.5f;
        final float MR = 346.0f;

        float[] sxGLut = new float[W];
        float[] mxFLut = new float[W];
        for (int x = 0; x < W; x++) {
            float nx = x / (float) W;
            sxGLut[x] = (float) Math.pow(nx, 0.90);
            mxFLut[x] = bghdSmoothstep(0.24f, 0.66f, nx);
        }
        final int GLOW_LUT_N = 2400;
        float[] gLutR = new float[GLOW_LUT_N], gLutG = new float[GLOW_LUT_N], gLutB = new float[GLOW_LUT_N];
        for (int d = 0; d < GLOW_LUT_N; d++) {
            float dOut = Math.max(0f, d - MR);
            float wideG = (float) Math.exp(-Math.pow(d / 700.0, 1.75));
            float midG = (float) Math.exp(-Math.pow(dOut / 170.0, 1.52));
            float nearG = (float) Math.exp(-Math.pow(dOut / 42.0, 1.52));
            float limbK = (float) Math.exp(-Math.pow(dOut / 11.0, 1.55));
            gLutR[d] = 14f * wideG + 24f * midG + 54f * nearG + 84f * limbK;
            gLutG[d] = 25f * wideG + 38f * midG + 68f * nearG + 92f * limbK;
            gLutB[d] = 52f * wideG + 64f * midG + 96f * nearG + 112f * limbK;
        }
        float[] rimBloomLut = new float[400];
        for (int d = 0; d < 400; d++) {
            rimBloomLut[d] = (float) Math.exp(-Math.pow(d / 18.0, 1.65)) * 0.36f;
        }

        int[] outPx = new int[W * H];
        float[] tmpRgb = new float[3];
        final float moonScale = srcR / MR;
        for (int y = 0; y < H; y++) {
            float ny = y / (float) H;
            float dyM = y - MCY;
            float dyM2 = dyM * dyM;
            int rowOff = y * W;
            float mistY = y > 690
                ? bghdSmoothstep(690f, 920f, (float) y) * (1f - 0.35f * bghdSmoothstep(980f, 1080f, (float) y))
                : 0f;
            for (int x = 0; x < W; x++) {
                float sxG = sxGLut[x];
                float trR = 4f + 9f * sxG, brR = 7f + 15f * sxG;
                float trG = 7f + 21f * sxG, brG = 11f + 31f * sxG;
                float trB = 18f + 54f * sxG, brB = 26f + 70f * sxG;
                float r = trR + (brR - trR) * ny;
                float g = trG + (brG - trG) * ny;
                float b = trB + (brB - trB) * ny;

                float dxM = x - MCX;
                float mdist = (float) Math.sqrt(dxM * dxM + dyM2);
                int di = Math.min(GLOW_LUT_N - 1, (int) mdist);
                r += gLutR[di];
                g += gLutG[di];
                b += gLutB[di];

                if (mdist < MR + 3.0f) {
                    float discA = bghdSmoothstep(MR + 2.5f, MR - 5.0f, mdist);
                    if (discA > 0f) {
                        bghdSampleBilinearPackedRgb(hPx, sw, sh, srcCx + dxM * moonScale, srcCy + dyM * moonScale, tmpRgb);
                        float mLum = 0.299f * tmpRgb[0] + 0.587f * tmpRgb[1] + 0.114f * tmpRgb[2];
                        float dmT = bghdClamp((mLum - dpLo) / dpSpan, 0f, 1f);
                        dmT = 0.22f + 0.78f * dmT;
                        float mrC = (186f + 58f * dmT) * 0.80f + tmpRgb[0] * 0.20f;
                        float mgC = (194f + 53f * dmT) * 0.80f + tmpRgb[1] * 0.20f;
                        float mbC = (220f + 35f * dmT) * 0.80f + tmpRgb[2] * 0.20f;
                        int dInI = Math.min(399, Math.max(0, (int) (MR - mdist)));
                        float rimBloom = rimBloomLut[dInI];
                        mrC += (252f - mrC) * rimBloom;
                        mgC += (254f - mgC) * rimBloom;
                        mbC += (255f - mbC) * rimBloom;
                        r += (mrC - r) * discA;
                        g += (mgC - g) * discA;
                        b += (mbC - b) * discA;
                    }
                }

                if (mistY > 0.001f && mxFLut[x] > 0.001f) {
                    float nx = x / (float) W;
                    float wave = 0.65f + 0.35f * (float) (Math.sin(nx * 9.5 + 0.7) * Math.cos(ny * 14.0 - nx * 4.0));
                    float ma = mistY * mxFLut[x] * wave * 0.22f;
                    r += (42f - r) * ma;
                    g += (68f - g) * ma;
                    b += (128f - b) * ma;
                }

                int ir = r < 0f ? 0 : (r > 255f ? 255 : (int) (r + 0.5f));
                int ig = g < 0f ? 0 : (g > 255f ? 255 : (int) (g + 0.5f));
                int ib = b < 0f ? 0 : (b > 255f ? 255 : (int) (b + 0.5f));
                outPx[rowOff + x] = 0xFF000000 | (ir << 16) | (ig << 8) | ib;
            }
        }

        // Subtle deterministic starfield outside moon + halo
        Random rng = new Random(2000L);
        for (int i = 0; i < 140; i++) {
            float sx = 140f + rng.nextFloat() * (W - 180f);
            float sy = 24f + rng.nextFloat() * (H * 0.68f);
            float sd = (float) Math.hypot(sx - MCX, sy - MCY);
            if (sd < MR + 72f) continue;
            float leftSoft = sx < 540f ? bghdSmoothstep(140f, 540f, sx) : 1f;
            float bright = (0.28f + 0.58f * rng.nextFloat()) * leftSoft;
            float rad = rng.nextFloat() < 0.16f ? 2.0f : 1.1f;
            int ix0 = Math.max(0, (int) (sx - 3)), ix1 = Math.min(W - 1, (int) (sx + 3));
            int iy0 = Math.max(0, (int) (sy - 3)), iy1 = Math.min(H - 1, (int) (sy + 3));
            for (int py = iy0; py <= iy1; py++) {
                for (int px = ix0; px <= ix1; px++) {
                    float d = (float) Math.hypot(px - sx, py - sy);
                    float sa = (float) Math.exp(-d * d / (rad * rad)) * bright;
                    if (sa > 0.01f) {
                        int p = outPx[py * W + px];
                        int pr = Math.min(255, Math.round(((p >>> 16) & 0xFF) + 195f * sa));
                        int pg = Math.min(255, Math.round(((p >>> 8) & 0xFF) + 215f * sa));
                        int pb = Math.min(255, Math.round((p & 0xFF) + 255f * sa));
                        outPx[py * W + px] = 0xFF000000 | (pr << 16) | (pg << 8) | pb;
                    }
                }
            }
        }

        // Composite crisp 2x-SS SDF sumi-indigo `月姫` calligraphy at exact (1150, 160) alignment
        if (defFillKanji != null) {
            for (int y = 0; y < khOut; y++) {
                int dy = kanjiYpos + y;
                if (dy < 0 || dy >= H) continue;
                float nyK = y / (float) Math.max(1, khOut - 1);
                float inkR = 6f + 6f * nyK;
                float inkG = 12f + 12f * nyK;
                float inkB = 30f + 24f * nyK;
                int kOff = y * kwOut;
                int oOff = dy * W;
                for (int x = 0; x < kwOut; x++) {
                    int dx = kanjiXpos + x;
                    if (dx < 0 || dx >= W) continue;
                    float a = defFillKanji[kOff + x];
                    if (a > 0.003f) {
                        int p = outPx[oOff + dx];
                        int pr = Math.round(((p >>> 16) & 0xFF) * (1f - a) + inkR * a);
                        int pg = Math.round(((p >>> 8) & 0xFF) * (1f - a) + inkG * a);
                        int pb = Math.round((p & 0xFF) * (1f - a) + inkB * a);
                        outPx[oOff + dx] = 0xFF000000 | (pr << 16) | (pg << 8) | pb;
                    }
                }
            }
        }
        return outPx;
    }

    private static int bghdWriteTitleArtSetFromPixels(
            int[] srcPx, int sw, int sh,
            String outMainWebp, String outEclipseMoonPng, String outEclipseKanjiPng, int quality) {
        final int KW_OUT = 360;
        final int KH_OUT = 670;
        final int KANJI_XPOS = 1150;
        final int KANJI_YPOS = 160;
        final int SS = 2;
        final int WS_E = KW_OUT * SS;
        final int HS_E = KH_OUT * SS;

        int n = sw * sh;
        float[] sLum = new float[n];
        for (int i = 0; i < n; i++) {
            int px = srcPx[i];
            sLum[i] = 0.299f * ((px >>> 16) & 0xFF)
                    + 0.587f * ((px >>> 8) & 0xFF)
                    + 0.114f * (px & 0xFF);
        }

        // 1. Adaptive full-moon circle detection
        float[] mParams = bghdDetectMoonParams(sLum, sw, sh);
        float skyL = mParams[0], moonL = mParams[1], dyn = mParams[2];
        float srcCx = mParams[3], srcCy = mParams[4], srcR = mParams[5];

        // 2. Extract clean `月姫` calligraphy -> 2x-SS exact Euclidean SDF on 720x1340 canvas
        float[] sdfE = bghdExtractKanjiSdf(sLum, sw, sh, skyL, moonL, dyn, srcCx, srcCy, srcR, WS_E, HS_E, SS);
        float[] defFillKanji = null;
        if (sdfE != null && outMainWebp != null && !outMainWebp.isEmpty()) {
            defFillKanji = new float[KW_OUT * KH_OUT];
            float fScale = 1f / (0.55f * SS);
            float invS2 = 1f / (float) (SS * SS);
            for (int y = 0; y < KH_OUT; y++) {
                int sy0 = y * SS;
                int oOff = y * KW_OUT;
                for (int x = 0; x < KW_OUT; x++) {
                    int sx0 = x * SS;
                    float sum = 0f;
                    for (int dy = 0; dy < SS; dy++) {
                        int sOff = (sy0 + dy) * WS_E + sx0;
                        for (int dx = 0; dx < SS; dx++) {
                            sum += bghdClamp(0.5f - sdfE[sOff + dx] * fScale, 0f, 1f);
                        }
                    }
                    defFillKanji[oOff + x] = sum * invS2;
                }
            }
        }

        // Write Eclipse Alabaster Kanji PNG first, then release sdfE immediately
        int totalWritten = 0;
        boolean wantKanji = (outEclipseKanjiPng != null && !outEclipseKanjiPng.isEmpty());
        boolean wroteKanji = false;
        if (wantKanji) {
            bghdSafeDelete(outEclipseKanjiPng);
            if (sdfE != null) {
                int[] kanjiPx = bghdBuildEclipseKanjiPixels(sdfE, WS_E, HS_E, KW_OUT, KH_OUT, SS);
                sdfE = null;
                Bitmap kBm = null;
                try {
                    kBm = Bitmap.createBitmap(KW_OUT, KH_OUT, Bitmap.Config.ARGB_8888);
                    kBm.setPixels(kanjiPx, 0, KW_OUT, 0, 0, KW_OUT, KH_OUT);
                    kanjiPx = null;
                    int kBytes = bghdWriteBitmap(kBm, outEclipseKanjiPng, Bitmap.CompressFormat.PNG, 100);
                    if (kBytes > 0) {
                        totalWritten += kBytes;
                        wroteKanji = true;
                    }
                } finally {
                    if (kBm != null) kBm.recycle();
                }
            }
        }
        sdfE = null;

        // 3. Build compact kanji heal mask, free sLum immediately, then heal moon sequentially per channel
        byte[] kMaskB = bghdBuildKanjiHealMask(sLum, sw, sh, skyL, dyn, srcCx, srcCy, srcR);
        sLum = null;

        int[] hPx = bghdHealTitleSourcePixels(srcPx, kMaskB, sw, sh, srcCx, srcCy, srcR);
        srcPx = null;
        kMaskB = null;

        float[] lumStats = bghdComputeMoonLumStats(hPx, sw, sh, srcCx, srcCy, srcR);
        float dpLo = lumStats[0];
        float dpSpan = lumStats[1];

        // 4. Synthesize Standalone Eclipse Full Moon PNG (only if kanji succeeded when both were requested)
        boolean wantMoon = (outEclipseMoonPng != null && !outEclipseMoonPng.isEmpty());
        if (wantMoon) {
            bghdSafeDelete(outEclipseMoonPng);
            if (!wantKanji || wroteKanji) {
                int[] moonPx = bghdBuildEclipseMoonPixels(hPx, sw, sh, srcCx, srcCy, srcR, dpLo, dpSpan);
                Bitmap mBm = null;
                try {
                    mBm = Bitmap.createBitmap(960, 960, Bitmap.Config.ARGB_8888);
                    mBm.setPixels(moonPx, 0, 960, 0, 0, 960, 960);
                    moonPx = null;
                    int mBytes = bghdWriteBitmap(mBm, outEclipseMoonPng, Bitmap.CompressFormat.PNG, 100);
                    if (mBytes > 0) {
                        totalWritten += mBytes;
                    }
                } finally {
                    if (mBm != null) mBm.recycle();
                }
            }
        }

        // 5. Synthesize 1920x1080 Default Serene Midnight-Blue Title Screen (gui/main_menu.webp)
        if (outMainWebp != null && !outMainWebp.isEmpty()) {
            int[] outPx = bghdBuildMainMenuPixels(
                hPx, defFillKanji, sw, sh, srcCx, srcCy, srcR, dpLo, dpSpan,
                KW_OUT, KH_OUT, KANJI_XPOS, KANJI_YPOS
            );
            hPx = null;
            defFillKanji = null;
            Bitmap outBm = null;
            try {
                outBm = Bitmap.createBitmap(1920, 1080, Bitmap.Config.ARGB_8888);
                outBm.setPixels(outPx, 0, 1920, 0, 0, 1920, 1080);
                outPx = null;
                int q = Math.max(1, Math.min(100, quality));
                int mainBytes = bghdWriteBitmap(outBm, outMainWebp, bghdWebpFormat(false), q);
                if (mainBytes <= 0) {
                    bghdSafeDelete(outMainWebp);
                    bghdSafeDelete(outEclipseMoonPng);
                    bghdSafeDelete(outEclipseKanjiPng);
                    return -1;
                }
                totalWritten += mainBytes;
            } finally {
                if (outBm != null) outBm.recycle();
            }
        }

        return totalWritten > 0 ? totalWritten : -1;
    }

    public static int bghdMakeTitleArtSet(
            String inPath, String outMainWebp, String outEclipseMoonPng, String outEclipseKanjiPng, int quality) {
        if (inPath == null || inPath.isEmpty()) {
            return -1;
        }
        if ((outMainWebp == null || outMainWebp.isEmpty())
                && (outEclipseMoonPng == null || outEclipseMoonPng.isEmpty())
                && (outEclipseKanjiPng == null || outEclipseKanjiPng.isEmpty())) {
            return -1;
        }
        Bitmap src = null;
        Bitmap resized = null;
        try {
            BitmapFactory.Options opts = new BitmapFactory.Options();
            opts.inScaled = false;
            opts.inPreferredConfig = Bitmap.Config.ARGB_8888;
            src = BitmapFactory.decodeFile(inPath, opts);
            if (src == null) {
                return -1;
            }
            int sw = src.getWidth();
            int sh = src.getHeight();
            if (sw <= 0 || sh <= 0) {
                return -1;
            }
            Bitmap work = src;
            // Cap unusually huge modded title1 images so healing stays fast & low-memory
            if (sw > 1280 || sh > 960) {
                double sc = Math.min(1280.0 / sw, 960.0 / sh);
                int nw = Math.max(64, (int) Math.round(sw * sc));
                int nh = Math.max(48, (int) Math.round(sh * sc));
                resized = Bitmap.createScaledBitmap(src, nw, nh, true);
                work = resized;
                sw = nw;
                sh = nh;
            }
            int[] srcPx = new int[sw * sh];
            work.getPixels(srcPx, 0, sw, 0, 0, sw, sh);
            // Release decoded bitmaps before allocating output buffers
            if (resized != null && resized != src) {
                resized.recycle();
                resized = null;
            }
            src.recycle();
            src = null;

            int rc = bghdWriteTitleArtSetFromPixels(
                srcPx, sw, sh, outMainWebp, outEclipseMoonPng, outEclipseKanjiPng, quality
            );
            if (rc <= 0) {
                bghdSafeDelete(outMainWebp);
                bghdSafeDelete(outEclipseMoonPng);
                bghdSafeDelete(outEclipseKanjiPng);
                return -1;
            }
            return rc;
        } catch (Throwable t) {
            bghdSafeDelete(outMainWebp);
            bghdSafeDelete(outEclipseMoonPng);
            bghdSafeDelete(outEclipseKanjiPng);
            Log.e("PythonSDLActivity", "bghdMakeTitleArtSet failed: " + inPath, t);
            return -1;
        } finally {
            if (resized != null && resized != src) resized.recycle();
            if (src != null) src.recycle();
        }
    }

    public static int bghdMakeSimpleTitleWebp(String inPath, String outPath, int quality) {
        return bghdMakeTitleArtSet(inPath, outPath, null, null, quality);
    }

    private static void bghdPutLe16(byte[] dst, int off, int val) {
        dst[off] = (byte) (val & 0xFF);
        dst[off + 1] = (byte) ((val >>> 8) & 0xFF);
    }

    private static void bghdPutLe32(byte[] dst, int off, int val) {
        dst[off] = (byte) (val & 0xFF);
        dst[off + 1] = (byte) ((val >>> 8) & 0xFF);
        dst[off + 2] = (byte) ((val >>> 16) & 0xFF);
        dst[off + 3] = (byte) ((val >>> 24) & 0xFF);
    }

    public static int bghdDecompressSpb(String inPath, String outPath) {
        if (inPath == null || inPath.isEmpty() || outPath == null || outPath.isEmpty()) {
            return -1;
        }
        FileInputStream fis = null;
        FileOutputStream fos = null;
        try {
            File inFile = new File(inPath);
            long fLen = inFile.length();
            if (fLen < 4 || fLen > 64L * 1024L * 1024L) {
                return -1;
            }
            byte[] data = new byte[(int) fLen];
            fis = new FileInputStream(inFile);
            int readOff = 0;
            while (readOff < data.length) {
                int r = fis.read(data, readOff, data.length - readOff);
                if (r < 0) {
                    break;
                }
                readOff += r;
            }
            fis.close();
            fis = null;
            if (readOff < 4) {
                return -1;
            }
            final int dataLen = readOff;
            final int width = ((data[0] & 0xFF) << 8) | (data[1] & 0xFF);
            final int height = ((data[2] & 0xFF) << 8) | (data[3] & 0xFF);
            if (width <= 0 || height <= 0 || width > 8192 || height > 8192) {
                return -1;
            }
            final int widthPad = (4 - (width * 3) % 4) % 4;
            final int rowStride = width * 3 + widthPad;
            final long imgSizeL = (long) rowStride * (long) height;
            if (imgSizeL <= 0 || imgSizeL > 128L * 1024L * 1024L) {
                return -1;
            }
            final int imgSize = (int) imgSizeL;
            final int totalSize = 54 + imgSize;
            final byte[] out = new byte[totalSize];

            // 54-byte uncompressed 24-bit bottom-up BMP header
            out[0] = 'B';
            out[1] = 'M';
            bghdPutLe32(out, 2, totalSize);
            bghdPutLe32(out, 10, 54);
            bghdPutLe32(out, 14, 40);
            bghdPutLe32(out, 18, width);
            bghdPutLe32(out, 22, height);
            bghdPutLe16(out, 26, 1);
            bghdPutLe16(out, 28, 24);
            bghdPutLe32(out, 34, imgSize);

            int pos = 4;
            int bitBuf = 0;
            int bitCnt = 0;
            final int npix = width * height;
            final byte[] decomp = new byte[npix + 4];

            for (int plane = 0; plane < 3; plane++) {
                // get_bits(8)
                while (bitCnt < 8) {
                    bitBuf = (bitBuf << 8) | (pos < dataLen ? (data[pos] & 0xFF) : 0);
                    pos++;
                    bitCnt += 8;
                }
                bitCnt -= 8;
                int c = bitBuf >>> bitCnt;
                bitBuf &= (1 << bitCnt) - 1;

                decomp[0] = (byte) c;
                int count = 1;
                while (true) {
                    // n = get_bits(3)
                    while (bitCnt < 3) {
                        bitBuf = (bitBuf << 8) | (pos < dataLen ? (data[pos] & 0xFF) : 0);
                        pos++;
                        bitCnt += 8;
                    }
                    bitCnt -= 3;
                    int n = bitBuf >>> bitCnt;
                    bitBuf &= (1 << bitCnt) - 1;

                    if (n == 0) {
                        byte bc = (byte) c;
                        decomp[count] = bc;
                        decomp[count + 1] = bc;
                        decomp[count + 2] = bc;
                        decomp[count + 3] = bc;
                        count += 4;
                    } else {
                        int m;
                        if (n == 7) {
                            while (bitCnt < 1) {
                                bitBuf = (bitBuf << 8) | (pos < dataLen ? (data[pos] & 0xFF) : 0);
                                pos++;
                                bitCnt += 8;
                            }
                            bitCnt -= 1;
                            int b1 = bitBuf >>> bitCnt;
                            bitBuf &= (1 << bitCnt) - 1;
                            m = b1 + 1;
                        } else {
                            m = n + 2;
                        }
                        for (int j = 0; j < 4; j++) {
                            if (m == 8) {
                                while (bitCnt < 8) {
                                    bitBuf = (bitBuf << 8) | (pos < dataLen ? (data[pos] & 0xFF) : 0);
                                    pos++;
                                    bitCnt += 8;
                                }
                                bitCnt -= 8;
                                c = bitBuf >>> bitCnt;
                                bitBuf &= (1 << bitCnt) - 1;
                            } else {
                                while (bitCnt < m) {
                                    bitBuf = (bitBuf << 8) | (pos < dataLen ? (data[pos] & 0xFF) : 0);
                                    pos++;
                                    bitCnt += 8;
                                }
                                bitCnt -= m;
                                int k = bitBuf >>> bitCnt;
                                bitBuf &= (1 << bitCnt) - 1;
                                if ((k & 1) != 0) {
                                    c = (c + (k >>> 1) + 1) & 0xFF;
                                } else {
                                    c = (c - (k >>> 1)) & 0xFF;
                                }
                            }
                            decomp[count++] = (byte) c;
                        }
                    }
                    if (count >= npix) {
                        break;
                    }
                }

                int pIdx = 0;
                for (int y = 0; y < height; y++) {
                    int bmpRowOff = 54 + (height - 1 - y) * rowStride + plane;
                    if ((y & 1) == 0) {
                        for (int x = 0; x < width; x++) {
                            out[bmpRowOff + x * 3] = decomp[pIdx++];
                        }
                    } else {
                        for (int x = width - 1; x >= 0; x--) {
                            out[bmpRowOff + x * 3] = decomp[pIdx++];
                        }
                    }
                }
            }

            File outFile = new File(outPath);
            File parent = outFile.getParentFile();
            if (parent != null && !parent.exists()) {
                parent.mkdirs();
            }
            fos = new FileOutputStream(outFile);
            fos.write(out);
            fos.flush();
            fos.close();
            fos = null;
            return totalSize;
        } catch (Throwable t) {
            Log.e("PythonSDLActivity", "bghdDecompressSpb failed: " + inPath, t);
            return -1;
        } finally {
            if (fis != null) {
                try { fis.close(); } catch (Exception ignored) {}
            }
            if (fos != null) {
                try { fos.close(); } catch (Exception ignored) {}
            }
        }
    }
""" + f"{BRIDGE_END}\n"

HOOK_BLOCK = f"""{HOOK_BEGIN}
        if (requestCode == BGHD_PICK_PACK_REQUEST) {{
            bghdHandlePackPickerResult(resultCode, resultData);
            super.onActivityResult(requestCode, resultCode, resultData);
            return;
        }}
{HOOK_END}
"""

REQUIRED_METHODS = (
    # Contract B: SAF file picker & storage bridge
    "bghdOpenPackPicker",
    "bghdGetPickerState",
    "bghdGetPickedName",
    "bghdGetPickedSize",
    "bghdDetachPickedFd",
    "bghdGetPickerError",
    "bghdClearPickerState",
    "bghdGetAvailableStorageBytes",
    # Contract C: on-device raw Tsukihime image & SPB conversion bridge
    "bghdConvertImageToWebp",
    "bghdSplitNscripterAlphaToWebp",
    "bghdMakePortraitPng",
    "bghdMakeSimpleTitleWebp",
    "bghdMakeTitleArtSet",
    "bghdDecompressSpb",
)

REL_JAVA = os.path.join(
    "renpyandroid", "src", "main", "java", "org", "renpy", "android", "PythonSDLActivity.java"
)


def strip_existing_patch(src: str) -> str:
    """Remove any previous BGHD patch blocks so re-patching is 100% idempotent."""
    for begin, end in (
        (IMPORTS_BEGIN, IMPORTS_END),
        (HOOK_BEGIN, HOOK_END),
    ):
        pat = re.compile(re.escape(begin) + r".*?" + re.escape(end) + r"\r?\n?", re.S)
        src = pat.sub("", src)
    bridge_pat = re.compile(r"(?:\r?\n)*" + re.escape(BRIDGE_BEGIN) + r".*?" + re.escape(BRIDGE_END) + r"\r?\n?", re.S)
    src = bridge_pat.sub("\n", src)
    return src


def apply_patch_text(src: str) -> str:
    """Apply Contract B imports, static methods, onActivityResult hook, and null-safe log."""
    clean = strip_existing_patch(src)

    # 1. Insert imports right after `import android.net.Uri;`
    anchor_imp = "import android.net.Uri;"
    if anchor_imp not in clean:
        raise RuntimeError(f"Could not locate import anchor `{anchor_imp}` in PythonSDLActivity.java")
    clean = clean.replace(anchor_imp + "\n", anchor_imp + "\n" + IMPORTS_BLOCK, 1)

    # 2. Make stock onActivityResult log null-safe (prevents NPE when resultData is null)
    stock_log = 'Log.v("python", "onActivityResult(" + requestCode + ", " + resultCode + ", " + resultData.toString() + ")");'
    safe_log = 'Log.v("python", "onActivityResult(" + requestCode + ", " + resultCode + ", " + (resultData != null ? resultData.toString() : "null") + ")");'
    if stock_log in clean:
        clean = clean.replace(stock_log, safe_log, 1)

    # 3. Insert hook at start of onActivityResult(...)
    m_oar = re.search(
        r"(protected\s+void\s+onActivityResult\s*\(\s*int\s+requestCode\s*,\s*int\s+resultCode\s*,\s*Intent\s+resultData\s*\)\s*\{\r?\n)",
        clean,
    )
    if not m_oar:
        raise RuntimeError("Could not locate `protected void onActivityResult(int requestCode, int resultCode, Intent resultData)`")
    pos = m_oar.end()
    clean = clean[:pos] + HOOK_BLOCK + clean[pos:]

    # 4. Insert Contract B bridge methods right before final class closing brace `}`
    last_brace = clean.rfind("}")
    if last_brace == -1:
        raise RuntimeError("Could not locate closing brace of PythonSDLActivity")
    clean = clean[:last_brace].rstrip() + "\n\n" + BRIDGE_BLOCK + "}\n"

    return clean


def is_patched(src: str) -> bool:
    return (
        IMPORTS_BEGIN in src
        and BRIDGE_BEGIN in src
        and HOOK_BEGIN in src
        and all(f" {m}(" in src for m in REQUIRED_METHODS)
    )


def target_java_files(rapt_dir: str):
    """Return existing PythonSDLActivity.java paths inside RAPT prototype/ and project/."""
    targets = []
    for sub in ("prototype", "project"):
        p = os.path.join(rapt_dir, sub, REL_JAVA)
        if os.path.isfile(p):
            targets.append(p)
    return targets


def patch_rapt(rapt_dir: str, check_only: bool = False, revert: bool = False) -> list[str]:
    targets = target_java_files(rapt_dir)
    if not targets:
        raise FileNotFoundError(f"No PythonSDLActivity.java found under {rapt_dir}/(prototype|project)/{REL_JAVA}")

    changed = []
    for path in targets:
        with open(path, "r", encoding="utf-8") as f:
            orig = f.read()

        if check_only:
            if not is_patched(orig):
                raise RuntimeError(f"Not patched: {path}")
            continue

        new_txt = strip_existing_patch(orig) if revert else apply_patch_text(orig)
        if not revert and not is_patched(new_txt):
            raise RuntimeError(f"Post-patch verification failed on {path}")

        if new_txt != orig:
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(new_txt)
            changed.append(path)

    return changed


def main():
    ap = argparse.ArgumentParser(description="Patch Ren'Py RAPT PythonSDLActivity.java with Contract B SAF bridge.")
    ap.add_argument("--rapt-dir", required=True, help="Path to Ren'Py SDK rapt/ directory")
    ap.add_argument("--check", action="store_true", help="Verify patch is present without modifying files")
    ap.add_argument("--revert", action="store_true", help="Remove BGHD patch blocks")
    args = ap.parse_args()

    rapt_dir = os.path.abspath(args.rapt_dir)
    if args.check:
        patch_rapt(rapt_dir, check_only=True)
        print(f"[OK] Verified Contract B SAF bridge in {target_java_files(rapt_dir)}")
        return

    changed = patch_rapt(rapt_dir, revert=args.revert)
    action = "Reverted" if args.revert else "Patched"
    print(f"[OK] {action} RAPT PythonSDLActivity.java ({len(changed)} file(s) updated, {len(target_java_files(rapt_dir))} checked).")


if __name__ == "__main__":
    main()
