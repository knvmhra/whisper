# NanoClaw Integration Analysis

Analysis of NanoClaw's architecture for integrating the voice bridge as a device-agnostic voice interface. Generated from the NanoClaw codebase on 2026-03-23.

## What NanoClaw Is

A single Node.js process that routes messages from chat channels (WhatsApp, Telegram, Slack, Discord) to Claude agents running in isolated Docker containers. Each registered chat ("group") gets its own container with persistent filesystem and memory.

## Current State: No HTTP API

NanoClaw has **no public REST API**. The only HTTP server is a credential proxy on `localhost:3001` that injects API keys into container requests. All inbound communication flows through channel SDKs (Baileys for WhatsApp, etc.).

This means the voice bridge cannot currently call NanoClaw over HTTP. An API surface needs to be built.

## How Channels Work

Channels are plugins that self-register at startup. Each implements this interface:

```typescript
interface Channel {
  name: string;
  connect(): Promise<void>;
  sendMessage(jid: string, text: string): Promise<void>;
  isConnected(): boolean;
  ownsJid(jid: string): boolean;
  disconnect(): Promise<void>;
  setTyping?(jid: string, isTyping: boolean): Promise<void>;
}
```

A channel is initialized with callbacks:

```typescript
interface ChannelOpts {
  onMessage: (chatJid: string, message: NewMessage) => void;
  onChatMetadata: (chatJid: string, timestamp: string, name?: string, channel?: string, isGroup?: boolean) => void;
  registeredGroups: () => Record<string, RegisteredGroup>;
}
```

When a message arrives, the channel calls `onMessage(jid, msg)`. The orchestrator stores it in SQLite, polls every 2 seconds, checks triggers, formats messages as XML, and dispatches to a container agent. When the agent responds, the orchestrator calls `channel.sendMessage(jid, text)`.

## Message Format

Inbound messages have this shape:

```typescript
interface NewMessage {
  id: string;
  chat_jid: string;
  sender: string;
  sender_name: string;
  content: string;
  timestamp: string;
  is_from_me?: boolean;
  is_bot_message?: boolean;
}
```

The orchestrator formats them as XML before sending to the agent:

```xml
<context timezone="America/Los_Angeles"/>
<messages>
  <message sender="Kanav" time="5:30 PM">hello</message>
</messages>
```

## Trigger Pattern

Non-main groups require messages to match `^@{ASSISTANT_NAME}\b` (case-insensitive). The assistant name is a global config (`ASSISTANT_NAME` env var), currently "Claude". Main groups (like self-chat) skip the trigger check entirely.

## Agent Execution

When triggered, the orchestrator spawns a Docker container with:
- Stdin: JSON with `{prompt, sessionId, groupFolder, chatJid, isMain, assistantName}`
- Mounts: group folder, global CLAUDE.md, IPC directory, sessions
- The container runs the Claude Agent SDK's `query()` function (defaults to Sonnet)
- Results stream back via stdout markers

Containers stay alive after responding — follow-up messages are piped via IPC files. Containers idle-close after 30 minutes.

## IPC: How Agents Send Messages

Agents can send messages to any JID by writing JSON files to `/workspace/ipc/output/messages/`:

```json
{"type": "message", "chatJid": "jid@s.whatsapp.net", "text": "hello"}
```

The host polls this directory every 1 second. Main group agents can message any JID; non-main agents can only message their own JID.

## What the Voice Bridge Needs

### Option A: Voice as a NanoClaw Channel (Recommended)

Build a `voice` channel that:
1. Starts an HTTP server inside NanoClaw (e.g., port 3002)
2. Exposes `POST /voice/message` — accepts `{text, group?}`, returns `{text}`
3. Implements the Channel interface so it participates in normal routing
4. Uses a JID scheme like `voice@voice.local` for registration

The voice bridge (Python FastAPI) replaces its `llm.py` call with:
```python
response = requests.post("http://mac:3002/voice/message", json={"text": transcript})
return response.json()["text"]
```

**Pros:** Full NanoClaw features (memory, sessions, IPC, scheduling). Device-agnostic — any audio source talks to the bridge, bridge talks to NanoClaw over HTTP.

**Cons:** Requires building a new channel + HTTP endpoint in NanoClaw. Response latency includes container spin-up on first message (~5-10s), though subsequent messages in a session are fast (container stays warm).

