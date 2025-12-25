# WebSocket Protocol Specification v2.0

Voxy 서버-클라이언트 간 WebSocket 메시지 프로토콜 정의.

## Connection

- **Endpoint**: `ws://{host}:{port}/ws/translate`
- **Alternative**: `ws://{host}:{port}/ws/translate/{client_id}` (재연결용)

## Message Format

모든 메시지는 JSON 형식입니다.

```json
{
  "type": "<message_type>",
  ...payload
}
```

---

# Client → Server Events

## `config`

세션 설정. 연결 직후 또는 설정 변경 시 전송.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `type` | string | ✅ | `"config"` |
| `session_id` | string | ✅ | 클라이언트 생성 UUID |
| `input_lang` | string | ✅ | 입력 언어 코드 (ISO 639-1) |
| `output_lang` | string | ✅ | 출력 언어 코드 (ISO 639-1) |
| `tts_voice` | string | ❌ | TTS 음성 ID (기본: 언어별 기본값) |
| `tts_speed` | number | ❌ | TTS 속도 (0.5~2.0, 기본: 1.0) |
| `mode` | string | ❌ | `"realtime"` \| `"batch"` (기본: `"realtime"`) |

**예시:**
```json
{
  "type": "config",
  "session_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "input_lang": "ko",
  "output_lang": "en",
  "tts_voice": "en-US-Neural2-J",
  "tts_speed": 1.0,
  "mode": "realtime"
}
```

---

## `audio_chunk`

오디오 데이터 청크 전송.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `type` | string | ✅ | `"audio_chunk"` |
| `session_id` | string | ✅ | 세션 ID |
| `seq` | integer | ✅ | 시퀀스 번호 (0부터 시작) |
| `sample_rate` | integer | ✅ | 샘플 레이트 (Hz) |
| `channels` | integer | ✅ | 채널 수 (1: mono, 2: stereo) |
| `format` | string | ✅ | `"pcm_s16le"` \| `"opus"` \| `"wav"` |
| `data_base64` | string | ✅ | Base64 인코딩된 오디오 데이터 |

**예시:**
```json
{
  "type": "audio_chunk",
  "session_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "seq": 42,
  "sample_rate": 16000,
  "channels": 1,
  "format": "pcm_s16le",
  "data_base64": "SGVsbG8gV29ybGQh..."
}
```

---

## `pause`

녹음/번역 일시 중지.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `type` | string | ✅ | `"pause"` |
| `session_id` | string | ✅ | 세션 ID |

**예시:**
```json
{
  "type": "pause",
  "session_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890"
}
```

---

## `resume`

녹음/번역 재개.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `type` | string | ✅ | `"resume"` |
| `session_id` | string | ✅ | 세션 ID |

**예시:**
```json
{
  "type": "resume",
  "session_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890"
}
```

---

## `stop`

세션 종료.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `type` | string | ✅ | `"stop"` |
| `session_id` | string | ✅ | 세션 ID |

**예시:**
```json
{
  "type": "stop",
  "session_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890"
}
```

---

# Server → Client Events

## `stt_partial`

STT 중간 결과 (음성 인식 진행 중).

| Field | Type | Description |
|-------|------|-------------|
| `type` | string | `"stt_partial"` |
| `text` | string | 현재까지 인식된 텍스트 |
| `ts_ms` | integer | 서버 타임스탬프 (밀리초) |

**예시:**
```json
{
  "type": "stt_partial",
  "text": "안녕하세",
  "ts_ms": 1703424000000
}
```

---

## `stt_final`

STT 최종 결과 (발화 완료).

| Field | Type | Description |
|-------|------|-------------|
| `type` | string | `"stt_final"` |
| `text` | string | 최종 인식된 텍스트 |
| `ts_ms` | integer | 서버 타임스탬프 (밀리초) |

**예시:**
```json
{
  "type": "stt_final",
  "text": "안녕하세요",
  "ts_ms": 1703424000500
}
```

---

## `trans_partial`

번역 중간 결과 (스트리밍 번역).

