# Sarvam capability verification

The provider adapter was checked against Sarvam's official REST documentation on December 26, 2026. These are the configured defaults in the adapter.

| Function | Model | Endpoint | Contract |
| --- | --- | --- | --- |
| Transcription | `saaras:v4` | `POST /speech-to-text` | Multipart `file`, `model`, `mode` and `language_code`. The adapter uses `codemix` to keep English words in Latin script and Indic words in native script. |
| Synthesis | `bulbul:v3` | `POST /text-to-speech` | Send `text`, `language_code`, `model`, `speaker` and `output_audio_codec`. Read a base64 WAV from `audios`. |
| Roleplay and evaluation | `sarvam-105b` | `POST /v2/chat/completions` | Read text from the first choice. The adapter requests strict JSON Schema and retries once in JSON mode when structured generation truncates. The assessment engine validates the payload and requires exact learner quotes for scores. |
| Optional translation | `mayura:v1` | `POST /translate` | Send up to 1,000 characters with source and target language codes. Read `translated_text`. |

English (`en-IN`) and Tamil (`ta-IN`) are documented across these capabilities. Bulbul v3's `ratan` voice is recommended for English and Tamil. Saaras REST accepts up to 30 seconds per request, including WebM/Opus and MP4/M4A from supported browsers. Bulbul REST accepts up to 2,500 characters and returns its complete audio before playback. The adapter validates the returned WAV container signature. All calls use a server-side `api-subscription-key` header. [Saaras REST](https://docs.sarvam.ai/api/api-guides-tutorials/speech-to-text/rest-api) · [Bulbul REST](https://docs.sarvam.ai/api/api-guides-tutorials/text-to-speech/rest-api) · [Bulbul voice recommendations](https://docs.sarvam.ai/api/api-guides-tutorials/text-to-speech/bulbul-v3-best-practices) · [Chat completions](https://docs.sarvam.ai/api/token-factory/chat-completions) · [Translation](https://docs.sarvam.ai/api-reference/text/translate-text)

Current pay-as-you-go rates list ₹0.49 per minute for Saaras and ₹3 per 1,000 characters for Bulbul v3. Sarvam 105B's introductory rates through the end of 2026 are ₹10 per million input tokens, ₹0.25 per million cached input tokens, and ₹25 per million output tokens. Confirm plan-specific limits and available credits in the account used for deployment. [Pricing](https://docs.sarvam.ai/api/getting-started/pricing)

Each adapter call has a wall-clock deadline and can retry a connection failure or gateway outage once. Credit exhaustion and rate limits surface to the application. Logs record endpoint, status, and elapsed time without including request or response payloads.

Contract tests use synthetic HTTP responses. A live round trip requires a configured `SARVAM_API_KEY` with available credits. To validate it, complete the browser recording, transcript review, and audio playback path with a short English clip and a code-mixed Tamil clip. Compare the transcription to the spoken input and record the elapsed time between stopping the microphone and audible playback. Browser microphone access requires localhost or HTTPS. REST is the P0 transport. Sarvam also documents streaming APIs for future latency work. [Speech-to-text transports](https://docs.sarvam.ai/api/api-guides-tutorials/speech-to-text/overview) · [Text-to-speech transports](https://docs.sarvam.ai/api/api-guides-tutorials/text-to-speech/overview)
