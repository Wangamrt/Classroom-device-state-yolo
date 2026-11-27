package vn.edu.utc.devicewatch.ui

import android.app.Application
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import okhttp3.OkHttpClient
import vn.edu.utc.devicewatch.data.ApiClient
import vn.edu.utc.devicewatch.data.AppSettings
import vn.edu.utc.devicewatch.data.Building
import vn.edu.utc.devicewatch.data.Meta
import vn.edu.utc.devicewatch.data.ReportResult
import vn.edu.utc.devicewatch.data.Room
import vn.edu.utc.devicewatch.data.RoomStatus
import vn.edu.utc.devicewatch.data.SettingsStore
import vn.edu.utc.devicewatch.data.normalizeServerUrl
import java.io.File
import java.util.concurrent.TimeUnit

data class UiState(
    val settings: AppSettings = AppSettings(),
    val meta: Meta? = null,
    val buildings: List<Building> = emptyList(),
    val building: Building? = null,
    val rooms: List<Room> = emptyList(),
    val room: Room? = null,
    val roomStatus: RoomStatus? = null,
    val loading: Boolean = false,
    val error: String? = null,
    val uploading: Boolean = false,
    val result: ReportResult? = null,
    val resultImage: Bitmap? = null,
)

class AppViewModel(app: Application) : AndroidViewModel(app) {
    private val store = SettingsStore(app)
    private val http = OkHttpClient.Builder()
        .connectTimeout(10, TimeUnit.SECONDS)
        .readTimeout(120, TimeUnit.SECONDS)  // video có thể mất vài chục giây trên server
        .writeTimeout(120, TimeUnit.SECONDS)
        .build()
    private val _state = MutableStateFlow(UiState())
    val state: StateFlow<UiState> = _state.asStateFlow()

    private val api get() = ApiClient(_state.value.settings.serverUrl, http)

    /** Giờ giả lập chỉ gửi đi khi server đang ở chế độ demo. */
    private val simulatedAt get() = _state.value.run { if (meta?.demoMode == true) settings.simulatedAt else null }

    init {
        viewModelScope.launch {
            _state.update { it.copy(settings = store.settings.first()) }
            refresh()
        }
    }

    fun refresh() = launchLoading {
        val meta = api.meta()
        val buildings = api.buildings()
        _state.update { it.copy(meta = meta, buildings = buildings) }
        val b = _state.value.building?.let { cur -> buildings.find { it.code == cur.code } } ?: buildings.firstOrNull()
        if (b != null) loadRooms(b)
    }

    fun selectBuilding(b: Building) = launchLoading { loadRooms(b) }

    private suspend fun loadRooms(b: Building) {
        val rooms = api.rooms(b.code)
        _state.update { it.copy(building = b, rooms = rooms, room = null, roomStatus = null) }
    }

    fun selectRoom(r: Room) = launchLoading {
        _state.update { it.copy(room = r, roomStatus = null) }
        val st = api.roomStatus(r.id, simulatedAt)
        _state.update { it.copy(roomStatus = st) }
    }

    fun saveSettings(s: AppSettings) = viewModelScope.launch {
        store.save(s)
        _state.update { it.copy(settings = s.copy(serverUrl = normalizeServerUrl(s.serverUrl))) }
        refresh()
    }

    fun submit(file: File, mime: String, onDone: () -> Unit) {
        val room = _state.value.room ?: return
        viewModelScope.launch {
            _state.update { it.copy(uploading = true, error = null, result = null, resultImage = null) }
            try {
                val r = api.submitReport(room.id, file, mime, _state.value.settings.note, simulatedAt)
                // Báo cáo đã lưu (và đã gửi Telegram nếu cần) ngay khi submitReport trả về.
                // Tải ảnh lỗi (mạng chập chờn, tunnel đổi) thì vẫn hiện kết quả, chỉ thiếu ảnh.
                val bmp = try {
                    val bytes = api.imageBytes(r.imageUrl)
                    BitmapFactory.decodeByteArray(bytes, 0, bytes.size)
                } catch (e: Exception) {
                    null
                }
                _state.update { it.copy(result = r, resultImage = bmp) }
                onDone()
            } catch (e: Exception) {
                _state.update { it.copy(error = e.message ?: e.toString()) }
            } finally {
                _state.update { it.copy(uploading = false) }
                file.delete()
            }
        }
    }

    fun clearError() = _state.update { it.copy(error = null) }

    private fun launchLoading(block: suspend () -> Unit) = viewModelScope.launch {
        _state.update { it.copy(loading = true, error = null) }
        try {
            block()
        } catch (e: Exception) {
            _state.update { it.copy(error = e.message ?: e.toString()) }
        } finally {
            _state.update { it.copy(loading = false) }
        }
    }
}
