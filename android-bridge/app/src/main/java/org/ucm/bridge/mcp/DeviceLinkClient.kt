package org.ucm.bridge.mcp

import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.Response
import okhttp3.WebSocket
import okhttp3.WebSocketListener
import java.util.concurrent.TimeUnit
import kotlin.math.min
import kotlin.math.pow

/**
 * Maintains the OUTBOUND WebSocket to the relay server. The phone is never a
 * public server (see FEASIBILITY.md §0.3). Incoming frames are {id, method,
 * params}; for method "tool.invoke" we route to the RequestRouter and send back
 * {id, result} or {id, error}. Reconnects with exponential backoff when online.
 */
class DeviceLinkClient(
    private val relayBaseUrl: String,       // e.g. https://<worker>.workers.dev
    private val pairingToken: String,
    private val router: RequestRouter,
    private val scope: CoroutineScope = CoroutineScope(Dispatchers.IO),
) {
    private val json = Json { ignoreUnknownKeys = true; encodeDefaults = true }
    private val http = OkHttpClient.Builder()
        .pingInterval(30, TimeUnit.SECONDS)   // keep NAT mapping alive
        .retryOnConnectionFailure(true)
        .build()

    @Volatile private var ws: WebSocket? = null
    @Volatile private var attempts = 0
    @Volatile private var running = false

    fun start() {
        if (running) return
        running = true
        connect()
    }

    fun stop() {
        running = false
        ws?.close(1000, "stopped")
        ws = null
    }

    private fun wsUrl(): String {
        val base = relayBaseUrl.replaceFirst("https://", "wss://").replaceFirst("http://", "ws://")
        return "$base/device?token=$pairingToken"
    }

    private fun connect() {
        if (!running) return
        val req = Request.Builder().url(wsUrl()).build()
        ws = http.newWebSocket(req, object : WebSocketListener() {
            override fun onOpen(webSocket: WebSocket, response: Response) {
                attempts = 0
            }

            override fun onMessage(webSocket: WebSocket, text: String) {
                handleFrame(webSocket, text)
            }

            override fun onFailure(webSocket: WebSocket, t: Throwable, response: Response?) {
                scheduleReconnect()
            }

            override fun onClosed(webSocket: WebSocket, code: Int, reason: String) {
                if (running) scheduleReconnect()
            }
        })
    }

    private fun scheduleReconnect() {
        if (!running) return
        attempts++
        val backoffMs = min(30_000.0, (2.0.pow(attempts) * 500)).toLong()
        scope.launch {
            kotlinx.coroutines.delay(backoffMs)
            connect()
        }
    }

    private fun handleFrame(webSocket: WebSocket, text: String) {
        val msg = runCatching { json.parseToJsonElement(text).jsonObject }.getOrNull() ?: return
        val id = msg["id"]?.jsonPrimitive?.content ?: return
        val method = msg["method"]?.jsonPrimitive?.content

        scope.launch {
            val reply: JsonObject = try {
                when (method) {
                    "tool.invoke" -> {
                        val params = msg["params"]?.jsonObject ?: buildJsonObject {}
                        val name = params["name"]?.jsonPrimitive?.content.orEmpty()
                        val args = params["arguments"]?.jsonObject ?: buildJsonObject {}
                        val result = router.invoke(name, args)
                        buildJsonObject {
                            put("id", JsonPrimitive(id))
                            put("result", result)
                        }
                    }
                    "ping" -> buildJsonObject {
                        put("id", JsonPrimitive(id)); put("result", buildJsonObject {})
                    }
                    else -> buildJsonObject {
                        put("id", JsonPrimitive(id))
                        put("error", buildJsonObject {
                            put("code", JsonPrimitive(-32601))
                            put("message", JsonPrimitive("unknown method: $method"))
                        })
                    }
                }
            } catch (e: Throwable) {
                buildJsonObject {
                    put("id", JsonPrimitive(id))
                    put("error", buildJsonObject {
                        put("code", JsonPrimitive(-32000))
                        put("message", JsonPrimitive(e.message ?: "device error"))
                    })
                }
            }
            webSocket.send(json.encodeToString(JsonObject.serializer(), reply))
        }
    }
}
