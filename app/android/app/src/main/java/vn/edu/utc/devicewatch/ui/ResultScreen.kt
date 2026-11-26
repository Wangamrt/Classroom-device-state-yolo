package vn.edu.utc.devicewatch.ui

import androidx.compose.foundation.Image
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import vn.edu.utc.devicewatch.data.ReportResult

enum class Verdict(val title: String, val color: Color) {
    SENT("Đã gửi cảnh báo cho quản lý", Color(0xFFCF222E)),
    RECORDED("Đã ghi nhận (vừa cảnh báo gần đây, không gửi lại)", Color(0xFF9A6700)),
    ALERT_NOT_SENT("Cần cảnh báo nhưng chưa gửi được Telegram", Color(0xFF9A6700)),
    OK("Không cần cảnh báo", Color(0xFF1A7F37)),
}

fun verdictOf(r: ReportResult): Verdict = when {
    !r.decision.alert -> Verdict.OK
    !r.decision.sendTelegram -> Verdict.RECORDED
    r.telegramStatus == "sent" -> Verdict.SENT
    else -> Verdict.ALERT_NOT_SENT
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun ResultScreen(state: UiState, onBack: () -> Unit, onAgain: () -> Unit) {
    val r = state.result
    Scaffold(topBar = {
        TopAppBar(title = { Text("Kết quả ${r?.roomCode ?: ""}") },
            navigationIcon = { IconButton(onClick = onBack) { Icon(Icons.AutoMirrored.Filled.ArrowBack, "Quay lại") } })
    }) { pad ->
        if (r == null) {
            Text("Chưa có kết quả.", Modifier.padding(pad).padding(16.dp)); return@Scaffold
        }
        val v = verdictOf(r)
        Column(Modifier.padding(pad).verticalScroll(rememberScrollState()).padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Card(colors = CardDefaults.cardColors(containerColor = v.color.copy(alpha = 0.12f)), modifier = Modifier.fillMaxWidth()) {
                Column(Modifier.padding(16.dp)) {
                    Text(v.title, color = v.color, fontWeight = FontWeight.Bold, style = MaterialTheme.typography.titleMedium)
                    Text(r.decision.reason, modifier = Modifier.padding(top = 4.dp))
                    if (v == Verdict.ALERT_NOT_SENT) Text("Trạng thái Telegram: ${r.telegramStatus}", style = MaterialTheme.typography.bodySmall)
                }
            }
            state.resultImage?.let {
                Image(it.asImageBitmap(), "Ảnh đã nhận diện", contentScale = ContentScale.FillWidth, modifier = Modifier.fillMaxWidth())
            }
            Text(if (r.mediaType == "video") "Video: ${r.framesUsed} khung, xử lý ${r.ms.toInt()} ms" else "Xử lý ${r.ms.toInt()} ms",
                style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.outline)
            if (r.rows.isEmpty()) {
                Text("Không phát hiện thiết bị nào.")
            } else {
                Row { listOf("Thiết bị" to 2f, "Bật" to 1f, "Tắt" to 1f, "W" to 1f).forEach { (h, w) ->
                    Text(h, Modifier.weight(w), fontWeight = FontWeight.SemiBold, textAlign = if (w == 2f) TextAlign.Start else TextAlign.End) } }
                HorizontalDivider()
                r.rows.forEach { row ->
                    Row(Modifier.padding(vertical = 4.dp)) {
                        Text(row.label, Modifier.weight(2f))
                        Text("${row.on}", Modifier.weight(1f), textAlign = TextAlign.End)
                        Text("${row.off}", Modifier.weight(1f), textAlign = TextAlign.End)
                        Text("${row.watt}", Modifier.weight(1f), textAlign = TextAlign.End)
                    }
                }
                HorizontalDivider()
                Text("Công suất đang bật ước tính: ${r.totalWatt} W", fontWeight = FontWeight.SemiBold)
            }
            Text("Lịch phòng: ${r.roomStatus.reason}", style = MaterialTheme.typography.bodySmall)
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(onClick = onAgain, modifier = Modifier.weight(1f)) { Text("Chụp lại") }
                OutlinedButton(onClick = onBack, modifier = Modifier.weight(1f)) { Text("Chọn phòng khác") }
            }
        }
    }
}
