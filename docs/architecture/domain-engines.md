# Domain engines

The HTTP layer validates inputs and ownership, then delegates to LearningService. The service coordinates repository revisions and leases, then calls the roleplay, evaluation, replay, mastery and progression engines. Skill packs supply scenarios, prompts, supported languages and rubric anchors. Engines call the text provider protocol. SarvamClient owns external HTTP calls and normalizes provider failures.

Roleplay returns a bounded interviewer reply from saved scenario context. Evaluation receives only question and answer pairs and returns validated competency judgments. Coaching and replay reuse the versioned rubric and its localized examples. Mastery and planning run deterministically from qualifying reports.
