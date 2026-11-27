package vn.edu.utc.devicewatch.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material3.Button
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import java.time.LocalDateTime
import java.time.format.DateTimeFormatter

private val AT_FORMAT = DateTimeFormatter.ofPattern("yyyy-MM-dd'T'HH:mm")

/** Hợp lệ khi rỗng (giờ thật) hoặc đúng dạng yyyy-MM-ddTHH:mm. */
fun isValidSimulatedAt(s: String): Boolean =
    s.isBlank() || runCatching { LocalDateTime.parse(s.trim(), AT_FORMAT) }.isSuccess

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun SettingsScreen(vm: AppViewModel, state: UiState, onBack: () -> Unit) {
    var server by remember { mutableStateOf(state.settings.serverUrl) }
    var note by remember { mutableStateOf(state.settings.note) }
    var at by remember { mutableStateOf(state.settings.simulatedAt) }
    val atOk = isValidSimulatedAt(at)

    Scaffold(topBar = {
        TopAppBar(title = { Text("Cài đặt") },
            navigationIcon = { IconButton(onClick = onBack) { Icon(Icons.AutoMirrored.Filled.ArrowBack, "Quay lại") } })
    }) { pad ->
        Column(Modifier.padding(pad).padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            OutlinedTextField(server, { server = it }, label = { Text("Địa chỉ server") },
                supportingText = { Text("Cùng Wi-Fi: http://192.168.1.10:8000. Qua Internet: dán link https do run_tunnel.bat in ra (link trycloudflare đổi mỗi lần chạy).") },
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Uri), singleLine = true,
                modifier = Modifier.fillMaxWidth())
            OutlinedTextField(note, { note = it }, label = { Text("Người báo cáo (MSSV, tùy chọn)") },
                singleLine = true, modifier = Modifier.fillMaxWidth())
            if (state.meta?.demoMode == true) {
                OutlinedTextField(at, { at = it }, label = { Text("Giờ giả lập (demo)") }, isError = !atOk,
                    supportingText = { Text(if (atOk) "Dạng 2026-11-26T22:00. Để trống = giờ thật." else "Sai định dạng, cần yyyy-MM-ddTHH:mm") },
                    singleLine = true, modifier = Modifier.fillMaxWidth())
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedButton(onClick = { at = "" }) { Text("Dùng giờ thật") }
                    OutlinedButton(onClick = { at = LocalDateTime.now().withHour(22).withMinute(0).format(AT_FORMAT) }) {
                        Text("22:00 hôm nay")
                    }
                }
            } else {
                Text("Server không bật chế độ demo nên app luôn dùng giờ thật.",
                    style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.outline)
            }
            state.error?.let { ErrorCard(it) }
            Button(enabled = atOk && server.isNotBlank(), modifier = Modifier.fillMaxWidth(), onClick = {
                vm.saveSettings(state.settings.copy(serverUrl = server, note = note, simulatedAt = at))
                onBack()
            }) { Text("Lưu và kết nối") }
            state.meta?.let { Text("Đã kết nối server (${if (it.demoMode) "chế độ demo" else "giờ thật"}).") }
        }
    }
}
