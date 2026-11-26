package vn.edu.utc.devicewatch.ui

import kotlinx.serialization.json.Json
import org.junit.Assert.assertEquals
import org.junit.Test
import vn.edu.utc.devicewatch.data.Decision
import vn.edu.utc.devicewatch.data.ReportResult

class VerdictTest {
    private val base: ReportResult = Json { ignoreUnknownKeys = true }
        .decodeFromString(javaClass.classLoader!!.getResource("report_sample.json")!!.readText())

    private fun r(alert: Boolean, send: Boolean, tg: String?) =
        base.copy(decision = Decision(alert, send, "x"), telegramStatus = tg)

    @Test fun okWhenNoAlert() = assertEquals(Verdict.OK, verdictOf(r(false, false, null)))
    @Test fun sentWhenTelegramSent() = assertEquals(Verdict.SENT, verdictOf(r(true, true, "sent")))
    @Test fun recordedWhenCooldown() = assertEquals(Verdict.RECORDED, verdictOf(r(true, false, "skipped_cooldown")))
    @Test fun notSentWhenTelegramMissing() = assertEquals(Verdict.ALERT_NOT_SENT, verdictOf(r(true, true, "not_configured")))
    @Test fun notSentWhenTelegramError() = assertEquals(Verdict.ALERT_NOT_SENT, verdictOf(r(true, true, "error: HTTP 401")))
}
