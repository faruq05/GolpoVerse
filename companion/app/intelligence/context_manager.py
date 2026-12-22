"""Compact memory carried from one request to the next instead of the whole story."""

from __future__ import annotations

from dataclasses import dataclass, field

from ..schemas.narration import Character, SegmentDirection, StoryAnalysis


@dataclass
class StoryContext:
    analysis: StoryAnalysis = field(default_factory=StoryAnalysis)
    recent: list[str] = field(default_factory=list)

    def merge(self, update: StoryAnalysis) -> None:
        """Newer sections refine the picture; characters seen earlier are kept."""
        known: dict[str, Character] = {c.name.casefold(): c for c in self.analysis.characters}
        for character in update.characters:
            old = known.get(character.name.casefold())
            if old and character.gender == "unknown":
                character = character.model_copy(update={"gender": old.gender})
            known[character.name.casefold()] = character
        values = {}
        for name in StoryAnalysis.model_fields:
            if name == "characters":
                continue
            new = getattr(update, name)
            values[name] = getattr(self.analysis, name) if new in ("", "unknown") else new
        self.analysis = StoryAnalysis(**values, characters=list(known.values())[:20])

    def remember(self, direction: SegmentDirection) -> None:
        self.recent = [*self.recent, f"{direction.speaker}: {direction.emotion}"][-4:]

    def describe(self) -> str:
        cast = "; ".join(f"{c.name} ({c.gender}) {c.description}".strip() for c in self.analysis.characters)
        return "\n".join([
            f"Premise: {self.analysis.premise}",
            f"Atmosphere: {self.analysis.atmosphere}",
            f"Scene: {self.analysis.scene}",
            f"Characters: {cast or 'none identified'}",
            f"Emotional arc so far: {self.analysis.emotional_arc}",
            f"Previous lines were read as: {', '.join(self.recent) or 'nothing yet'}",
        ])
