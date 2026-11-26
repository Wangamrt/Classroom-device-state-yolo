package vn.edu.utc.devicewatch.ui

import androidx.compose.material3.MaterialTheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewmodel.compose.viewModel
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.rememberNavController

@Composable
fun AppNav(vm: AppViewModel = viewModel()) {
    val state by vm.state.collectAsStateWithLifecycle()
    val nav = rememberNavController()
    MaterialTheme {
        NavHost(nav, startDestination = "rooms") {
            composable("rooms") {
                RoomPickerScreen(vm, state, onCapture = { nav.navigate("capture") }, onSettings = { nav.navigate("settings") })
            }
            composable("settings") { SettingsScreen(vm, state, onBack = { nav.popBackStack() }) }
            composable("capture") { CaptureScreen(vm, state, onBack = { nav.popBackStack() },
                onResult = { nav.navigate("result") { popUpTo("rooms") } }) }
            composable("result") { ResultScreen(state, onBack = { nav.popBackStack() },
                onAgain = { nav.navigate("capture") { popUpTo("rooms") } }) }
        }
    }
}
