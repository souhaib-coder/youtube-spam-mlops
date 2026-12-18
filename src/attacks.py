"""Attaques par évasion : un spam reste lisible pour un humain mais change pour le modèle."""

ATTACKS = {
    "leetspeak": lambda t: t.translate(str.maketrans("aeioAEIO", "@310@310")),
    "homoglyphs": lambda t: t.translate(str.maketrans("aeopc", "аеорс")),
    "zero_width": lambda t: "\u200b".join(t),
    "url_spacing": lambda t: t.replace(".com", " (dot) com").replace("http", "hxxp"),
}
