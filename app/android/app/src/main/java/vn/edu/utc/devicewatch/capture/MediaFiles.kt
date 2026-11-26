package vn.edu.utc.devicewatch.capture

import android.content.Context
import android.media.MediaMetadataRetriever
import android.net.Uri
import java.io.File

/** Tệp tạm trong cache cho ảnh/video sẽ gửi lên server (xóa sau khi gửi). */
fun newCacheFile(context: Context, ext: String): File =
    File(context.cacheDir, "capture_${System.currentTimeMillis()}.$ext")

/** Video dài quá [maxSeconds] (cho lệch 0,5 s do làm tròn)? Không đọc được thời lượng thì cho qua. */
fun isVideoTooLong(durationMs: Long?, maxSeconds: Int): Boolean =
    durationMs != null && durationMs > maxSeconds * 1000L + 500

/** Thời lượng video (ms) của [uri], null nếu không đọc được. */
fun videoDurationMs(context: Context, uri: Uri): Long? {
    // Không dùng .use{}: MediaMetadataRetriever chỉ là AutoCloseable từ API 29, app hỗ trợ từ API 26.
    val r = MediaMetadataRetriever()
    return try {
        r.setDataSource(context, uri)
        r.extractMetadata(MediaMetadataRetriever.METADATA_KEY_DURATION)?.toLongOrNull()
    } catch (e: Exception) {
        null
    } finally {
        r.release()
    }
}

/** Chép nội dung chọn từ thư viện vào cache; trả về (tệp, kiểu MIME) hoặc null nếu không phải ảnh/video. */
fun copyFromGallery(context: Context, uri: Uri): Pair<File, String>? {
    val mime = context.contentResolver.getType(uri) ?: return null
    val ext = when {
        mime == "image/png" -> "png"
        mime == "image/webp" -> "webp"
        mime.startsWith("image/") -> "jpg"
        mime == "video/3gpp" -> "3gp"
        mime == "video/quicktime" -> "mov"
        mime.startsWith("video/") -> "mp4"
        else -> return null
    }
    val out = newCacheFile(context, ext)
    context.contentResolver.openInputStream(uri)?.use { input -> out.outputStream().use { input.copyTo(it) } }
        ?: return null
    val sendMime = when (ext) { "jpg" -> "image/jpeg"; "mp4" -> "video/mp4"; else -> mime }
    return out to sendMime
}
