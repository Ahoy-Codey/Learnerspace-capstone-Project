"""CSS loader — reads from assets/style.css."""

from pathlib import Path


def load_css() -> str:
    """Load the compiled stylesheet."""
    css_path = Path(__file__).parent.parent / "assets" / "style.css"
    if css_path.exists():
        return f"<style>{css_path.read_text(encoding='utf-8')}</style>"
    return "<style>/* style.css not found */</style>"


# Backwards-compatible alias
def get_css() -> str:
    return load_css()