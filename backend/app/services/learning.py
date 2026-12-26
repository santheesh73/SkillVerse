from asyncio import CancelledError
from datetime import UTC, datetime
from uuid import uuid4

from fastapi import HTTPException

from app.api.contracts import SessionStart, SessionView, TurnResult
from app.database.repository import Repository
from app.engines.adaptive_simulation import opening, roleplay
from app.engines.evaluation import Report, assess
from app.engines.learning_planner import plan_next
from app.engines.mastery import mastery_rows, update_mastery
from app.engines.mistake_replay import compare_retry
from app.engines.progression import project_mastery, project_skill_graph
from app.engines.skill_pack import SkillPack
from app.integrations.sarvam import SarvamClient, SarvamError
from app.services.jobs import Job, claim, running, settle


class LearningService:
    def __init__(
        self,
        repository: Repository,
        packs: dict[str, SkillPack],
        provider: SarvamClient | None,
    ):
        self.db = repository
        self.packs = packs
        self.provider = provider

    def scenario(self, scenario_id: str):
        for pack in self.packs.values():
            if scenario_id in pack.scenarios:
                return pack, pack.scenarios[scenario_id]
        raise HTTPException(404, "Scenario not found")

    def scenario_view(self, pack, scenario, language: str = "en-IN") -> dict:
        return {
            "id": scenario.id,
            "skill_id": pack.id,
            "title": scenario.title,
            "description": scenario.description,
            "objectives": scenario.objectives[language],
            "persona": pack.personas[scenario.persona_id].name,
            "difficulty": "Foundational"
            if scenario.difficulty == 1
            else "Intermediate",
            "min_turns": scenario.min_turns,
            "max_turns": scenario.max_turns,
        }

    def get(self, owner: str, key: str) -> tuple[int, dict]:
        record = self.db.get(owner, "session", key)
        if record is None:
            raise HTTPException(404, "Session not found")
        return record

    def save(self, owner: str, key: str, revision: int, record: dict) -> None:
        if not self.db.save(owner, "session", key, revision, record):
            raise HTTPException(409, "The session changed. Reload it and retry.")

    def start(self, owner: str, body: SessionStart) -> SessionView:
        defaults = self.db.profile(owner)
        languages = {
            field: defaults[field]
            for field in ("practice_language", "coaching_language")
            if field in defaults and field not in body.model_fields_set
        }
        body = SessionStart.model_validate(body.model_dump() | languages)
        pack, scenario = self.scenario(body.scenario_id)
        if (
            body.practice_language not in pack.languages.practice
            or body.coaching_language not in pack.languages.coaching
        ):
            raise HTTPException(
                422, "This skill pack does not support those languages."
            )
        view = self.scenario_view(pack, scenario, body.practice_language)
        plan = plan_next(pack, self.mastery_for(owner, pack))
        session = SessionView(
            **body.model_dump(),
            id=str(uuid4()),
            status="active",
            turns=[self.turn("character", opening(scenario, body.practice_language))],
            objectives=view["objectives"],
            persona=view["persona"],
            title=view["title"],
            max_turns=scenario.max_turns,
            min_turns=scenario.min_turns,
            hint=scenario.hints[body.practice_language],
            persona_title=pack.personas[scenario.persona_id].title,
        )
        self.db.create(
            owner,
            "session",
            session.id,
            {
                "session": session.model_dump(),
                "requests": {},
                "report": None,
                "replay": None,
                "difficulty": plan.difficulty
                if plan.scenario_id == scenario.id
                else scenario.difficulty,
                "mode": "live" if self.provider else "demo",
                "pack_version": pack.version,
            },
        )
        return session

    @staticmethod
    def turn(role: str, text: str) -> dict:
        return {"id": str(uuid4()), "role": role, "text": text}

    async def audio(self, text: str, language: str) -> str | None:
        if self.provider is None:
            return None
        return "data:audio/wav;base64," + await self.provider.speak(text, language)

    def session_provider(self, record: dict) -> SarvamClient | None:
        if record.get("mode") == "demo":
            return None
        if record.get("mode") == "live" and self.provider is None:
            raise HTTPException(
                503, "This session is waiting for Sarvam to be available."
            )
        return self.provider

    def check_voice_turn(self, record: dict, request_id: str) -> str | None:
        """Return the saved transcript on retry, before spending another STT call."""
        if record["session"]["status"] != "active":
            raise HTTPException(409, "This session no longer accepts turns.")
        pending = record.get("pending_turn")
        if not pending:
            return None
        if running(pending["job"]):
            raise HTTPException(
                409, "A reply is already being processed. Try again shortly."
            )
        if pending["request_id"] == request_id:
            return pending["turn"]["text"]
        return None

    async def send_turn(
        self,
        owner: str,
        key: str,
        text: str,
        request_id: str,
        *,
        synthesize: bool = True,
    ) -> TurnResult:
        revision, record = self.get(owner, key)
        session = record["session"]
        if request_id in record["requests"]:
            return TurnResult(session=session)
        if session["status"] != "active":
            raise HTTPException(409, "This session no longer accepts turns.")
        pack, scenario = self.scenario(session["scenario_id"])
        count = sum(turn["role"] == "learner" for turn in session["turns"])
        if count >= scenario.max_turns:
            raise HTTPException(
                409, "Turn limit reached. Complete the session for feedback."
            )
        self.check_voice_turn(record, request_id)
        pending = record.get("pending_turn")
        same_request = bool(pending and pending["request_id"] == request_id)
        learner_turn = pending["turn"] if same_request else self.turn("learner", text)
        if same_request and learner_turn["text"] != text:
            raise HTTPException(409, "Retry this request with its original response.")
        job = claim(pending["job"] if same_request else None)
        record["pending_turn"] = {
            "request_id": request_id,
            "turn": learner_turn,
            "job": job,
        }
        self.save(owner, key, revision, record)
        revision += 1
        turns = [*session["turns"], learner_turn]
        language = session["practice_language"]
        try:
            provider = self.session_provider(record)
            reply = await roleplay(
                provider,
                pack,
                scenario,
                turns,
                language,
                record.get("difficulty", scenario.difficulty),
            )
        except ValueError as error:
            self.fail_job(owner, key, revision, record, job)
            raise HTTPException(
                502, "The interviewer response could not be verified. Try again."
            ) from error
        except (Exception, CancelledError):
            self.fail_job(owner, key, revision, record, job)
            raise
        record.pop("pending_turn")
        session["turns"] = [*turns, self.turn("character", reply)]
        record["requests"][request_id] = session["turns"][-1]["id"]
        self.save(owner, key, revision, record)
        if not synthesize:
            return TurnResult(session=session)
        try:
            audio = await self.audio(reply, language) if provider else None
        except SarvamError:
            return TurnResult(
                session=session,
                warning="The reply was saved. Audio is temporarily unavailable.",
            )
        return TurnResult(session=session, audio=audio)

    def fail_job(
        self, owner: str, key: str, revision: int, record: dict, job: Job
    ) -> None:
        settle(job, "retryable_failure")
        self.db.save(owner, "session", key, revision, record)

    async def complete(self, owner: str, key: str) -> Report:
        revision, record = self.get(owner, key)
        if record["report"]:
            return Report.model_validate(record["report"])
        session = record["session"]
        pack, scenario = self.scenario(session["scenario_id"])
        if (
            sum(turn["role"] == "learner" for turn in session["turns"])
            < scenario.min_turns
        ):
            raise HTTPException(
                409, f"Send at least {scenario.min_turns} replies before finishing."
            )
        if record.get("pending_turn"):
            raise HTTPException(
                409, "Finish the pending reply before requesting feedback."
            )
        previous_job = record.get("evaluation_job")
        if running(previous_job):
            raise HTTPException(
                409, "Evaluation is already running. Try again shortly."
            )
        job = claim(previous_job)
        record["evaluation_job"] = job
        session["status"] = "evaluating"
        self.save(owner, key, revision, record)
        revision += 1
        try:
            report = await assess(
                self.session_provider(record),
                pack,
                scenario,
                session["turns"],
                session["coaching_language"],
                practice_language=session["practice_language"],
            )
        except (Exception, CancelledError):
            self.fail_job(owner, key, revision, record, job)
            raise
        settle(job, "completed")
        session["status"] = "completed"
        record["evaluated_at"] = datetime.now(UTC).isoformat()
        record["report"] = report.model_dump(mode="json")
        if not self.db.save(owner, "session", key, revision, record):
            existing = self.get(owner, key)[1]["report"]
            if existing:
                return Report.model_validate(existing)
            raise HTTPException(409, "The session changed. Reload it and retry.")
        return report

    def replay(self, owner: str, key: str) -> dict:
        revision, record = self.get(owner, key)
        if record["replay"]:
            return self.replay_view(record["replay"])
        target = (record["report"] or {}).get("retry")
        if target is None:
            raise HTTPException(409, "There is no assessed competency to retry.")
        attempt = {
            "id": key,
            **target,
            "retry_score": None,
            "feedback": None,
            "request_id": None,
        }
        record["replay"] = attempt
        self.save(owner, key, revision, record)
        return self.replay_view(attempt)

    @staticmethod
    def replay_view(attempt: dict) -> dict:
        return {key: value for key, value in attempt.items() if key != "request_id"}

    async def finish_replay(
        self, owner: str, key: str, text: str, request_id: str
    ) -> dict:
        revision, record = self.get(owner, key)
        attempt = record["replay"]
        if attempt is None:
            raise HTTPException(404, "Replay not found")
        if attempt["request_id"] == request_id:
            return self.replay_view(attempt)
        if attempt["request_id"]:
            raise HTTPException(409, "This replay is already complete.")
        session = record["session"]
        pack, scenario = self.scenario(session["scenario_id"])
        report = await assess(
            self.session_provider(record),
            pack,
            scenario,
            [self.turn("character", attempt["prompt"]), self.turn("learner", text)],
            session["coaching_language"],
            target_id=attempt["competency_id"],
            practice_language=session["practice_language"],
            is_replay_followup=attempt["is_followup"],
        )
        score = next(
            row for row in report.competencies if row.id == attempt["competency_id"]
        )
        comparison = compare_retry(Report.model_validate(record["report"]), report)
        attempt.update(
            retry_score=comparison["after"],
            feedback=score.feedback,
            comparison=comparison,
            request_id=request_id,
            response=text,
        )
        self.save(owner, key, revision, record)
        return self.replay_view(attempt)

    def mastery_for(self, owner: str, pack: SkillPack):
        previous = {}
        for record in self.db.list(owner, "session"):
            if record["report"] and record["session"]["scenario_id"] in pack.scenarios:
                previous = update_mastery(
                    pack, previous, Report.model_validate(record["report"])
                )
        return previous

    def progression(self, owner: str):
        records = self.db.list(owner, "session")
        pack = (
            self.scenario(records[-1]["session"]["scenario_id"])[0]
            if records
            else next(iter(self.packs.values()))
        )
        previous = self.mastery_for(owner, pack)
        return mastery_rows(pack, previous), plan_next(pack, previous)

    def mastery_history(self, owner: str, skill_id: str | None = None):
        records = self.db.list(owner, "session")
        if skill_id is None:
            skill_id = (
                self.scenario(records[-1]["session"]["scenario_id"])[0].id
                if records
                else next(iter(self.packs))
            )
        pack = self.packs.get(skill_id)
        if pack is None:
            raise HTTPException(404, "Skill not found.")
        return project_mastery(pack, records)

    def skill_graph(self, owner: str, skill_id: str | None = None):
        history = self.mastery_history(owner, skill_id)
        return project_skill_graph(self.packs[history.skill_id], history.mastery)
