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
        const val DEFAULT_SERVER = "http://192.168.1.10:8000"
    }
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
            it[kServer] = s.serverUrl.trim()
            it[kNote] = s.note.trim()
            it[kAt] = s.simulatedAt.trim()
        }
    }
}
