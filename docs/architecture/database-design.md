# Database design

The first migration uses two tables. demo_identities binds a hashed browser secret to a short-lived learner identity. learning_records stores an owned, revisioned session aggregate with transcript turns, evaluation, and the targeted retry. A compare-and-swap write prevents conflicting requests from overwriting committed state.

Mastery is reconstructed from completed compatible reports in session order. Deleting a session removes its report, transcript, replay, and contribution to mastery. Audio is processed in memory and is never saved by SkillVerse. The current aggregate schema precedes the normalized production schema in the original directive.