| Field | Type | Description |
|-------|------|-------------|
| `type` | string | `"trans_partial"` |
| `text` | string | 현재까지 번역된 텍스트 |
| `ts_ms` | integer | 서버 타임스탬프 (밀리초) |

**예시:**
```json
{
  "type": "trans_partial",
  "text": "Hell",
  "ts_ms": 1703424000600
}
```

---

## `trans_final`

번역 최종 결과.

| Field | Type | Description |
|-------|------|-------------|
| `type` | string | `"trans_final"` |
| `text` | string | 최종 번역된 텍스트 |
| `ts_ms` | integer | 서버 타임스탬프 (밀리초) |

**예시:**
```json
{
  "type": "trans_final",
  "text": "Hello",
  "ts_ms": 1703424000700
}
```

---

## `tts_audio`

TTS 오디오 데이터.

| Field | Type | Description |
|-------|------|-------------|
| `type` | string | `"tts_audio"` |
| `audio_format` | string | `"pcm_s16le"` \| `"mp3"` \| `"opus"` |
| `sample_rate` | integer | 샘플 레이트 (Hz) |
| `data_base64` | string | Base64 인코딩된 오디오 데이터 |
| `ts_ms` | integer | 서버 타임스탬프 (밀리초) |

**예시:**
```json
{
  "type": "tts_audio",
  "audio_format": "pcm_s16le",
  "sample_rate": 24000,
  "data_base64": "UklGRiQAAABXQVZFZm10IBAAAA...",
  "ts_ms": 1703424000800
}
```

---

## `status`

세션 상태 알림.

| Field | Type | Description |
|-------|------|-------------|
| `type` | string | `"status"` |
| `state` | string | `"ready"` \| `"listening"` \| `"processing"` \| `"paused"` \| `"stopped"` |
| `message` | string | 상태 메시지 (옵션) |

**예시:**
```json
{
  "type": "status",
  "state": "listening",
  "message": "Ready to receive audio"
}
```

---

## `error`

에러 발생.

| Field | Type | Description |
|-------|------|-------------|
| `type` | string | `"error"` |
| `code` | string | 에러 코드 |
| `message` | string | 에러 메시지 |

**에러 코드:**
| Code | Description |
|------|-------------|
| `E001` | Invalid session ID |
| `E002` | Invalid audio format |
| `E003` | STT failure |
| `E004` | Translation failure |
| `E005` | TTS failure |
| `E006` | Rate limit exceeded |
| `E999` | Unknown error |

**예시:**
```json
{
  "type": "error",
  "code": "E003",
  "message": "STT failed: audio too short"
}
```

---

# Audio Format

| Property | Value |
|----------|-------|
| Sample Rate | 16000 Hz (input) / 24000 Hz (TTS output) |
| Bit Depth | 16-bit signed |
| Channels | Mono |
| Encoding | PCM Little Endian (`pcm_s16le`) |
| Transport | Base64 |

---

# Language Codes

| Code | Language |
|------|----------|
| `ko` | 한국어 |
| `en` | English |
| `ja` | 日本語 |
| `zh` | 中文 |
| `es` | Español |
| `fr` | Français |
| `de` | Deutsch |

---

# Complete Flow Example

```
Client                              Server
  │                                    │
  │──── WebSocket Connect ────────────▶│
  │                                    │
  │──── config ──────────────────────▶│
  │◀─── status {state:"ready"} ────────│
  │                                    │
  │──── audio_chunk (seq:0) ─────────▶│
  │◀─── stt_partial ───────────────────│
  │──── audio_chunk (seq:1) ─────────▶│
  │◀─── stt_partial ───────────────────│
  │──── audio_chunk (seq:2) ─────────▶│
  │◀─── stt_final ─────────────────────│
  │◀─── trans_partial ─────────────────│
  │◀─── trans_final ───────────────────│
  │◀─── tts_audio ─────────────────────│
  │                                    │
  │──── pause ───────────────────────▶│
  │◀─── status {state:"paused"} ───────│
  │                                    │
  │──── resume ──────────────────────▶│
  │◀─── status {state:"listening"} ────│
  │                                    │
  │──── stop ────────────────────────▶│
  │◀─── status {state:"stopped"} ──────│
  │                                    │
```
