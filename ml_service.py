"""Inference helpers for the academic demonstration.

Models must be the trusted, locally trained artifacts in the models folder.
These predictions are support indicators, not official grades or decisions.
"""

import json
import logging
import math
import re
from functools import lru_cache
from pathlib import Path

MODEL_DIR = Path(__file__).resolve().parent / "models"
RISK_FEATURES = ["G1", "G2", "failures", "studytime"]
SENTIMENT_CLASSES = {"Negative", "Neutral", "Positive"}
logger = logging.getLogger(__name__)


@lru_cache(maxsize=2)
def load_model(name):
    # Import only when a prediction is requested. A missing ML dependency
    # must not prevent login, admission, or other portal pages from opening.
    import joblib
    import sklearn

    filenames = {
        "risk": ("academic_risk.joblib", "academic_risk_metadata.json"),
        "sentiment": ("sentiment_model.joblib", "sentiment_metadata.json"),
    }
    model_name, metadata_name = filenames[name]

    with (MODEL_DIR / metadata_name).open(encoding="utf-8-sig") as file:
        metadata = json.load(file)

    if sklearn.__version__ != metadata.get("sklearn_version"):
        raise ValueError("scikit-learn version differs from training version")

    # Only load the project's own trusted model files, never web uploads
    # supplied by students or other portal users.
    model = joblib.load(MODEL_DIR / model_name)

    if name == "risk":
        if metadata.get("features") != RISK_FEATURES:
            raise ValueError("Unexpected academic risk feature schema")
        if list(getattr(model, "feature_names_in_", [])) != RISK_FEATURES:
            raise ValueError("Model feature names do not match metadata")
        if list(model.classes_) != [0, 1]:
            raise ValueError("Unexpected academic risk classes")
        if metadata.get("target") != "G3 below 10":
            raise ValueError("Unexpected academic risk target")
        thresholds = metadata["risk_thresholds"]
        if not 0 < thresholds["medium"] < thresholds["high"] < 1:
            raise ValueError("Invalid academic risk thresholds")
    else:
        if (
            set(metadata.get("classes", [])) != SENTIMENT_CLASSES
            or set(model.classes_) != SENTIMENT_CLASSES
        ):
            raise ValueError("Unexpected sentiment class labels")

    return model, metadata


def _number(value, minimum, maximum, integer=False):
    # A missing value is not zero. Zero is a valid recorded exam score
    # or failure count, but missing or invalid values must not be imputed.
    if value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None

    if not math.isfinite(number) or not minimum <= number <= maximum:
        return None
    if integer and not number.is_integer():
        return None

    return int(number) if integer else number


def _risk_level(probability, thresholds):
    if probability >= thresholds["high"]:
        return "High"
    if probability >= thresholds["medium"]:
        return "Medium"
    return "Low"


def predict_academic_risk(profile, subjects):
    """Assess eligible enrolled theory subjects with both sessional marks.

    This model was trained on mathematics course grades, not semester-wide
    outcomes. The summary is the maximum *subject* model score, not the
    probability of failing a semester. Results published after the final
    exam are identified as retrospective estimates.
    """
    eligible = [
        subject for subject in subjects
        if subject.get("course_type") in ("theory", "theory_practical")
    ]
    if not eligible:
        return None, "No eligible theory subjects"

    failures = _number(profile.get("previous_failures"), 0, 3, integer=True)
    studytime = _number(profile.get("studytime"), 1, 4, integer=True)

    if failures is None or studytime is None:
        return None, "Previous failure or study-time information unavailable"

    rows = []
    assessed_subjects = []
    for subject in eligible:
        g1 = _number(subject.get("G1"), 0, 20)
        g2 = _number(subject.get("G2"), 0, 20)
        if g1 is None or g2 is None:
            continue
        rows.append([g1, g2, failures, studytime])
        assessed_subjects.append(subject)

    if not rows:
        return None, "Insufficient academic data"

    try:
        import pandas as pd

        model, metadata = load_model("risk")
        inputs = pd.DataFrame(rows, columns=RISK_FEATURES)
        positive_index = list(model.classes_).index(1)
        probabilities = model.predict_proba(inputs)[:, positive_index]
        thresholds = metadata["risk_thresholds"]

        assessments = []
        for subject, probability in zip(assessed_subjects, probabilities):
            probability = float(probability)
            if not math.isfinite(probability) or not 0 <= probability <= 1:
                raise ValueError("Invalid model probability")

            assessments.append({
                "subject_id": subject["subject_id"],
                "subject_code": subject["subject_code"],
                "subject_name": subject["subject_name"],
                "risk_level": _risk_level(probability, thresholds),
                "risk_score": round(probability * 100, 2),
                "retrospective": subject.get("final_marks") is not None,
                "is_demo": bool(subject.get("term_is_demo") or
                                subject.get("marks_is_demo")),
            })

        highest_index = max(
            range(len(assessments)), key=lambda index: probabilities[index]
        )
        highest = assessments[highest_index]
        counts = {
            level: sum(item["risk_level"] == level for item in assessments)
            for level in ("Low", "Medium", "High")
        }

        guidance = {
            "Low": "Keep reviewing your subjects regularly.",
            "Medium": "Review difficult topics and ask your faculty for support.",
            "High": "Arrange a discussion with your faculty about revision and support.",
        }

        return {
            "risk_level": highest["risk_level"],
            "risk_score": highest["risk_score"],
            "highest_subject": highest["subject_name"],
            "highest_retrospective": highest["retrospective"],
            "assessed_count": len(assessments),
            "eligible_count": len(eligible),
            "counts": counts,
            "subjects": assessments,
            "recommendation": guidance[highest["risk_level"]],
            "has_demo_data": any(item["is_demo"] for item in assessments),
        }, "Prediction available"

    except Exception as error:
        # Log the failure type, not a student's academic data.
        logger.warning("Academic risk model unavailable (%s)", type(error).__name__)
        return None, "Model unavailable"


def predict_sentiment(comment):
    """Return the trained English sentiment model's label, or None on failure."""
    # Identical normalization to the training notebook.
    cleaned = re.sub(r"\s+", " ", str(comment).lower().strip())
    if not cleaned:
        return None

    try:
        model, _ = load_model("sentiment")
        label = str(model.predict([cleaned])[0])
        if label not in SENTIMENT_CLASSES:
            raise ValueError("Invalid model sentiment label")
        return label

    except Exception as error:
        # Preserve the feedback even if NLP prediction cannot run.
        logger.warning("Sentiment model unavailable (%s)", type(error).__name__)
        return None
