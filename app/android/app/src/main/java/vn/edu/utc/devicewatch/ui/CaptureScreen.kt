package vn.edu.utc.devicewatch.ui

import android.Manifest
import android.content.pm.PackageManager
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.PickVisualMediaRequest
import androidx.activity.result.contract.ActivityResultContracts
import androidx.camera.core.ImageCapture
import androidx.camera.core.ImageCaptureException
import androidx.camera.video.FileOutputOptions
import androidx.camera.video.Recording
import androidx.camera.video.VideoRecordEvent
import androidx.camera.view.CameraController
import androidx.camera.view.LifecycleCameraController
import androidx.camera.view.PreviewView
import androidx.camera.view.video.AudioConfig
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.FiberManualRecord
import androidx.compose.material.icons.filled.PhotoCamera
import androidx.compose.material.icons.filled.PhotoLibrary
import androidx.compose.material.icons.filled.Stop
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalLifecycleOwner
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.core.content.ContextCompat
import kotlinx.coroutines.delay
import vn.edu.utc.devicewatch.capture.copyFromGallery
import vn.edu.utc.devicewatch.capture.isVideoTooLong
import vn.edu.utc.devicewatch.capture.newCacheFile
import vn.edu.utc.devicewatch.capture.videoDurationMs

const val MAX_VIDEO_SECONDS = 15

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun CaptureScreen(vm: AppViewModel, state: UiState, onBack: () -> Unit, onResult: () -> Unit) {
    val context = LocalContext.current
    val owner = LocalLifecycleOwner.current
    var granted by remember {
        mutableStateOf(ContextCompat.checkSelfPermission(context, Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED)
    }
    val askCamera = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { granted = it }
    LaunchedEffect(Unit) { if (!granted) askCamera.launch(Manifest.permission.CAMERA) }

    var videoMode by remember { mutableStateOf(false) }
    var recording by remember { mutableStateOf<Recording?>(null) }
    var seconds by remember { mutableIntStateOf(0) }
    var localError by remember { mutableStateOf<String?>(null) }
    val controller = remember { LifecycleCameraController(context) }
    LaunchedEffect(videoMode) {
        controller.setEnabledUseCases(if (videoMode) CameraController.VIDEO_CAPTURE else CameraController.IMAGE_CAPTURE)
    }
    DisposableEffect(owner, granted) {
        if (granted) controller.bindToLifecycle(owner)
        onDispose { recording?.stop(); controller.unbind() }
    }
    // tự dừng quay sau MAX_VIDEO_SECONDS
    LaunchedEffect(recording) {
        seconds = 0
        while (recording != null && seconds < MAX_VIDEO_SECONDS) { delay(1000); seconds++ }
        recording?.stop()
    }

    val pickMedia = rememberLauncherForActivityResult(ActivityResultContracts.PickVisualMedia()) { uri ->
        if (uri != null) {
            val isVideo = context.contentResolver.getType(uri)?.startsWith("video/") == true
            if (isVideo && isVideoTooLong(videoDurationMs(context, uri), MAX_VIDEO_SECONDS)) {
                localError = "Video dài hơn $MAX_VIDEO_SECONDS giây. Hãy chọn video ngắn hơn, quay lại trong app hoặc chụp ảnh."
                return@rememberLauncherForActivityResult
            }
            val picked = copyFromGallery(context, uri)
            if (picked == null) localError = "Chỉ chọn được ảnh hoặc video" else vm.submit(picked.first, picked.second, onResult)
        }
    }

    fun takePhoto() {
        val file = newCacheFile(context, "jpg")
        controller.takePicture(ImageCapture.OutputFileOptions.Builder(file).build(), ContextCompat.getMainExecutor(context),
            object : ImageCapture.OnImageSavedCallback {
                override fun onImageSaved(output: ImageCapture.OutputFileResults) = vm.submit(file, "image/jpeg", onResult)
                override fun onError(e: ImageCaptureException) { localError = "Không chụp được ảnh: ${e.message}" }
            })
    }

    fun toggleRecord() {
        recording?.let { it.stop(); return }
        val file = newCacheFile(context, "mp4")
        recording = controller.startRecording(FileOutputOptions.Builder(file).build(), AudioConfig.AUDIO_DISABLED,
            ContextCompat.getMainExecutor(context)) { ev ->
            if (ev is VideoRecordEvent.Finalize) {
                recording = null
                if (ev.hasError()) localError = "Quay video lỗi (mã ${ev.error})" else vm.submit(file, "video/mp4", onResult)
            }
        }
    }

    Scaffold(topBar = {
        TopAppBar(title = { Text("Phòng ${state.room?.code ?: ""}") },
            navigationIcon = { IconButton(onClick = onBack) { Icon(Icons.AutoMirrored.Filled.ArrowBack, "Quay lại") } })
    }) { pad ->
        Column(Modifier.padding(pad).fillMaxSize()) {
            Box(Modifier.weight(1f).fillMaxWidth(), contentAlignment = Alignment.Center) {
                if (granted) {
                    AndroidView(factory = { PreviewView(it).apply { this.controller = controller } }, modifier = Modifier.fillMaxSize())
                } else {
                    Column(horizontalAlignment = Alignment.CenterHorizontally) {
                        Text("Cần quyền camera để chụp thiết bị.")
                        Button(onClick = { askCamera.launch(Manifest.permission.CAMERA) }) { Text("Cấp quyền") }
                    }
                }
                if (state.uploading) {
                    Column(horizontalAlignment = Alignment.CenterHorizontally) {
                        CircularProgressIndicator()
                        Text("Đang gửi và nhận diện…", color = Color.White, modifier = Modifier.padding(top = 8.dp))
                    }
                }
                if (recording != null) {
                    Text("● REC ${seconds}s / ${MAX_VIDEO_SECONDS}s", color = Color.Red,
                        style = MaterialTheme.typography.titleMedium, modifier = Modifier.align(Alignment.TopCenter).padding(8.dp))
                }
            }
            Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                (localError ?: state.error)?.let { ErrorCard(it) }
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    FilterChip(selected = !videoMode, onClick = { if (recording == null) videoMode = false }, label = { Text("Ảnh") })
                    FilterChip(selected = videoMode, onClick = { if (recording == null) videoMode = true },
                        label = { Text("Video (tối đa ${MAX_VIDEO_SECONDS}s)") })
                }
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                    val busy = state.uploading || !granted
                    if (!videoMode) {
                        Button(onClick = { localError = null; vm.clearError(); takePhoto() }, enabled = !busy, modifier = Modifier.weight(1f)) {
                            Icon(Icons.Default.PhotoCamera, null); Text("  Chụp")
                        }
                    } else {
                        Button(onClick = { localError = null; vm.clearError(); toggleRecord() }, enabled = !busy, modifier = Modifier.weight(1f),
                            colors = ButtonDefaults.buttonColors(containerColor = if (recording != null) Color(0xFFCF222E) else MaterialTheme.colorScheme.primary)) {
                            Icon(if (recording != null) Icons.Default.Stop else Icons.Default.FiberManualRecord, null)
                            Text(if (recording != null) "  Dừng và gửi" else "  Quay")
                        }
                    }
                    OutlinedButton(onClick = { pickMedia.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageAndVideo)) },
                        enabled = !state.uploading && recording == null) {
                        Icon(Icons.Default.PhotoLibrary, null); Text("  Thư viện")
                    }
                }
            }
        }
    }
}
