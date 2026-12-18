"""Prétraitement embarqué dans le modèle : identique à l'entraînement et en production."""

import html
import re
import string
import unicodedata

import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin

# Lettres cyrilliques et grecques visuellement identiques aux lettres latines.
HOMOGLYPHS = str.maketrans("аеорсухіјѕАВЕКМНОРСТХοα", "aeopcyxijsABEKMHOPCTXoa")
LEET = str.maketrans("013457@$", "oieastas")
URL = re.compile(
    r"(https?://|www\.)\S+|\b[\w-]+\s?(\.|\(dot\)|\[dot\])\s?(com|net|org|ly|be|tv|info|ma)\b\S*",
    re.IGNORECASE,
)
MIXED = re.compile(r"\S*[^\W\d_]\S*")


def strip_invisible(text):
    return "".join(c for c in text if unicodedata.category(c) != "Cf")


def normalize(text):
    """Annule les déguisements courants : HTML, invisibles, homoglyphes, leetspeak, URL."""
    text = strip_invisible(unicodedata.normalize("NFKC", html.unescape(text)))
    text = URL.sub(" urltoken ", text.translate(HOMOGLYPHS))
    # Seuls les mots contenant une lettre sont traduits : « 100 » reste un nombre.
    return MIXED.sub(lambda m: m.group().translate(LEET), text).lower()


def text_stats(texts):
    """Longueur, % ponctuation, % majuscules : les trois features du notebook d'origine."""
    rows = []
    for text in texts:
        chars = [c for c in text if not c.isspace()]
        n = max(len(chars), 1)
        rows.append(
            [
                len(chars),
                100 * sum(c in string.punctuation for c in chars) / n,
                100 * sum(c.isupper() for c in chars) / n,
            ]
        )
    return np.array(rows, dtype=float).reshape(-1, 3)


class TextStats(TransformerMixin, BaseEstimator):
    def fit(self, X, y=None):
        return self

    def transform(self, X):
        return text_stats(X)

    def __sklearn_is_fitted__(self):
        return True
