# Evaluation verification

Automated tests cover anchor weighting, missing evidence, exact transcript quotes, prompt input isolation, same-rubric replay, and mastery exclusions. Synthetic provider fixtures validate integration behavior. Assessment accuracy, reviewer agreement, and cross-language scoring equivalence remain to be measured.

A credentialed Edge run passed in English and Tamil with synthetic microphone input. It verified recording, playback, grounded assessment, spoken coaching, and comparable voice replay. The final run recorded conversation request times of 5.2 to 7.6 seconds and replay request times of 2.8 to 6.4 seconds. These are local observations with the REST pipeline.

## Voice latency follow-up

The original four live interview requests took 5.2 to 7.6 seconds. Provider logs attributed 3.1 to 4.0 seconds to synthesis and 1.1 to 3.4 seconds to transcription. Interview reasoning took 0.25 to 0.51 seconds. Switching to Bulbul v4 Flash and concise follow-ups reduced synthesis time. A controlled comparison using the same Tamil clips measured 0.39 to 0.41 seconds for WebM/Opus transcription versus 1.27 to 1.41 seconds for WAV, with the same transcript lengths. Browser recording now sends native Opus when supported.

The optimized Edge run measured from the stop-recording click to playback start. The two English turns took 1.65 and 2.19 seconds, and the two Tamil turns took 2.26 and 2.45 seconds. These observations use synthetic microphone input with the live Sarvam endpoints and do not establish a tail-latency bound.

## Public Railway verification

On December 26, 2026 both Edge journeys passed against [the public Railway release](https://web-production-5a1bf217.up.railway.app), with synthetic microphone input and the live Sarvam endpoints. Each run verified interview playback, transcript-based assessment, spoken coaching, and a comparable spoken replay score. PostgreSQL readiness passed and anonymous access to session history returned HTTP 401.

Stop-to-playback was 3.80 and 3.96 seconds in English, and 4.59 and 4.72 seconds in Tamil. These four measurements describe this deployment check.
