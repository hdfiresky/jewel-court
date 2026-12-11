"""Write the sixteen cast specs: four houses x four classes.

    python tools/skyrim/make_cast.py

Each spec is built by tools/skyrim/build_actor.py inside Blender.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
CAST = HERE / "cast"
CAST.mkdir(exist_ok=True)

BODY = [
    {"name": "body", "nif": "meshes/actors/character/character assets/femalebody_1.nif"},
    {"name": "hands", "nif": "meshes/actors/character/character assets/femalehands_1.nif"},
    {"name": "feet", "nif": "meshes/actors/character/character assets/femalefeet_1.nif"},
    {"name": "head", "nif": "meshes/actors/character/character assets/femalehead.nif"},
    {"name": "eyes", "nif": "meshes/OCR_npcasset/eye/eyesfemale.nif"},
    {"name": "brows", "nif": "meshes/OCR_npcasset/brows/femalebrows.nif"},
    {"name": "mouth", "nif": "meshes/OCR_npcasset/mouth/mouthhumanf.nif"},
]

HAIR = {
    "911": "meshes/KS Hairdo's/911.nif",
    "acid": "meshes/KS Hairdo's/Acid.nif",
    "acerola": "meshes/KS Hairdo's/Acerola.nif",
    "braid": "meshes/KS Hairdo's/AbracadabraBraid.nif",
}

IMPERIAL = "meshes/armor/imperial"
STORM = "meshes/armor/stormcloaks"
ELF = "meshes/armor/elven"
ORC = "meshes/armor/orcish"

CLIPS = {
    "sword": [
        {"name": "idle", "hkx": "meshes/actors/character/animations/1hm_idle.hkx",
         "loop": True},
        {"name": "walk", "hkx": "meshes/actors/character/animations/1hm_walkforward.hkx",
         "loop": True},
        {"name": "run", "hkx": "meshes/actors/character/animations/1hm_runforward.hkx",
         "loop": True},
        {"name": "attack", "hkx": "meshes/actors/character/animations/1hm_attackright.hkx"},
        {"name": "death", "hkx": "meshes/actors/character/animations/deathanimationa.hkx"},
        {"name": "cheer", "hkx": "meshes/actors/character/animations/idlesalute.hkx"},
    ],
    "archer": [
        {"name": "idle", "hkx": "meshes/actors/character/animations/bow_idleheld.hkx",
         "loop": True},
        {"name": "walk", "hkx": "meshes/actors/character/animations/bow_walkforward.hkx",
         "loop": True},
        {"name": "run", "hkx": "meshes/actors/character/animations/bow_runforward.hkx",
         "loop": True},
        {"name": "attack", "hkx": "meshes/actors/character/animations/bow_release.hkx"},
        {"name": "death", "hkx": "meshes/actors/character/animations/deathanimationa.hkx"},
        {"name": "cheer", "hkx": "meshes/actors/character/animations/spectatorcheer.hkx"},
    ],
    "mage": [
        {"name": "idle", "hkx": "meshes/actors/character/animations/female/mt_idle.hkx",
         "loop": True},
        {"name": "walk", "hkx": "meshes/actors/character/animations/mag_walkforward.hkx",
         "loop": True},
        {"name": "run", "hkx": "meshes/actors/character/animations/mag_runforward.hkx",
         "loop": True},
        {"name": "attack", "hkx": "meshes/actors/character/animations/mrh_release.hkx"},
        {"name": "death", "hkx": "meshes/actors/character/animations/deathanimationa.hkx"},
        {"name": "cheer", "hkx": "meshes/actors/character/animations/idlemagic_01.hkx"},
    ],
    "heavy": [
        {"name": "idle", "hkx": "meshes/actors/character/animations/2hm_idle.hkx",
         "loop": True},
        {"name": "walk", "hkx": "meshes/actors/character/animations/2hm_walkforward.hkx",
         "loop": True},
        {"name": "run", "hkx": "meshes/actors/character/animations/2hm_runforward.hkx",
         "loop": True},
        {"name": "attack",
         "hkx": "meshes/actors/character/animations/2hm_attackpowerforward.hkx"},
        {"name": "death", "hkx": "meshes/actors/character/animations/deathanimationa.hkx"},
        {"name": "cheer", "hkx": "meshes/actors/character/animations/spectatorcheer.hkx"},
    ],
}

# Every armed fighter also carries a seventh clip: the vanilla ground pickup, so a
# fighter can stoop, take the weapon laid at its feet, and rise with it.
TAKE = {
    "name": "take",
    "hkx": "meshes/actors/character/animations/idlepickup_ground.hkx",
}

TINT = {
    "imperial": [1.0, 0.93, 0.86],
    "stormcloak": [1.0, 0.98, 0.94],
    "thalmor": [1.0, 0.95, 0.76],
    "orc": [0.60, 0.86, 0.56],
}

FACTIONS = {
    "red": {
        "house": "imperial",
        "sets": {
            "sword": {
                "parts": [f"{IMPERIAL}/f/cuirassheavy_1.nif",
                          f"{IMPERIAL}/f/bootsheavy_1.nif",
                          f"{IMPERIAL}/f/gauntletsheavy_1.nif",
                          f"{IMPERIAL}/f/helmet.nif"],
                "weapons": [
                    {"nif": "meshes/weapons/imperial/imperialsword.nif", "bone": "WEAPON"},
                    {"nif": f"{IMPERIAL}/imperialshield.nif", "bone": "SHIELD",
                     "rotate_deg": [0, 0, -90]},
                ],
            },
            "archer": {
                "parts": [f"{IMPERIAL}/f/cuirasslight_1.nif",
                          f"{IMPERIAL}/f/bootslight_1.nif",
                          f"{IMPERIAL}/f/gauntletslight_1.nif",
                          f"{IMPERIAL}/f/helmetlight.nif"],
                "weapons": [{"nif": "meshes/weapons/steel/steelbow.nif", "bone": "WEAPON"}],
            },
            "mage": {
                "parts": ["meshes/clothes/magejourneyman/magejourneymanrobesf_1.nif",
                          f"{IMPERIAL}/f/bootslight_1.nif",
                          f"{IMPERIAL}/f/gauntletslight_1.nif"],
                "weapons": [],
                "hair": "acid",
            },
            "heavy": {
                "parts": [f"{IMPERIAL}/f/cuirassmedium_1.nif",
                          f"{IMPERIAL}/f/bootsheavy_1.nif",
                          f"{IMPERIAL}/f/gauntletsheavy_1.nif",
                          f"{IMPERIAL}/helmetfullface_1.nif"],
                "weapons": [
                    {"nif": "meshes/weapons/steel/steelwarhammer.nif", "bone": "WEAPON"}],
            },
        },
    },
    "blue": {
        "house": "stormcloak",
        "sets": {
            "sword": {
                "parts": [f"{STORM}/cuirassfsleeves_1.nif",
                          f"{STORM}/bootsm_1.nif",
                          f"{STORM}/glovesf_1.nif",
                          f"{STORM}/helmetf_1.nif"],
                "weapons": [
                    {"nif": "meshes/weapons/steel/steelsword.nif", "bone": "WEAPON"},
                    {"nif": f"{STORM}/shield3rd.nif", "bone": "SHIELD",
                     "rotate_deg": [0, 0, -90]},
                ],
            },
            "archer": {
                "parts": [f"{STORM}/cuirassf_1.nif",
                          f"{STORM}/bootsm_1.nif",
                          f"{STORM}/glovesf_1.nif"],
                "weapons": [{"nif": "meshes/weapons/iron/ironbow.nif", "bone": "WEAPON"}],
                "hair": "braid",
            },
            "mage": {
                "parts": ["meshes/clothes/necromancer/necromancerrobes_f_1.nif",
                          f"{STORM}/bootsm_1.nif",
                          f"{STORM}/glovesf_1.nif"],
                "weapons": [],
                "hair": "acerola",
            },
            "heavy": {
                "parts": [f"{STORM}/cuirasssleeved_1.nif",
                          f"{STORM}/bootsm_1.nif",
                          f"{STORM}/glovesf_1.nif",
                          f"{STORM}/helmetf_1.nif"],
                "weapons": [
                    {"nif": "meshes/weapons/steel/steelbattleaxe.nif", "bone": "WEAPON"}],
            },
        },
    },
    "yellow": {
        "house": "thalmor",
        "sets": {
            "sword": {
                "parts": [f"{ELF}/f/cuirass_1.nif", f"{ELF}/f/boots_1.nif",
                          f"{ELF}/f/gauntlets_1.nif", f"{ELF}/f/helmet_1.nif"],
                "weapons": [
                    {"nif": "meshes/weapons/elven/elvensword.nif", "bone": "WEAPON"},
                    {"nif": f"{ELF}/elvenshield.nif", "bone": "SHIELD",
                     "rotate_deg": [0, 0, -90]},
                ],
            },
            "archer": {
                "parts": [f"{ELF}/f/cuirasslight_1.nif", f"{ELF}/f/boots_1.nif",
                          f"{ELF}/f/gauntlets_1.nif",
                          "meshes/clothes/thalmor/thalmorhoodf_1.nif"],
                "weapons": [
                    {"nif": "meshes/weapons/elven/elvenbowskinned.nif", "bone": "WEAPON"}],
            },
            "mage": {
                "parts": ["meshes/clothes/thalmor/thalmorrobesf_1.nif",
                          "meshes/clothes/thalmor/thalmorhoodf_1.nif",
                          "meshes/clothes/thalmor/thalmorbootsf.nif",
                          "meshes/clothes/thalmor/thalmorglovesf_1.nif"],
                "weapons": [],
            },
            "heavy": {
                "parts": [f"{ELF}/f/cuirass_1.nif", f"{ELF}/f/boots_1.nif",
                          f"{ELF}/f/gauntlets_1.nif", f"{ELF}/f/helmet_1.nif"],
                "weapons": [
                    {"nif": "meshes/weapons/elven/elvenwarhammer.nif", "bone": "WEAPON"}],
            },
        },
    },
    "green": {
        "house": "orc",
        "sets": {
            "sword": {
                "parts": [f"{ORC}/cuirassf_1.nif", f"{ORC}/bootsf_1.nif",
                          f"{ORC}/gauntletsf_1.nif", f"{ORC}/helmetf.nif"],
                "weapons": [
                    {"nif": "meshes/weapons/orcish/orcishsword.nif", "bone": "WEAPON"},
                    {"nif": f"{ORC}/orcishshield.nif", "bone": "SHIELD",
                     "rotate_deg": [0, 0, -90]},
                ],
            },
            "archer": {
                "parts": [f"{ORC}/cuirassf_1.nif", f"{ORC}/bootsf_1.nif",
                          f"{ORC}/gauntletsf_1.nif"],
                "weapons": [{"nif": "meshes/weapons/orcish/orcishbow.nif", "bone": "WEAPON"}],
                "hair": "braid",
            },
            "mage": {
                "parts": ["meshes/clothes/warlock/warlockrobes_f_1.nif",
                          f"{ORC}/bootsf_1.nif", f"{ORC}/gauntletsf_1.nif",
                          f"{ORC}/helmetf.nif"],
                "weapons": [],
            },
            "heavy": {
                "parts": [f"{ORC}/cuirassf_1.nif", f"{ORC}/bootsf_1.nif",
                          f"{ORC}/gauntletsf_1.nif", f"{ORC}/helmetf.nif"],
                "weapons": [
                    {"nif": "meshes/weapons/orcish/orcishwarhammer.nif", "bone": "WEAPON"}],
            },
        },
    },
}


def write(house, cls, data):
    name = f"{house}_{cls}"
    parts = list(BODY)
    for rel in data["parts"]:
        parts.append({"name": Path(rel).stem, "nif": rel})
    if data.get("hair"):
        parts.append({"name": "hair", "nif": HAIR[data["hair"]]})
    spec = {
        "name": name,
        "faction": house,
        "class": cls,
        "skin_tint": TINT[FACTIONS[house]["house"]],
        "texture_size": 256,
        "parts": parts,
        "weapons": data.get("weapons", []),
        "clips": CLIPS[cls] + ([TAKE] if data.get("weapons") else []),
        "render": {"res": [420, 620], "view": 315, "poster": True},
    }
    path = CAST / f"{name}.json"
    path.write_text(json.dumps(spec, indent=2), encoding="utf-8")
    print("wrote", path.name)


def main():
    for house, data in FACTIONS.items():
        for cls, entry in data["sets"].items():
            write(house, cls, entry)


if __name__ == "__main__":
    main()
