"""Story events the agent writes on purpose (the aquarium skill tells it when).

  python event.py investigate <project> "<short ticket title>"   opens the investigation board
  python event.py fact "<verified fact, short>"                   pins a card on the board
  python event.py check before|after|ok|gap "<label>"             non-regression scale

Short texts (90 characters max), no personal data, no secret: they are shown on screen.
"""
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from hook import SECRET, project_dir, write  # noqa: E402

CHECK = {"before": "avant", "after": "apres", "ok": "ok", "gap": "ecart"}


def short(text):
    text = " ".join(str(text).split())
    if not text or len(text) > 90:
        raise ValueError("empty or too long text (90 characters max)")
    if SECRET.search(text):
        raise ValueError("text refused: it mentions a secret")
    return text


def event(args):
    """Turns the arguments into an event (dict); ValueError when the call is invalid."""
    if len(args) == 3 and args[0] == "investigate" and re.fullmatch(r"[\w-]+", args[1]):
        return {"evt": "Enquete", "projet": args[1], "texte": short(args[2])}
    if len(args) == 2 and args[0] == "fact":
        return {"evt": "Fait", "texte": short(args[1])}
    if len(args) == 3 and args[0] == "check" and args[1] in CHECK:
        return {"evt": "Balance", "etape": CHECK[args[1]], "texte": short(args[2])}
    raise ValueError(__doc__)


if __name__ == "__main__":
    try:
        write(event(sys.argv[1:]), project_dir() / ".aquarium" / "data")
    except ValueError as e:
        sys.exit(f"event.py: {e}")
