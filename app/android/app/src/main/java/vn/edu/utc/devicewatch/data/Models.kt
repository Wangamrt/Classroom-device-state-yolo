package vn.edu.utc.devicewatch.data

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

@Serializable
data class Meta(
    @SerialName("demo_mode") val demoMode: Boolean,
    @SerialName("simulated_data_notice") val notice: String,
)

@Serializable
data class Building(val code: String, val name: String, val kind: String, val floors: Int)

@Serializable
data class Room(val id: Int, val code: String, val floor: Int, val kind: String, val name: String? = null)

@Serializable
data class SessionInfo(
    @SerialName("course_name") val courseName: String,
    @SerialName("class_code") val classCode: String,
    val label: String,
    val start: String,
    val end: String,
)

@Serializable
data class RoomStatus(
    @SerialName("room_id") val roomId: Int,
    @SerialName("room_code") val roomCode: String,
    val kind: String,
    val occupied: Boolean,
    val reason: String,
    val current: SessionInfo? = null,
    val next: SessionInfo? = null,
)

@Serializable
data class DeviceRow(val type: String, val label: String, val on: Int, val off: Int, val watt: Int)

@Serializable
data class Decision(
    val alert: Boolean,
    @SerialName("send_telegram") val sendTelegram: Boolean,
    val reason: String,
)

@Serializable
data class ReportResult(
    @SerialName("report_id") val reportId: Int,
    @SerialName("room_code") val roomCode: String,
    @SerialName("media_type") val mediaType: String,
    val at: String,
    val counts: Map<String, Int>,
    val rows: List<DeviceRow>,
    @SerialName("devices_on") val devicesOn: Map<String, Int>,
    @SerialName("total_watt") val totalWatt: Int,
    @SerialName("frames_used") val framesUsed: Int,
    val ms: Double,
    val decision: Decision,
    @SerialName("room_status") val roomStatus: RoomStatus,
    @SerialName("telegram_status") val telegramStatus: String? = null,
    @SerialName("image_url") val imageUrl: String,
)
