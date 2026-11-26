package vn.edu.utc.devicewatch.ui

import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class SimulatedAtTest {
    @Test
    fun acceptsBlankAndIsoMinutes() {
        assertTrue(isValidSimulatedAt(""))
        assertTrue(isValidSimulatedAt("2026-11-26T22:00"))
    }

    @Test
    fun rejectsOtherFormats() {
        assertFalse(isValidSimulatedAt("26/11/2026 22:00"))
        assertFalse(isValidSimulatedAt("2026-11-26 22:00"))
        assertFalse(isValidSimulatedAt("2026-13-01T22:00"))
    }
}
