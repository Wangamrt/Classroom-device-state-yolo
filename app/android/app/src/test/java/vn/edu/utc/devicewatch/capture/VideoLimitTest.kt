package vn.edu.utc.devicewatch.capture

import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class VideoLimitTest {
    @Test fun underLimitAccepted() = assertFalse(isVideoTooLong(10_000, 15))

    @Test fun exactlyLimitAccepted() = assertFalse(isVideoTooLong(15_000, 15))

    @Test fun smallRoundingOverLimitAccepted() = assertFalse(isVideoTooLong(15_400, 15))

    @Test fun overLimitRejected() = assertTrue(isVideoTooLong(16_000, 15))

    @Test fun unknownDurationAccepted() = assertFalse(isVideoTooLong(null, 15))
}
