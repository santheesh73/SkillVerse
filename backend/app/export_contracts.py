"""Export source-controlled contracts from their runtime validators."""

import json
from pathlib import Path

from app.engines.skill_pack import SkillPack
from app.main import app


def main() -> None:
    output = Path(__file__).resolve().parents[2] / "shared" / "contracts"
    for filename, schema in (
        ("openapi.json", app.openapi()),
        ("skill-pack.schema.json", SkillPack.model_json_schema()),
    ):
        (output / filename).write_text(
            json.dumps(schema, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )


if __name__ == "__main__":
    main()
