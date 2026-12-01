"""Calcul des scores d'une évaluation (pondérés, en %)."""

from collections import OrderedDict
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal

from .models import Answer, Assessment


@dataclass
class SectionScore:
    name: str
    earned: Decimal = Decimal(0)
    possible: Decimal = Decimal(0)
    answered: int = 0
    total: int = 0
    gaps: list[Answer] = field(default_factory=list)

    @property
    def percent(self) -> Decimal | None:
        if not self.possible:
            return None
        return (self.earned / self.possible * 100).quantize(Decimal("0.1"), ROUND_HALF_UP)


@dataclass
class Result:
    sections: list[SectionScore]

    @property
    def percent(self) -> Decimal | None:
        earned = sum((s.earned for s in self.sections), Decimal(0))
        possible = sum((s.possible for s in self.sections), Decimal(0))
        if not possible:
            return None
        return (earned / possible * 100).quantize(Decimal("0.1"), ROUND_HALF_UP)

    @property
    def answered(self) -> int:
        return sum(s.answered for s in self.sections)

    @property
    def total(self) -> int:
        return sum(s.total for s in self.sections)


def compute(assessment: Assessment) -> Result:
    requirements = assessment.framework.requirements.all()
    answers = {
        a.requirement_id: a
        for a in Answer.objects.for_org(assessment.organization)
        .filter(assessment=assessment)
        .select_related("requirement")
    }
    sections: OrderedDict[str, SectionScore] = OrderedDict()
    for req in requirements:
        section = sections.setdefault(req.section, SectionScore(req.section))
        section.total += 1
        answer = answers.get(req.pk)
        if answer is None:
            continue
        if answer.not_applicable:
            section.answered += 1
            continue
        if answer.value is None:
            continue
        section.answered += 1
        section.earned += Decimal(answer.value * req.weight)
        section.possible += Decimal(req.max_value * req.weight)
        if answer.is_gap:
            section.gaps.append(answer)
    return Result(list(sections.values()))
