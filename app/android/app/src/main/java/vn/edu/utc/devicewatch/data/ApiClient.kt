package vn.edu.utc.devicewatch.data

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import okhttp3.HttpUrl.Companion.toHttpUrl
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.MultipartBody
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.asRequestBody
import java.io.File
import java.io.IOException

class ApiException(message: String) : IOException(message)

/** Gọi REST API của server cảnh báo (app/server). */
class ApiClient(baseUrl: String, private val http: OkHttpClient) {
    private val base = baseUrl.trim().trimEnd('/')
    private val json = Json { ignoreUnknownKeys = true }

    fun absolute(path: String): String = base + path

    suspend fun meta(): Meta = get("/api/meta")
    suspend fun buildings(): List<Building> = get("/api/buildings")
    suspend fun rooms(buildingCode: String): List<Room> = get("/api/buildings/$buildingCode/rooms")

    suspend fun roomStatus(roomId: Int, at: String?): RoomStatus {
        val url = absolute("/api/rooms/$roomId/status").toHttpUrl().newBuilder()
            .apply { if (!at.isNullOrBlank()) addQueryParameter("at", at) }.build()
        return call(Request.Builder().url(url).build())
    }

    suspend fun submitReport(roomId: Int, file: File, mime: String, note: String?, at: String?): ReportResult {
        val body = MultipartBody.Builder().setType(MultipartBody.FORM)
            .addFormDataPart("room_id", roomId.toString())
            .addFormDataPart("file", file.name, file.asRequestBody(mime.toMediaType()))
            .apply {
                if (!note.isNullOrBlank()) addFormDataPart("note", note)
                if (!at.isNullOrBlank()) addFormDataPart("at", at)
            }.build()
        return call(Request.Builder().url(absolute("/api/reports")).post(body).build())
    }

    suspend fun imageBytes(path: String): ByteArray = withContext(Dispatchers.IO) {
        http.newCall(Request.Builder().url(absolute(path)).build()).execute().use { r ->
            if (!r.isSuccessful) throw ApiException("Không tải được ảnh (HTTP ${r.code})")
            r.body!!.bytes()
        }
    }

    private suspend inline fun <reified T> get(path: String): T =
        call(Request.Builder().url(absolute(path)).build())

    private suspend inline fun <reified T> call(req: Request): T = withContext(Dispatchers.IO) {
        val text = try {
            http.newCall(req).execute().use { r ->
                val s = r.body?.string().orEmpty()
                if (!r.isSuccessful) throw ApiException(detailOf(s) ?: "Lỗi server (HTTP ${r.code})")
                s
            }
        } catch (e: ApiException) {
            throw e
        } catch (e: IOException) {
            throw ApiException("Không kết nối được server $base. Kiểm tra Wi-Fi và địa chỉ server trong Cài đặt.")
        }
        json.decodeFromString<T>(text)
    }

    private fun detailOf(body: String): String? = runCatching {
        json.parseToJsonElement(body).jsonObject["detail"]?.jsonPrimitive?.content
    }.getOrNull()
}
