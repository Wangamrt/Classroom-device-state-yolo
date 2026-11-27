package vn.edu.utc.devicewatch.data

import android.content.Context
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.core.stringPreferencesKey
import androidx.datastore.preferences.preferencesDataStore
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map

data class AppSettings(
    val serverUrl: String = DEFAULT_SERVER,
    val note: String = "",
    /** Giờ giả lập dạng yyyy-MM-ddTHH:mm, rỗng = giờ thật. Chỉ có tác dụng khi server bật DEMO_MODE. */
    val simulatedAt: String = "",
) {
    companion object {
        // Mặc định lấy từ lúc build (CI đặt qua biến DEFAULT_SERVER_URL); người dùng vẫn sửa được trong Cài đặt.
        val DEFAULT_SERVER: String = vn.edu.utc.devicewatch.BuildConfig.DEFAULT_SERVER_URL
    }
}

/** Chuẩn hóa địa chỉ server: bỏ khoảng trắng và '/' cuối; thiếu http(s):// thì tự thêm
 *  (IP/localhost trong mạng nội bộ dùng http, tên miền như *.trycloudflare.com dùng https). */
fun normalizeServerUrl(raw: String): String {
    val s = raw.trim().trimEnd('/')
    if (s.startsWith("http://") || s.startsWith("https://")) return s
    val lan = s.firstOrNull()?.isDigit() == true || s.startsWith("localhost")
    return (if (lan) "http://" else "https://") + s
}

private val Context.dataStore by preferencesDataStore("settings")

class SettingsStore(private val context: Context) {
    private val kServer = stringPreferencesKey("server_url")
    private val kNote = stringPreferencesKey("note")
    private val kAt = stringPreferencesKey("simulated_at")

    val settings: Flow<AppSettings> = context.dataStore.data.map {
        AppSettings(it[kServer] ?: AppSettings.DEFAULT_SERVER, it[kNote] ?: "", it[kAt] ?: "")
    }

    suspend fun save(s: AppSettings) {
        context.dataStore.edit {
            it[kServer] = normalizeServerUrl(s.serverUrl)
            it[kNote] = s.note.trim()
            it[kAt] = s.simulatedAt.trim()
        }
    }
}
