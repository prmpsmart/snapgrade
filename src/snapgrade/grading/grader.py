"""Orchestrates the full grading pipeline: preprocess -> decode metadata -> decode
identity -> reconstruct SheetGeometry -> classify every bubble -> resolve each
question -> score against a correction matrix, if given."""

from __future__ import annotations

import numpy as np

from snapgrade.sheets import AnswerStatus, CorrectionMatrix, OptionLetter, SheetGeometry

from .classifier import BubbleClassifier
from .codes import CodeReader
from .preprocessing import ImagePreprocessor
from .results import GradingResult, QuestionResult


class SheetGrader:
    def __init__(
        self,
        code_reader: CodeReader | None = None,
        classifier: BubbleClassifier | None = None,
        preprocessor: ImagePreprocessor | None = None,
    ) -> None:
        self.code_reader = code_reader or CodeReader()
        self.classifier = classifier or BubbleClassifier()
        self.preprocessor = preprocessor or ImagePreprocessor()

    def grade(
        self, image: np.ndarray, correction_matrix: CorrectionMatrix | None = None
    ) -> GradingResult:
        image = self.preprocessor.prepare(image)

        metadata = self.code_reader.read_metadata(image)
        identity_code = self.code_reader.read_identity(image)

        spec = metadata.to_spec()
        if correction_matrix is not None:
            correction_matrix.validate(spec)

        geometry = SheetGeometry(spec, metadata.mode)

        ratios_by_question: dict[int, dict[OptionLetter, float]] = {}
        for bubble in geometry.bubble_positions():
            ratio = self.classifier.ink_ratio(image, bubble)
            ratios_by_question.setdefault(bubble.question, {})[bubble.option] = ratio

        questions: list[QuestionResult] = []
        for question in range(1, spec.num_questions + 1):
            ratios = ratios_by_question.get(question, {})
            filled = [
                option
                for option, ratio in ratios.items()
                if ratio >= self.classifier.fill_threshold
            ]

            if len(filled) == 0:
                status, detected = AnswerStatus.BLANK, None
            elif len(filled) == 1:
                status, detected = AnswerStatus.ANSWERED, filled[0]
            else:
                status, detected = AnswerStatus.AMBIGUOUS, None

            correct = (
                correction_matrix.answer_for(question) if correction_matrix else None
            )
            questions.append(
                QuestionResult(question, status, detected, filled, ratios, correct)
            )

        return GradingResult(identity_code, spec.sheet_type, questions)
