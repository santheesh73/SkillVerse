import asyncio
import base64
import json
import wave
from collections import OrderedDict
from contextlib import asynccontextmanager
from io import BytesIO
from pathlib import Path
from time import monotonic
from uuid import uuid4

import httpx
import structlog
from fastapi import (
    Depends,
    FastAPI,
    File,
    Form,
    Header,
    HTTPException,
    Request,
    Response,
    UploadFile,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import ValidationError
from sqlalchemy import text

from app.api.contracts import (
    DemoAccess,
    EvaluationStatus,
    HealthView,
    LearnerProfile,
    ProfilePatch,
    ReplayStart,
    ReplayView,
    ScenarioView,
    SessionStart,
    SessionView,
    SkillView,
    SpeechInput,
    SpeechResult,
    TurnInput,
    TurnResult,
    TurnView,
)
from app.database.repository import Base, Repository
from app.engines.evaluation import Report
from app.engines.learning_planner import Plan
from app.engines.mastery import MasteryRow
from app.engines.progression import MasteryHistory, SkillGraph
from app.engines.skill_pack import Competency, load_skill_packs
from app.integrations.sarvam import SarvamClient, SarvamError
from app.services.jobs import running
from app.services.learning import LearningService
from app.settings import Settings

log = structlog.get_logger()
ROOT = Path(__file__).resolve().parents[2]
API = "/api/v1"


def create_app(config: Settings | None = None) -> FastAPI:
    config = config or Settings()
    config.validate_deployment()
    db = Repository(config.database_url)
    buckets: OrderedDict[tuple[str, str], tuple[float, int]] = OrderedDict()
    voice_slots = asyncio.Semaphore(4)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        structlog.configure(
            processors=[
                structlog.contextvars.merge_contextvars,
                structlog.processors.TimeStamper(fmt="iso", utc=True),
                structlog.processors.JSONRenderer(),
            ]
        )
        if config.app_env != "production":
            Base.metadata.create_all(db.engine)
        provider = (
            SarvamClient(
                config.sarvam_api_key,
                timeout=config.provider_timeout_seconds,
                stt_model=config.sarvam_stt_model,
                tts_model=config.sarvam_tts_model,
                speaker=config.sarvam_tts_speaker,
                llm_model=config.sarvam_llm_model,
            )
            if config.sarvam_api_key
            else None
        )
        app.state.learning = LearningService(
            db, load_skill_packs(ROOT / "skill-packs"), provider
        )
        async with httpx.AsyncClient(timeout=5) as auth_client:
            app.state.auth_client = auth_client
            try:
                yield
            finally:
                if provider:
                    await provider.close()
                db.engine.dispose()

    app = FastAPI(title="SkillVerse API", version="0.1.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.allowed_origins.split(","),
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    def limit(group: str, identity: str, maximum: int) -> None:
        now = monotonic()
        key = (group, identity)
        started, count = buckets.get(key, (now, 0))
        if now - started >= 60:
            started, count = now, 0
        if count >= maximum:
            raise HTTPException(
                429,
                "Too many requests. Try again shortly.",
                headers={"Retry-After": "60"},
            )
        buckets[key] = (started, count + 1)
        buckets.move_to_end(key)
        if len(buckets) > 4096:
            buckets.popitem(last=False)

    @app.middleware("http")
    async def observe(request: Request, call_next):
        request_id = str(uuid4())
        started = monotonic()
        length = request.headers.get("content-length", "0")
        if length.isdecimal() and int(length) > config.max_audio_size_bytes + 65_536:
            result = JSONResponse({"detail": "Request is too large."}, status_code=413)
        else:
            with structlog.contextvars.bound_contextvars(request_id=request_id):
                result = await call_next(request)
        result.headers["X-Request-ID"] = request_id
        route = request.scope.get("route")
        log.info(
            "http_request",
            request_id=request_id,
            route=getattr(route, "path", None),
            method=request.method,
            status=result.status_code,
            duration_ms=round((monotonic() - started) * 1000),
        )
        return result

    @app.exception_handler(SarvamError)
    async def provider_error(_request: Request, error: SarvamError):
        if error.kind == "no_speech":
            return JSONResponse(
                {"detail": "No usable speech detected. Try again or type your reply."},
                status_code=422,
            )
        if error.kind == "rate_limit":
            return JSONResponse(
                {"detail": "Sarvam is busy. Try again shortly."},
                status_code=503,
                headers={"Retry-After": str(error.retry_after_seconds)}
                if error.retry_after_seconds is not None
                else None,
            )
        if error.status_code == 402:
            return JSONResponse(
                {"detail": "Sarvam credits are exhausted."}, status_code=503
            )
        return JSONResponse(
            {
                "detail": "Sarvam is temporarily unavailable. Your saved progress is intact."
            },
            status_code=503,
        )

    @app.exception_handler(ValidationError)
    @app.exception_handler(ValueError)
    async def invalid_output(_request: Request, _error: ValueError):
        return JSONResponse(
            {"detail": "The model response could not be verified. Try again."},
            status_code=502,
        )

    async def owner(request: Request, authorization: str = Header(default="")) -> str:
        scheme, _, token = authorization.partition(" ")
        if scheme.lower() != "bearer" or not token or len(token) > 8192:
            raise HTTPException(401, "Sign in or start a demo session.")
        if config.enable_demo and len(token) == 43:
            identity = db.identify(token)
            if identity:
                limit("learner", identity, 90)
                return identity
        if config.supabase_url and config.supabase_publishable_key:
            try:
                result = await request.app.state.auth_client.get(
                    config.supabase_url.rstrip("/") + "/auth/v1/user",
                    headers={
                        "apikey": config.supabase_publishable_key,
                        "Authorization": authorization,
                    },
                )
            except httpx.RequestError as error:
                raise HTTPException(
                    503, "Sign-in verification is unavailable."
                ) from error
            if result.is_success and (identity := result.json().get("id")):
                limit("learner", identity, 90)
                return identity
        raise HTTPException(401, "Your session expired. Sign in again.")

    def service(request: Request) -> LearningService:
        return request.app.state.learning

    @app.get(API + "/health", response_model=HealthView)
    async def health():
        return {"status": "ok", "mode": "live" if config.sarvam_api_key else "demo"}

    @app.get(API + "/ready")
    def ready():
        with db.engine.connect() as connection:
            connection.execute(text("select 1"))
        return {"status": "ready"}

    @app.post(API + "/demo", status_code=201, response_model=DemoAccess)
    async def demo(request: Request):
        if not config.enable_demo:
            raise HTTPException(403, "Demo access is disabled.")
        limit("demo", request.client.host if request.client else "unknown", 8)
        return {"token": db.new_identity()}

    @app.get(API + "/me")
    async def me(identity: str = Depends(owner)):
        return {
            "id": identity,
            "profile": LearnerProfile.model_validate(db.profile(identity)),
        }

    @app.patch(API + "/me/profile", response_model=LearnerProfile)
    @app.post(API + "/onboarding", response_model=LearnerProfile)
    def save_profile(body: ProfilePatch, identity: str = Depends(owner)):
        updated = db.patch_profile(identity, body.model_dump(exclude_none=True))
        if updated is None:
            raise HTTPException(409, "Your profile changed. Retry the update.")
        return updated

    @app.get(API + "/skills", response_model=list[SkillView])
    def skills(learning: LearningService = Depends(service)):
        return [
            {"id": pack.id, "title": pack.name, "description": pack.description}
            for pack in learning.packs.values()
        ]

    @app.get(API + "/skills/{skill_id}", response_model=SkillView)
    def skill(skill_id: str, learning: LearningService = Depends(service)):
        pack = learning.packs.get(skill_id)
        if not pack:
            raise HTTPException(404, "Skill not found.")
        return {"id": pack.id, "title": pack.name, "description": pack.description}

    @app.get(API + "/skills/{skill_id}/competencies", response_model=list[Competency])
    def competencies(skill_id: str, learning: LearningService = Depends(service)):
        pack = learning.packs.get(skill_id)
        if not pack:
            raise HTTPException(404, "Skill not found.")
        return list(pack.competencies.values())

    @app.get(API + "/scenarios", response_model=list[ScenarioView])
    def scenarios(learning: LearningService = Depends(service)):
        return [
            learning.scenario_view(pack, scenario)
            for pack in learning.packs.values()
            for scenario in pack.scenarios.values()
        ]

    @app.post(API + "/sessions", response_model=SessionView, status_code=201)
    def start(
        body: SessionStart,
        identity: str = Depends(owner),
        learning: LearningService = Depends(service),
    ):
        return learning.start(identity, body)

    @app.get(API + "/sessions", response_model=list[SessionView])
    def sessions(identity: str = Depends(owner)):
        return [record["session"] for record in db.list(identity, "session")][::-1]

    @app.get(API + "/sessions/{key}", response_model=SessionView)
    def session(
        key: str,
        identity: str = Depends(owner),
        learning: LearningService = Depends(service),
    ):
        return learning.get(identity, key)[1]["session"]

    @app.get(API + "/sessions/{key}/turns", response_model=list[TurnView])
    def transcript(
        key: str,
        identity: str = Depends(owner),
        learning: LearningService = Depends(service),
    ):
        return learning.get(identity, key)[1]["session"]["turns"]

    @app.delete(API + "/sessions/{key}", status_code=204)
    def remove(key: str, identity: str = Depends(owner)):
        if not db.remove(identity, key):
            raise HTTPException(404, "Session not found")
        return Response(status_code=204)

    @app.post(API + "/sessions/{key}/turns", response_model=TurnResult)
    async def turn(
        key: str,
        body: TurnInput,
        identity: str = Depends(owner),
        learning: LearningService = Depends(service),
    ):
        limit("provider", identity, 15)
        return await learning.send_turn(identity, key, body.text, body.request_id)

    async def transcribe(
        identity: str, key: str, audio: UploadFile, learning: LearningService
    ) -> str:
        limit("provider", identity, 15)
        record = learning.get(identity, key)[1]
        provider = learning.session_provider(record)
        if provider is None:
            raise HTTPException(
                503, "Live voice requires Sarvam configuration. Use text in demo mode."
            )
        content_type = (audio.content_type or "").split(";")[0].lower()
        signatures = {
            "audio/webm": (0, b"\x1a\x45\xdf\xa3"),
            "audio/mp4": (4, b"ftyp"),
            "audio/wav": (0, b"RIFF"),
            "audio/ogg": (0, b"OggS"),
        }
        if content_type not in signatures:
            raise HTTPException(415, "Unsupported recording format.")
        raw = await audio.read(config.max_audio_size_bytes + 1)
        if len(raw) > config.max_audio_size_bytes:
            raise HTTPException(413, "Recording is too large.")
        offset, signature = signatures[content_type]
        if raw[offset : offset + len(signature)] != signature:
            raise HTTPException(415, "Recording does not match its format.")
        if content_type == "audio/wav":
            try:
                with wave.open(BytesIO(raw), "rb") as recording:
                    if recording.getnframes() > 30 * recording.getframerate():
                        raise HTTPException(
                            422, "Recordings must be 30 seconds or less."
                        )
                    if not recording.readframes(1):
                        raise HTTPException(422, "The recording is empty.")
            except (wave.Error, EOFError) as error:
                raise HTTPException(
                    415, "The WAV recording could not be decoded."
                ) from error
        async with voice_slots:
            transcript = await provider.transcribe(
                raw, content_type, record["session"]["practice_language"]
            )
        if not transcript.strip() or len(transcript) > 4000:
            raise HTTPException(
                422, "No usable speech detected. Try again or type your reply."
            )
        return transcript

    @app.post(API + "/sessions/{key}/voice-turn", response_model=TurnResult)
    async def voice_turn(
        key: str,
        audio: UploadFile = File(),
        request_id: str = Form(min_length=1, max_length=128),
        identity: str = Depends(owner),
        learning: LearningService = Depends(service),
        stream: bool = False,
    ):
        record = learning.get(identity, key)[1]
        if request_id in record["requests"]:
            return TurnResult(session=record["session"])
        transcript = learning.check_voice_turn(record, request_id)
        if transcript is None:
            transcript = await transcribe(identity, key, audio, learning)
        else:
            limit("provider", identity, 15)
        provider = learning.session_provider(record)
        if not stream or provider is None:
            return await learning.send_turn(identity, key, transcript, request_id)
        result = await learning.send_turn(
            identity, key, transcript, request_id, synthesize=False
        )

        async def audio_events():
            yield json.dumps({"session": result.session.model_dump(mode="json")}) + "\n"
            try:
                async for chunk in provider.stream_speech(
                    result.session.turns[-1].text, result.session.practice_language
                ):
                    yield (
                        json.dumps({"mp3": base64.b64encode(chunk).decode("ascii")})
                        + "\n"
                    )
                yield '{"done":true}\n'
            except SarvamError:
                yield '{"warning":"The reply was saved. Use the play button to retry audio."}\n'

        return StreamingResponse(
            audio_events(),
            media_type="application/x-ndjson",
            headers={"Cache-Control": "no-store, no-transform"},
        )

    @app.post(API + "/sessions/{key}/complete", response_model=Report)
    @app.post(API + "/sessions/{key}/evaluation/retry", response_model=Report)
    async def complete(
        key: str,
        identity: str = Depends(owner),
        learning: LearningService = Depends(service),
    ):
        limit("provider", identity, 15)
        return await learning.complete(identity, key)

    @app.get(API + "/sessions/{key}/evaluation", response_model=Report)
    def evaluation(
        key: str,
        identity: str = Depends(owner),
        learning: LearningService = Depends(service),
    ):
        report = learning.get(identity, key)[1]["report"]
        if not report:
            raise HTTPException(
                409, "Assessment is pending. Complete the session to continue."
            )
        return report

    @app.get(API + "/sessions/{key}/evaluation/status", response_model=EvaluationStatus)
    def evaluation_status(
        key: str,
        identity: str = Depends(owner),
        learning: LearningService = Depends(service),
    ):
        record = learning.get(identity, key)[1]
        job = record.get("evaluation_job")
        if record["report"]:
            state = "completed"
        elif job and running(job):
            state = "running"
        elif job:
            state = "retryable_failure"
        else:
            state = "pending"
        return {"state": state, "attempts": job["attempts"] if job else 0}

    @app.post(API + "/sessions/{key}/speech", response_model=SpeechResult)
    async def speech(
        key: str,
        body: SpeechInput,
        identity: str = Depends(owner),
        learning: LearningService = Depends(service),
    ):
        limit("provider", identity, 15)
        record = learning.get(identity, key)[1]
        session = record["session"]
        if body.turn_id:
            spoken = next(
                (
                    turn["text"]
                    for turn in session["turns"]
                    if turn["id"] == body.turn_id and turn["role"] == "character"
                ),
                None,
            )
            language = session["practice_language"]
        else:
            report = record["report"] or {}
            target = (report.get("retry") or {}).get("competency_id")
            spoken = next(
                (
                    item["feedback"]
                    for item in report.get("competencies", [])
                    if item["id"] == target
                ),
                None,
            )
            language = session["coaching_language"]
        if not spoken:
            raise HTTPException(404, "Speech source not found.")
        if learning.session_provider(record) is None:
            return {"audio": None}
        return {"audio": await learning.audio(spoken, language)}

    @app.post(API + "/replay", status_code=201, response_model=ReplayView)
    def replay(
        body: ReplayStart,
        identity: str = Depends(owner),
        learning: LearningService = Depends(service),
    ):
        return learning.replay(identity, body.session_id)

    @app.get(API + "/replay/{key}", response_model=ReplayView)
    def replay_details(
        key: str,
        identity: str = Depends(owner),
        learning: LearningService = Depends(service),
    ):
        attempt = learning.get(identity, key)[1]["replay"]
        if not attempt:
            raise HTTPException(404, "Replay not found.")
        return learning.replay_view(attempt)

    @app.post(API + "/replay/{key}/complete", response_model=ReplayView)
    async def finish_replay(
        key: str,
        body: TurnInput,
        identity: str = Depends(owner),
        learning: LearningService = Depends(service),
    ):
        limit("provider", identity, 15)
        return await learning.finish_replay(identity, key, body.text, body.request_id)

    @app.post(API + "/replay/{key}/voice-turn", response_model=ReplayView)
    async def spoken_replay(
        key: str,
        audio: UploadFile = File(),
        request_id: str = Form(min_length=1, max_length=128),
        identity: str = Depends(owner),
        learning: LearningService = Depends(service),
    ):
        attempt = learning.get(identity, key)[1]["replay"]
        if not attempt:
            raise HTTPException(404, "Replay not found.")
        if attempt["request_id"] == request_id:
            return learning.replay_view(attempt)
        transcript = await transcribe(identity, key, audio, learning)
        return await learning.finish_replay(identity, key, transcript, request_id)

    @app.get(API + "/mastery", response_model=list[MasteryRow])
    def mastery(
        identity: str = Depends(owner), learning: LearningService = Depends(service)
    ):
        return learning.progression(identity)[0]

    @app.get(API + "/mastery/history", response_model=MasteryHistory)
    def mastery_history(
        skill_id: str | None = None,
        identity: str = Depends(owner),
        learning: LearningService = Depends(service),
    ):
        return learning.mastery_history(identity, skill_id)

    @app.get(API + "/skill-graph", response_model=SkillGraph)
    def skill_graph(
        skill_id: str | None = None,
        identity: str = Depends(owner),
        learning: LearningService = Depends(service),
    ):
        return learning.skill_graph(identity, skill_id)

    @app.get(API + "/learning-plan", response_model=Plan)
    def learning_plan(
        identity: str = Depends(owner), learning: LearningService = Depends(service)
    ):
        return learning.progression(identity)[1]

    return app


app = create_app()
