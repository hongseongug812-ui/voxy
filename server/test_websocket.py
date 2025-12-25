"""
WebSocket Test Script v2.1
Tests error handling and latency logging.
"""
import asyncio
import json
import base64
import uuid
import websockets


async def test_error_handling():
    """Test error handling with various bad messages."""
    uri = "ws://localhost:8000/ws/stream"
    
    print("=" * 60)
    print("Testing Error Handling")
    print("=" * 60)
    
    async with websockets.connect(uri) as ws:
        # Wait for connecting status
        response = await asyncio.wait_for(ws.recv(), timeout=5.0)
        data = json.loads(response)
        print(f"\n✓ Connected: {data}")
        
        # Test 1: Invalid JSON
        print("\n[Test 1] Sending invalid JSON...")
        await ws.send("not valid json{")
        response = await asyncio.wait_for(ws.recv(), timeout=5.0)
        data = json.loads(response)
        print(f"    ← {data['type']}: [{data.get('code')}] {data.get('message')}")
        assert data['code'] == "WS_BAD_MESSAGE", "Expected WS_BAD_MESSAGE"
        
        # Test 2: Missing type field
        print("\n[Test 2] Sending message without type...")
        await ws.send(json.dumps({"foo": "bar"}))
        response = await asyncio.wait_for(ws.recv(), timeout=5.0)
        data = json.loads(response)
        print(f"    ← {data['type']}: [{data.get('code')}] {data.get('message')}")
        assert data['code'] == "WS_BAD_MESSAGE", "Expected WS_BAD_MESSAGE"
        
        # Test 3: Unknown type
        print("\n[Test 3] Sending unknown message type...")
        await ws.send(json.dumps({"type": "unknown_type"}))
        response = await asyncio.wait_for(ws.recv(), timeout=5.0)
        data = json.loads(response)
        print(f"    ← {data['type']}: [{data.get('code')}] {data.get('message')}")
        assert data['code'] == "WS_UNKNOWN_TYPE", "Expected WS_UNKNOWN_TYPE"
        
        # Test 4: Audio without config
        print("\n[Test 4] Sending audio_chunk without config...")
        await ws.send(json.dumps({
            "type": "audio_chunk",
            "session_id": "test",
            "seq": 0,
            "data_base64": base64.b64encode(b"test").decode()
        }))
        response = await asyncio.wait_for(ws.recv(), timeout=5.0)
        data = json.loads(response)
        print(f"    ← {data['type']}: [{data.get('code')}] {data.get('message')}")
        assert data['code'] == "WS_NO_CONFIG", "Expected WS_NO_CONFIG"
        
        # Test 5: Config with invalid language
        print("\n[Test 5] Sending config with invalid language...")
        await ws.send(json.dumps({
            "type": "config",
            "session_id": str(uuid.uuid4()),
            "input_lang": "invalid_lang",
            "output_lang": "en"
        }))
        response = await asyncio.wait_for(ws.recv(), timeout=5.0)
        data = json.loads(response)
        print(f"    ← {data['type']}: [{data.get('code')}] {data.get('message')}")
        assert data['code'] == "WS_BAD_MESSAGE", "Expected WS_BAD_MESSAGE"
        
        # Test 6: Config with missing session_id
        print("\n[Test 6] Sending config without session_id...")
        await ws.send(json.dumps({
            "type": "config",
            "input_lang": "ko",
            "output_lang": "en"
        }))
        response = await asyncio.wait_for(ws.recv(), timeout=5.0)
        data = json.loads(response)
        print(f"    ← {data['type']}: [{data.get('code')}] {data.get('message')}")
        assert data['code'] == "WS_INVALID_SESSION", "Expected WS_INVALID_SESSION"
        
        print("\n" + "=" * 60)
        print("✓ All error handling tests passed!")
        print("=" * 60)


async def test_latency_logging():
    """Test the full flow to see latency logs on server."""
    uri = "ws://localhost:8000/ws/stream"
    session_id = str(uuid.uuid4())
    
    print("\n" + "=" * 60)
    print("Testing Latency Logging (check server console)")
    print("=" * 60)
    
    async with websockets.connect(uri) as ws:
        # Skip connecting status
        await ws.recv()
        
        # Send config
        await ws.send(json.dumps({
            "type": "config",
            "session_id": session_id,
            "input_lang": "ko",
            "output_lang": "en"
        }))
        await ws.recv()  # status: ready
        
        # Send audio chunks
        fake_audio = b"\x00\x01" * 1600
        
        for seq in range(8):
            await ws.send(json.dumps({
                "type": "audio_chunk",
                "session_id": session_id,
                "seq": seq,
                "sample_rate": 16000,
                "channels": 1,
                "format": "pcm_s16le",
                "data_base64": base64.b64encode(fake_audio).decode()
            }))
            await asyncio.sleep(0.15)
            
            # Drain responses
            try:
                while True:
                    await asyncio.wait_for(ws.recv(), timeout=0.1)
            except asyncio.TimeoutError:
                pass
        
        # Stop
        await ws.send(json.dumps({"type": "stop", "session_id": session_id}))
        await ws.recv()
        
        print("✓ Check server logs for latency timing (validate → decode → stt → translate → tts → total)")
        print("=" * 60)


async def main():
    await test_error_handling()
    await test_latency_logging()


if __name__ == "__main__":
    asyncio.run(main())
