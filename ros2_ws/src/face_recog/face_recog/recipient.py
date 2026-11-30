import re

# Spellings speech-to-text produces for names; extend from the logged transcripts.
ALIASES = {'frederick': 'Frederik', 'beau': 'Bo'}


def mentioned_names(text: str, known: list[str]) -> set[str]:
    """Return the known people mentioned as whole words in text."""
    names = {name.lower(): name for name in known}
    names.update({alias: name for alias, name in ALIASES.items() if name in known})
    return {names[word] for word in re.findall(r'\w+', text.lower()) if word in names}
