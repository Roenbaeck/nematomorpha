"""Generate English lines offline with the MLX tools from Unmake My Day."""
import json
import os
from pathlib import Path
import sys

sys.dont_write_bytecode = True
root = Path(__file__).resolve().parents[2]
source = Path(os.environ.get("UNMAKE", root.parent / "GitHub/unmakemyday")).resolve()
here = root / "Tools/Audio"


def cast():
    profiles = {}
    models = json.loads((source / "Tools/Audio/cast.json").read_text())["models"]
    for speaker in ["elin", "you"]:
        reference = here / "voices" / (speaker + ".wav")
        info = json.loads(reference.with_suffix(".json").read_text())
        profiles[speaker] = dict(
            seed=info["seed"],
            direction=info["direction"],
            reference_text=info["text"],
            approved_reference=str(reference),
            reference_sha256=info["audio"]["sha256"],
        )
    lines = [
        dict(id=key, speaker=speaker, text=text, source="PLOT.md")
        for key, speaker, text in json.loads((here / "lines.json").read_text())
    ]
    return dict(models=models, language="English", speakers=profiles, lines=lines)


if __name__ == "__main__":
    sys.path.insert(0, str(source / "Tools/Audio"))
    from generate_audition import synthesise

    catalog = cast()
    # The design pass verifies and copies the original synthetic voice prints.
    synthesise(catalog, root / "work/recording", "design", set(), None)
    synthesise(catalog, root / "work/recording", "lines", set(sys.argv[1:]), None)
