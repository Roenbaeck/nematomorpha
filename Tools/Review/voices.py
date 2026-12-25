"""Additional kitchen lines, using the original actors and voice references."""
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / "Tools/Audio"))
from perform import source, cast

# Maj is pronounced "Mai" here, as on the walk home.
lines = {
    "under": ("elin", "Can we watch it again? Stop it when my head goes under."),
    "surface": ("elin", "Now stop it when I come back up."),
    "seconds": ("you", "About two seconds."),
    "maj": ("elin", "Had he already spoken to Maj by then?"),
    "hear": ("elin", "Can you hear anyone talking?"),
}
work = root / "work/review"

if __name__ == "__main__":
    sys.path.insert(0, str(source / "Tools/Audio"))
    from generate_audition import synthesise

    catalog = cast()
    catalog["lines"] = [
        dict(id=key, speaker=who, text=text.replace("Maj", "Mai"), source="PLOT.md")
        for key, (who, text) in lines.items()
    ]
    synthesise(catalog, work, "design", set(), None)
    synthesise(catalog, work, "lines", set(sys.argv[1:]), None)
