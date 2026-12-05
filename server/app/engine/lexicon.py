"""Small language resources used by the statistical and structure modules."""

# Discourse markers that are over-represented in machine-generated prose.
# Their density is one statistical feature among many, never a verdict on its own.
MARKERS = {
    "en": [
        "furthermore",
        "moreover",
        "additionally",
        "in conclusion",
        "overall",
        "it is important to note",
        "it's important to note",
        "it is worth noting",
        "in summary",
        "ultimately",
        "notably",
        "delve",
        "plays a crucial role",
        "plays a vital role",
        "in today's",
        "a testament to",
        "navigating",
        "landscape",
        "multifaceted",
        "fostering",
        "pivotal",
        "seamless",
    ],
    "ar": [
        "بالإضافة إلى ذلك",
        "علاوة على ذلك",
        "في الختام",
        "ختاما",
        "ختامًا",
        "من الجدير بالذكر",
        "تجدر الإشارة",
        "من المهم",
        "يلعب دورا",
        "يلعب دورًا",
        "دورا حيويا",
        "دورًا حيويًا",
        "دورا محوريا",
        "دورًا محوريًا",
        "في عالمنا",
        "في ظل",
        "بشكل عام",
        "على سبيل المثال",
        "مما يساهم",
        "مما يسهم",
        "لا شك أن",
        "في نهاية المطاف",
        "بشكل كبير",
        "بشكل فعال",
    ],
}

FUNCTION_WORDS = {
    "en": set(
        "the of and to a in is that it for on with as was be by this are or at from "
        "an but not have has had which they you we he she his her their its were".split()
    ),
    "ar": set(
        "في من على إلى الى عن مع أن ان إن هذا هذه ذلك التي الذي هو هي كان كانت "
        "لا ما قد كل بين حتى أو او ثم لم لن بعد قبل عند".split()
    ),
}
