"""
Design tokens for Study Buddy AI.
Single source of truth for colors, spacing, typography.
Used by both Python components and CSS (via string interpolation if needed).
"""

# ============================================================
# COLOR PALETTE — "Study Hall at Dusk"
# ============================================================
COLORS = {
    # Surfaces
    "ink":        "#0F1419",   # App background
    "slate":      "#1A2028",   # Card surfaces
    "slate_2":    "#232B36",   # Elevated cards / hover
    "border":     "#2A3441",   # Subtle borders
    
    # Text
    "parchment":  "#E8E3D8",   # Primary text
    "muted":      "#8A94A2",   # Secondary text
    "dim":        "#5A6470",   # Tertiary text / disabled
    
    # Accents (each agent tier)
    "amber":      "#D4A574",   # Coordinator / active / primary
    "amber_dim":  "#8F6F4E",   # Amber muted
    "sage":       "#7BA098",   # Teaching agents (Explainer, Assessor)
    "sage_dim":   "#4F6862",   # Sage muted
    "rust":       "#C97B5F",   # Action agents (Quiz, Resources)
    "rust_dim":   "#82503D",   # Rust muted
    
    # Semantic
    "success":    "#7BA098",
    "warning":    "#D4A574",
    "danger":     "#C97B5F",
    "info":       "#8A94A2",
}

# Agent → color mapping (semantic assignment)
AGENT_COLORS = {
    "coordinator":        COLORS["amber"],
    "knowledge_assessor": COLORS["sage"],
    "explainer":          COLORS["sage"],
    "quiz_generator":     COLORS["rust"],
    "resource_finder":    COLORS["rust"],
}

# Provider → accent color
PROVIDER_COLORS = {
    "gemini":   COLORS["amber"],
    "cerebras": COLORS["sage"],
    "groq":     COLORS["sage"],
    "mistral":  COLORS["rust"],
    "cohere":   COLORS["rust"],
}


def get_agent_color(agent_id: str) -> str:
    return AGENT_COLORS.get(agent_id, COLORS["muted"])


def get_provider_color(provider: str) -> str:
    return PROVIDER_COLORS.get(provider.lower(), COLORS["muted"])