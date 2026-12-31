"""Draft activity leads from English achievement objectives, never from player unlocks."""

import re

# Match an explicit instruction and object, rather than a keyword anywhere in a story.
_COUNT = r"(?:(?:a|an|the|one|[\d,]+|your(?: first)?) )?"
_BUILD = r"(?:build|construct|place) " + _COUNT
_OBJECTIVES = {
    "fortify": _BUILD + r"(?:defensive walls?|fortifications?|barricades?|watchtowers?|turrets?|palisades?)",
    "delegate": r"assign " + _COUNT + r"(?:workers?|citizens?|colonists?|villagers?|settlers?) to .+",
    "automate": r"(?:automate (?:the )?(?:production|manufacturing|crafting|assembly|delivery)|"
                r"automatically (?:produce|manufacture|craft) .+)",
    "layout": _BUILD + r"(?:roads?|bridges?|railways?|railroads?|train stations?|factories|factory|power plants?)",
    "provision": r"(?:craft " + _COUNT + r"(?:items?|tools?|weapons?|potions?|bandages?|arrows?|ammunition)|"
                 r"(?:stockpile|store|produce) " + _COUNT + r"(?:units of )?(?:food|water|supplies|rations|grain|fuel))",
    "recover": r"(?:heal|treat) " + _COUNT + r"(?:wounded|injured|sick) .+|repair " + _COUNT + r"damaged .+",
}
_NEGATIVE = re.compile(r"\b(?:no|not|never|without|avoid|fail|cannot|skip|instead)\b|n['’]t\b")


def suggest(descriptions: tuple[str, ...]) -> dict[str, str]:
    """Keep the first example for each candidate, regardless of milestone count."""
    leads = {}
    for description in descriptions:
        text = description.strip().casefold()
        if not text or _NEGATIVE.search(text):
            continue
        for activity, pattern in _OBJECTIVES.items():
            if activity not in leads and re.match(r"(?:" + pattern + r")\b", text):
                leads[activity] = description
    return leads
