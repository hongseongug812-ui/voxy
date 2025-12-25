# Voxy - Real-time Voice Translation

실시간 음성 번역 앱 MVP. 음성을 WebSocket으로 서버에 스트리밍하고, STT → 번역 → TTS 파이프라인을 거쳐 번역 결과를 앱에서 표시/재생합니다.

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              VOXY ARCHITECTURE                              │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│   ┌─────────────────┐         WebSocket          ┌─────────────────────┐   │
│   │                 │  ───────────────────────▶  │                     │   │
│   │  Android App    │      Audio Chunks          │   FastAPI Server    │   │
│   │  (Kotlin)       │  ◀───────────────────────  │   (Python)          │   │
│   │                 │    Translation Results     │                     │   │
│   └─────────────────┘                            └─────────────────────┘   │
│          │                                               │                 │
│          ▼                                               ▼                 │
│   ┌─────────────────┐                            ┌─────────────────────┐   │
│   │ • AudioRecorder │                            │ Provider Adapters   │   │
│   │ • AudioPlayer   │                            │ ┌─────┬─────┬─────┐ │   │
│   │ • WebSocket     │                            │ │ STT │Trans│ TTS │ │   │
│   │ • FG Service    │                            │ └─────┴─────┴─────┘ │   │
│   └─────────────────┘                            │   ▲     ▲     ▲     │   │
│                                                  │   │     │     │     │   │
│                                                  │ Mock/Google/AWS/Azure│  │
│                                                  └─────────────────────┘   │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

## 📁 Project Structure (Monorepo)

```
Voxy/
├── server/          # Python FastAPI WebSocket 서버
├── android/         # Android Kotlin 앱
├── docs/            # 프로토콜/설계 문서
├── README.md
└── .gitignore
```

## 🚀 Server 실행

### 1. 환경 설정
```bash
cd server
python -m venv venv

# Windows
.\venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

### 2. 의존성 설치
```bash
pip install -r requirements.txt
```

### 3. 환경 변수 설정
```bash
cp .env.example .env
# .env 파일 수정 (필요시)
```

### 4. 서버 실행
```bash
python run.py
```

서버가 `http://0.0.0.0:8000`에서 시작됩니다.
WebSocket 엔드포인트: `ws://localhost:8000/ws/translate`

### 5. 테스트
```bash
python test_websocket.py
```

## 📱 Android 앱 실행

### 1. Android Studio에서 열기
```
Android Studio → Open → android/VoxyApp
```

### 2. 서버 URL 설정
`android/VoxyApp/local.properties` 수정:
```properties
# 에뮬레이터
SERVER_URL=ws://10.0.2.2:8000/ws/translate

# 실제 기기 (PC IP 주소 사용)
SERVER_URL=ws://192.168.1.xxx:8000/ws/translate
```

### 3. 빌드 및 실행
```bash
cd android/VoxyApp
./gradlew installDebug
```

또는 Android Studio에서 Run ▶ 버튼 클릭

## 🔒 Security

- API 키는 코드에 **절대 하드코딩 금지**
- 서버: `.env` 파일 사용
- Android: `local.properties` 사용 (gitignore에 포함)

## 📋 Development Stages

| 단계 | 상태 | 설명 |
|------|------|------|
| 1. 모노레포 구조 | ✅ | 프로젝트 뼈대 생성 |
| 2. MockProvider | ✅ | 더미 데이터로 E2E 테스트 |
| 3. 실제 Provider | ⬜ | Google/AWS/Azure 연동 |
| 4. 고급 기능 | ⬜ | 화자 분리, 다국어 동시 번역 등 |

## 📚 Documentation

- [WebSocket Protocol](docs/protocol.md)
