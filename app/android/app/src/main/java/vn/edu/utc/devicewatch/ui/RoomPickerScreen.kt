package vn.edu.utc.devicewatch.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.CameraAlt
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.ExposedDropdownMenuBox
import androidx.compose.material3.ExposedDropdownMenuDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.MenuAnchorType
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import vn.edu.utc.devicewatch.data.Room

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun RoomPickerScreen(vm: AppViewModel, state: UiState, onCapture: () -> Unit, onSettings: () -> Unit) {
    Scaffold(topBar = {
        TopAppBar(
            title = { Text("Chọn phòng") },
            actions = {
                IconButton(onClick = vm::refresh) { Icon(Icons.Default.Refresh, "Tải lại") }
                IconButton(onClick = onSettings) { Icon(Icons.Default.Settings, "Cài đặt") }
            })
    }) { pad ->
        Column(Modifier.padding(pad).fillMaxSize().padding(horizontal = 16.dp)) {
            if (state.loading) LinearProgressIndicator(Modifier.fillMaxWidth())
            state.error?.let { ErrorCard(it, onRetry = vm::refresh) }
            if (state.meta?.demoMode == true && state.settings.simulatedAt.isNotBlank()) {
                Text("Chế độ demo: giờ giả lập ${state.settings.simulatedAt.replace('T', ' ')}",
                    color = MaterialTheme.colorScheme.tertiary, style = MaterialTheme.typography.bodySmall)
            }

            var open by remember { mutableStateOf(false) }
            ExposedDropdownMenuBox(expanded = open, onExpandedChange = { open = it }) {
                OutlinedTextField(
                    value = state.building?.name ?: "Chọn tòa nhà",
                    onValueChange = {}, readOnly = true, label = { Text("Tòa nhà") },
                    trailingIcon = { ExposedDropdownMenuDefaults.TrailingIcon(open) },
                    modifier = Modifier.menuAnchor(MenuAnchorType.PrimaryNotEditable).fillMaxWidth().padding(top = 8.dp))
                ExposedDropdownMenu(expanded = open, onDismissRequest = { open = false }) {
                    state.buildings.forEach { b ->
                        DropdownMenuItem(text = { Text(b.name) }, onClick = { open = false; vm.selectBuilding(b) })
                    }
                }
            }

            state.room?.let { room ->
                RoomStatusCard(room, state, onCapture)
            }

            LazyColumn(Modifier.weight(1f).padding(top = 8.dp)) {
                state.rooms.groupBy { it.floor }.toSortedMap().forEach { (floor, rooms) ->
                    item(key = "f$floor") {
                        Text("Tầng $floor", style = MaterialTheme.typography.titleSmall,
                            modifier = Modifier.fillMaxWidth().background(MaterialTheme.colorScheme.surfaceVariant)
                                .padding(horizontal = 8.dp, vertical = 4.dp))
                    }
                    items(rooms, key = { it.id }) { r -> RoomRow(r, selected = r.id == state.room?.id) { vm.selectRoom(r) } }
                }
            }
            Text(state.meta?.notice ?: "Dữ liệu lịch học là giả lập", style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.outline, modifier = Modifier.padding(vertical = 6.dp))
        }
    }
}

@Composable
private fun RoomRow(r: Room, selected: Boolean, onClick: () -> Unit) {
    Row(Modifier.fillMaxWidth().clickable(onClick = onClick)
        .background(if (selected) MaterialTheme.colorScheme.primaryContainer else Color.Transparent)
        .padding(horizontal = 8.dp, vertical = 12.dp),
        verticalAlignment = Alignment.CenterVertically) {
        Text(r.code, fontWeight = FontWeight.Medium, modifier = Modifier.weight(1f))
        r.name?.let { Text(it, style = MaterialTheme.typography.bodySmall) }
    }
}

@Composable
private fun RoomStatusCard(room: Room, state: UiState, onCapture: () -> Unit) {
    val st = state.roomStatus
    Card(Modifier.fillMaxWidth().padding(top = 12.dp)) {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            Text("Phòng ${room.code}", style = MaterialTheme.typography.titleMedium)
            when {
                st == null -> Text("Đang tra lịch…")
                st.occupied -> Text("Đang sử dụng: ${st.reason}", color = Color(0xFF1A7F37))
                else -> Text(st.reason, color = Color(0xFF9A6700))
            }
            Spacer(Modifier.height(4.dp))
            Button(onClick = onCapture, modifier = Modifier.fillMaxWidth()) {
                Icon(Icons.Default.CameraAlt, null)
                Text("  Chụp / quay thiết bị")
            }
        }
    }
}

@Composable
fun ErrorCard(msg: String, onRetry: (() -> Unit)? = null) {
    Card(Modifier.fillMaxWidth().padding(vertical = 8.dp),
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.errorContainer)) {
        Column(Modifier.padding(12.dp)) {
            Text(msg, color = MaterialTheme.colorScheme.onErrorContainer)
            onRetry?.let { Button(onClick = it, modifier = Modifier.padding(top = 6.dp)) { Text("Thử lại") } }
        }
    }
}
