"""Layer 2: lightweight ML text classifier (scikit-learn).

Character n-gram TF-IDF + Logistic Regression. Character n-grams work across
Devanagari, Roman Hinglish and English and tolerate speech-to-text spelling noise.
Tiny (<2 MB), trains in seconds, runs in ~1 ms on a laptop CPU.
"""
from __future__ import annotations

import csv
import logging
from pathlib import Path

import joblib

from .lexicon import normalize

log = logging.getLogger("satark.ml")
ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "train_utterances.csv"
MODEL = ROOT / "models" / "scam_text_clf.joblib"


def _load_rows(path: Path = DATA):
    texts, labels = [], []
    with open(path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            texts.append(normalize(r["text"]))
            labels.append(int(r["label"]))
    return texts, labels


def build_pipeline():
    """Character n-grams cope with spelling mistakes from speech-to-text; word n-grams add phrases.
    A linear SVM, calibrated so the output works as a probability."""
    from sklearn.calibration import CalibratedClassifierCV
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.pipeline import FeatureUnion, Pipeline
    from sklearn.svm import LinearSVC

    return Pipeline([
        ("features", FeatureUnion([
            ("chars", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), min_df=2, sublinear_tf=True, max_features=120000)),
            ("words", TfidfVectorizer(analyzer="word", ngram_range=(1, 2), min_df=2, sublinear_tf=True, token_pattern=r"\S+")),
        ])),
        ("clf", CalibratedClassifierCV(LinearSVC(C=0.5, class_weight="balanced"), cv=3)),
    ])


def train(save: bool = True):
    if not DATA.exists():
        # build the synthetic dataset on first run
        import runpy
        runpy.run_path(str(ROOT / "scripts" / "build_dataset.py"), run_name="__main__")
    texts, labels = _load_rows()
    pipe = build_pipeline()
    pipe.fit(texts, labels)
    if save:
        import sklearn

        MODEL.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump({"sklearn": sklearn.__version__, "pipe": pipe}, MODEL)
    return pipe


class TextModel:
    def __init__(self, pipe):
        self.pipe = pipe

    @classmethod
    def load(cls) -> "TextModel | None":
        """Use the saved model only if it was built with this laptop's scikit-learn; otherwise rebuild it
        (a few seconds). A model saved by another version can load fine and still crash when used."""
        import sklearn

        try:
            if MODEL.exists():
                obj = joblib.load(MODEL)
                if isinstance(obj, dict) and obj.get("sklearn") == sklearn.__version__:
                    m = cls(obj["pipe"])
                    m.pipe.predict_proba(["test"])
                    return m
                log.info("text model was built with another scikit-learn version, rebuilding it")
        except Exception as e:
            log.warning("could not load text model (%s), rebuilding it", e)
        try:
            return cls(train())
        except Exception as e:
            log.error("text model unavailable: %s", e)
            return None

    def proba(self, text: str) -> float | None:
        try:
            return float(self.pipe.predict_proba([normalize(text)])[0][1])
        except Exception as e:  # never let this layer break a check; the rules still work
            log.warning("text model failed: %s", e)
            return None
