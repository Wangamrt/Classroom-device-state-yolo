package vn.edu.utc.devicewatch.data

import kotlinx.coroutines.test.runTest
import okhttp3.OkHttpClient
import okhttp3.mockwebserver.MockResponse
import okhttp3.mockwebserver.MockWebServer
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import java.io.File

class ApiClientTest {
    private lateinit var server: MockWebServer
    private lateinit var api: ApiClient
    private val sample = javaClass.classLoader!!.getResource("report_sample.json")!!.readText()

    @Before
    fun setUp() {
        server = MockWebServer().apply { start() }
        api = ApiClient(server.url("/").toString(), OkHttpClient())
    }

    @After
    fun tearDown() = server.shutdown()

    @Test
    fun parsesRealReportJson() = runTest {
        server.enqueue(MockResponse().setBody(sample))
        val f = File.createTempFile("img", ".jpg").apply { writeBytes(byteArrayOf(1, 2, 3)) }
        val r = api.submitReport(1, f, "image/jpeg", note = "MSSV 123", at = "2026-11-26T22:00")
        assertEquals(1, r.counts["aircon_on"])
        assertEquals(6, r.counts["fan_off"])
        assertTrue(r.decision.alert)
        assertTrue(r.decision.sendTelegram)
        assertEquals(mapOf("aircon" to 1), r.devicesOn)
        assertEquals(1000, r.totalWatt)
        assertEquals("Điều hòa", r.rows.first().label)
        assertTrue(r.imageUrl.startsWith("/api/reports/"))
        assertEquals(false, r.roomStatus.occupied)

        val req = server.takeRequest()
        assertEquals("/api/reports", req.path)
        val body = req.body.readUtf8()
        assertTrue(body.contains("name=\"room_id\"") && body.contains("name=\"file\"; filename=\"${f.name}\""))
        assertTrue(body.contains("MSSV 123") && body.contains("2026-11-26T22:00"))
    }

    @Test
    fun omitsAtWhenNull() = runTest {
        server.enqueue(MockResponse().setBody(sample))
        val f = File.createTempFile("img", ".jpg")
        api.submitReport(1, f, "image/jpeg", note = null, at = null)
        val body = server.takeRequest().body.readUtf8()
        assertTrue(!body.contains("name=\"at\"") && !body.contains("name=\"note\""))
    }

    @Test
    fun serverErrorDetailBecomesMessage() = runTest {
        server.enqueue(MockResponse().setResponseCode(422).setBody("""{"detail":"Video không có khung hình đọc được"}"""))
        val f = File.createTempFile("vid", ".mp4")
        val e = runCatching { api.submitReport(1, f, "video/mp4", null, null) }.exceptionOrNull()
        assertTrue(e is ApiException)
        assertEquals("Video không có khung hình đọc được", e!!.message)
    }

    @Test
    fun listsBuildingsAndRooms() = runTest {
        server.enqueue(MockResponse().setBody("""[{"code":"A2","name":"Nhà A2","kind":"lecture","floors":3}]"""))
        server.enqueue(MockResponse().setBody("""[{"id":5,"code":"101-A2","floor":1,"kind":"classroom","name":null}]"""))
        assertEquals("A2", api.buildings().single().code)
        val room = api.rooms("A2").single()
        assertEquals(5, room.id)
        server.takeRequest()
        assertEquals("/api/buildings/A2/rooms", server.takeRequest().path)
    }

    @Test
    fun trailingSlashInBaseUrlIsHandled() {
        val a = ApiClient("http://192.168.1.10:8000/", OkHttpClient())
        assertEquals("http://192.168.1.10:8000/api/reports/7/image", a.absolute("/api/reports/7/image"))
    }

    @Test
    fun unreachableServerGivesFriendlyMessage() = runTest {
        val port = server.port
        server.shutdown()
        val e = runCatching { ApiClient("http://127.0.0.1:$port", OkHttpClient()).meta() }.exceptionOrNull()
        assertTrue(e is ApiException)
        assertTrue(e!!.message!!.startsWith("Không kết nối được server http://127.0.0.1:$port"))
    }
}
