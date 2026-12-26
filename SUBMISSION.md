# SkillVerse | Sarvam Year-End Hackathon

**Track** · Learn a New Skill
**Team** · [Enter the Luma-registered team name and participant names]
**Live app** · https://web-production-5a1bf217.up.railway.app
**Public source** · https://github.com/santheesh73/SkillVerse
**Demo video** · https://github.com/santheesh73/SkillVerse/releases/download/hackathon-demo/SkillVerse-Hackathon-Demo.mp4

## What problem does it solve?

People preparing for interviews need practice responding aloud to follow-up questions. Useful feedback should tell them what to change in a specific answer and give them an immediate chance to try again. SkillVerse lets learners rehearse behavioral interviews and get that feedback in English or Tamil.

## What did we build?

SkillVerse is a voice practice studio. In Interview Arena, the learner chooses a practice and coaching language, answers realistic follow-ups aloud, and opens a report that links feedback to the original transcript. They can listen to coaching and retry the same question. SkillVerse compares the before and after answers against the same competency rubric and recommends the next practice challenge. A second scenario pack, Negotiation Lab, demonstrates how another skill can use the same practice flow.

## How did we use Sarvam?

- **Saaras v4** transcribes browser-recorded English and Tamil speech.
- **Sarvam 105B** asks interview follow-ups and produces rubric-based feedback. The backend checks each scored claim against the learner's transcript.
- **Bulbul v4 Flash** speaks interviewer replies and coaching in the selected language.

## How can a judge try it?

Open the live app, enter Interview Arena, and choose Behavioral interview. Select English or Tamil for both practice and coaching. Record two responses, finish the session, and select **Listen to coaching**. Then choose **Start targeted replay** and answer the original question again. The report shows the original and retry scores side by side when evidence supports both scores.

The public Railway deployment passed complete browser tests in both languages using synthetic microphone audio and live Sarvam calls. It supports guest access.

## Submission checklist

Add the registered participants, then copy the draft into the final form linked by the organizers in Discord. The leaderboard update form tracks build progress separately.
