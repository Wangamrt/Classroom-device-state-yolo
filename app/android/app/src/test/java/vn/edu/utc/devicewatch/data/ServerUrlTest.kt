package vn.edu.utc.devicewatch.data

import org.junit.Assert.assertEquals
import org.junit.Test

class ServerUrlTest {
    @Test fun keepsFullHttpUrl() = assertEquals("http://192.168.1.10:8000", normalizeServerUrl(" http://192.168.1.10:8000/ "))

    @Test fun keepsHttpsTunnel() = assertEquals("https://abc.trycloudflare.com", normalizeServerUrl("https://abc.trycloudflare.com"))

    @Test fun tunnelWithoutSchemeGetsHttps() = assertEquals("https://abc-def.trycloudflare.com", normalizeServerUrl("abc-def.trycloudflare.com"))

    @Test fun lanIpWithoutSchemeGetsHttp() = assertEquals("http://192.168.1.10:8000", normalizeServerUrl("192.168.1.10:8000"))
}