### Option B: Bridge Sends to Existing Channel

The voice bridge transcribes audio, then sends the text to an existing registered group (e.g., WhatsApp self-chat) via the WhatsApp API or by writing directly to NanoClaw's SQLite DB. It polls for the response.

**Pros:** Zero changes to NanoClaw.

**Cons:** Hacky. Depends on WhatsApp. Not really device-agnostic. Polling for responses is fragile.

### Option C: Lightweight HTTP API (No Channel)

Add a minimal HTTP endpoint to NanoClaw that accepts text, routes it to the appropriate group's container, and returns the response. Not a full channel — just an API shim.

```
POST /api/message
{
  "text": "what's on my schedule today?",
  "group": "whatsapp_main"  // target group context
}
→ { "text": "You have a meeting at 3pm..." }
```

**Pros:** Simple. Reuses existing group contexts. Device-agnostic.

**Cons:** Doesn't create a separate voice identity/memory. Messages don't appear in WhatsApp history. No trigger check (API is trusted).

## Voice Bridge Architecture (Current)

```
[Audio Device] → audio → [Voice Bridge (Python/FastAPI on Mac)]
                              ├── ASR: mlx-whisper (local, Apple Silicon)
                              ├── LLM: Anthropic SDK (temporary, swap for NanoClaw)
                              └── TTS: OpenAI gpt-4o-mini-tts (cloud)
                         ← audio ←
```

### Bridge Endpoints

| Endpoint | Input | Output | Purpose |
|----------|-------|--------|---------|
| `POST /voice` | Audio file | MP3 audio | Full pipeline: ASR → LLM → TTS |
| `POST /transcribe` | Audio file | `{"text": "..."}` | ASR only |
| `POST /tts` | `{"text": "..."}` | MP3 audio | TTS only |

### Bridge Config

- ASR model: `mlx-community/whisper-large-v3-mlx` (env: `WHISPER_MODEL`)
- TTS model: `gpt-4o-mini-tts` (env: `TTS_MODEL`)
- TTS voice: `coral` (env: `TTS_VOICE`)
- Required keys: `OPENAI_API_KEY`, `ANTHROPIC_API_KEY` (temporary)

### Swap Point

`llm.py:get_response(transcript: str) -> str` is the function to replace. Currently calls Anthropic SDK directly. Should call NanoClaw's HTTP endpoint instead.

## Integration Contract

The bridge needs a single synchronous HTTP endpoint on NanoClaw:

```
POST /api/message
Content-Type: application/json

Request:  {"text": "...", "group": "whatsapp_main"}
Response: {"text": "..."}
```

Key requirements:
- **Synchronous response** — the bridge needs the full text back before running TTS. Streaming is a nice-to-have but not required.
- **Group targeting** — the bridge should be able to route to different group contexts (personal, work, etc.)
- **Session continuity** — messages through the API should participate in the same session as chat messages in that group, so the agent has full context.
- **Trusted caller** — no trigger check needed. The API is localhost-only.

## Network Topology

```
[Raspberry Pi / USB Mic / Phone]
        ↓ audio (HTTP or local)
[Voice Bridge - Python FastAPI :8000]
        ↓ text (HTTP, localhost or Tailscale)
[NanoClaw - Node.js :3002]
        ↓ prompt (stdin/IPC)
[Docker Container - Claude Agent]
```

All on the same Mac for now. Pi connects over Tailscale later.

## Files to Read

**NanoClaw (Node.js):**
- `src/index.ts` — Orchestrator, message loop, agent dispatch
- `src/channels/registry.ts` — Channel registration interface
- `src/channels/whatsapp.ts` — Reference channel implementation
- `src/types.ts` — All type definitions (Channel, NewMessage, RegisteredGroup)
- `src/router.ts` — Message formatting and outbound routing
- `src/ipc.ts` — IPC watcher, task processing, authorization model
- `src/container-runner.ts` — Container lifecycle and mounts
- `src/config.ts` — Ports, timeouts, trigger pattern
- `container/agent-runner/src/index.ts` — Agent execution inside container

**Voice Bridge (Python):**
- `main.py` — FastAPI server, 3 endpoints
- `audio.py` — ASR (mlx-whisper) and TTS (OpenAI)
- `llm.py` — LLM call (swap point for NanoClaw)
- `SPEC.md` — Full architecture spec
