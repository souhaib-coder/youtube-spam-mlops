import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def raw():
    """Jeu synthétique : les tests tournent sans les données DVC."""
    rng = np.random.default_rng(0)
    spam = ["subscribe", "channel", "check", "free", "money", "click"]
    ham = ["love", "song", "great", "voice", "dance", "music"]
    rows = [
        {
            "COMMENT_ID": i,
            "AUTHOR": "someone",
            "DATE": "",
            "CONTENT": " ".join(rng.choice(spam if i % 2 else ham, 4)) + f" ref{i}",
            "CLASS": i % 2,
        }
        for i in range(400)
    ]
    return pd.DataFrame(rows)
