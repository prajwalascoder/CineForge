import json
import sys
from pathlib import Path

from engine.assets.library import seed
from engine.compositor.movie import render
from engine.core.config import capabilities
from engine.core.models import Render
from engine.director.offline import example

if __name__ == "__main__":
    seed()
    if sys.argv[1:] == ["probe"]:
        print(json.dumps(capabilities(), indent=2))
    elif sys.argv[1:] == ["example"]:
        print(example().model_dump_json(indent=2))
    elif len(sys.argv) == 3:
        data = json.loads(Path(sys.argv[1]).read_text(encoding="utf8"))
        request = Render.model_validate(
            data if "project" in data else {"project": data}
        )
        render(request, Path(sys.argv[2]), print)
    else:
        sys.exit("python -m engine probe | example | INPUT.json OUTPUT.mp4")
