import json
import sys
from pathlib import Path

from engine.assets.library import seed
from engine.compositor.movie import render
from engine.core.config import capabilities
from engine.core.models import Render
from engine.director.offline import example
from engine.director.story import Story, direct_story

if __name__ == "__main__":
    seed()
    if sys.argv[1:] == ["probe"]:
        print(json.dumps(capabilities(), indent=2))
    elif sys.argv[1:] == ["example"]:
        print(example().model_dump_json(indent=2))
    elif len(sys.argv) == 4 and sys.argv[1] == "direct":
        from engine.director.interpret import Brief
        from engine.director.universal import propose

        proposal = propose(Brief.model_validate_json(Path(sys.argv[2]).read_bytes()))
        output = Path(sys.argv[3])
        output.parent.mkdir(parents=True, exist_ok=True)
        output.with_suffix(".report.json").write_text(
            proposal.model_dump_json(indent=2, exclude={"project"}), encoding="utf8"
        )
        for check in proposal.checks:
            print(check.state, check.subject, check.detail)
        if not proposal.project:
            sys.exit("Resolve readiness issues before rendering.")
        output.write_text(proposal.project.model_dump_json(indent=2), encoding="utf8")
    elif len(sys.argv) == 4 and sys.argv[1] == "plan":
        project = direct_story(
            Story.model_validate_json(Path(sys.argv[2]).read_bytes())
        )
        Path(sys.argv[3]).write_text(
            project.model_dump_json(indent=2), encoding="utf-8"
        )
    elif len(sys.argv) == 3:
        data = json.loads(Path(sys.argv[1]).read_text(encoding="utf8"))
        request = Render.model_validate(
            data if "project" in data else {"project": data}
        )
        render(request, Path(sys.argv[2]), print)
    else:
        sys.exit(
            "python -m engine probe | example | direct BRIEF.json PROJECT.json | plan STORY.json PROJECT.json | INPUT.json OUTPUT.mp4"
        )
