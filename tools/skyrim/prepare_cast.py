"""Extract the cast's NIFs, animations and textures into the local workspace."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from skyrim_toolkit.bsa import ArchiveSet
from skyrim_toolkit.textures import TextureResolver

ASSETS = HERE / "assets"

NIFS = [
    "meshes/actors/character/character assets/skeleton.nif",
    "meshes/actors/character/character assets/femalebody_1.nif",
    "meshes/actors/character/character assets/femalehands_1.nif",
    "meshes/actors/character/character assets/femalefeet_1.nif",
    "meshes/actors/character/character assets/femalehead.nif",
    "meshes/OCR_npcasset/eye/eyesfemale.nif",
    "meshes/OCR_npcasset/brows/femalebrows.nif",
    "meshes/OCR_npcasset/mouth/mouthhumanf.nif",
    "meshes/KS Hairdo's/911.nif",
    "meshes/KS Hairdo's/Acid.nif",
    "meshes/KS Hairdo's/Acerola.nif",
    "meshes/KS Hairdo's/AbracadabraBraid.nif",
    # imperial
    "meshes/armor/imperial/f/cuirassheavy_1.nif",
    "meshes/armor/imperial/f/cuirassmedium_1.nif",
    "meshes/armor/imperial/f/cuirasslight_1.nif",
    "meshes/armor/imperial/f/bootsheavy_1.nif",
    "meshes/armor/imperial/f/gauntletsheavy_1.nif",
    "meshes/armor/imperial/f/gauntletslight_1.nif",
    "meshes/armor/imperial/f/bootslight_1.nif",
    "meshes/armor/imperial/f/helmet.nif",
    "meshes/armor/imperial/f/helmetlight.nif",
    "meshes/armor/imperial/helmetfullface_1.nif",
    "meshes/armor/imperial/imperialshield.nif",
    "meshes/armor/imperial/imperialshieldtrooper.nif",
    # stormcloak
    "meshes/armor/stormcloaks/cuirassf_1.nif",
    "meshes/armor/stormcloaks/cuirassfsleeves_1.nif",
    "meshes/armor/stormcloaks/cuirasssleeved_1.nif",
    "meshes/armor/stormcloaks/helmetf_1.nif",
    "meshes/armor/stormcloaks/glovesf_1.nif",
    "meshes/armor/stormcloaks/bootsm_1.nif",
    "meshes/armor/stormcloaks/shield.nif",
    # orcish
    "meshes/armor/orcish/cuirassf_1.nif",
    "meshes/armor/orcish/bootsf_1.nif",
    "meshes/armor/orcish/gauntletsf_1.nif",
    "meshes/armor/orcish/helmetf.nif",
    "meshes/armor/orcish/orcishshield.nif",
    # elven / thalmor
    "meshes/armor/elven/f/cuirass_1.nif",
    "meshes/armor/elven/f/boots_1.nif",
    "meshes/armor/elven/f/gauntlets_1.nif",
    "meshes/armor/elven/f/helmet_1.nif",
    "meshes/armor/elven/elvenshield.nif",
    "meshes/clothes/thalmor/thalmorrobesf_1.nif",
    "meshes/clothes/thalmor/thalmorhoodf_1.nif",
    "meshes/clothes/thalmor/thalmorbootsf.nif",
    "meshes/clothes/thalmor/thalmorglovesf_1.nif",
    "meshes/clothes/magejourneyman/magejourneymanrobesf_1.nif",
    "meshes/clothes/necromancer/necromancerrobes_f_1.nif",
    "meshes/clothes/warlock/warlockrobes_f_1.nif",
    "meshes/armor/steel/f/cuirass_1.nif",
    # weapons
    "meshes/weapons/imperial/imperialsword.nif",
    "meshes/weapons/steel/steelsword.nif",
    "meshes/weapons/steel/steelwarhammer.nif",
    "meshes/weapons/steel/steelbattleaxe.nif",
    "meshes/weapons/steel/steelbow.nif",
    "meshes/weapons/steel/steelarrow.nif",
    "meshes/weapons/orcish/orcishwarhammer.nif",
    "meshes/weapons/orcish/orcishbattleaxe.nif",
    "meshes/weapons/orcish/orcishsword.nif",
    "meshes/weapons/orcish/orcishbow.nif",
    "meshes/weapons/elven/elvenwarhammer.nif",
    "meshes/weapons/elven/elvenbattleaxe.nif",
    "meshes/weapons/elven/elvensword.nif",
    "meshes/weapons/elven/elvenbow.nif",
    "meshes/weapons/iron/ironwarhammer.nif",
    # staves for mages
    "meshes/weapons/staff/staff01.nif",
    "meshes/weapons/staff/staff04.nif",
]

ANIMS = [
    "meshes/actors/character/character assets/skeleton.hkx",
    "meshes/actors/character/animations/female/mt_idle.hkx",
    "meshes/actors/character/animations/female/mt_walkforward.hkx",
    "meshes/actors/character/animations/female/mt_runforward.hkx",
    "meshes/actors/character/animations/mt_idle.hkx",
    "meshes/actors/character/animations/1hm_idle.hkx",
    "meshes/actors/character/animations/1hm_walkforward.hkx",
    "meshes/actors/character/animations/1hm_runforward.hkx",
    "meshes/actors/character/animations/1hm_attackright.hkx",
    "meshes/actors/character/animations/1hm_attackleft.hkx",
    "meshes/actors/character/animations/2hm_idle.hkx",
    "meshes/actors/character/animations/2hm_walkforward.hkx",
    "meshes/actors/character/animations/2hm_runforward.hkx",
    "meshes/actors/character/animations/2hm_attackright.hkx",
    "meshes/actors/character/animations/2hm_attackpowerforward.hkx",
    "meshes/actors/character/animations/bow_idleheld.hkx",
    "meshes/actors/character/animations/bow_walkforward.hkx",
    "meshes/actors/character/animations/bow_runforward.hkx",
    "meshes/actors/character/animations/bow_drawlight.hkx",
    "meshes/actors/character/animations/bow_release.hkx",
    "meshes/actors/character/animations/mag_walkforward.hkx",
    "meshes/actors/character/animations/mag_runforward.hkx",
    "meshes/actors/character/animations/mrh_precharge.hkx",
    "meshes/actors/character/animations/mrh_chargeloop.hkx",
    "meshes/actors/character/animations/mrh_release.hkx",
    "meshes/actors/character/animations/staff_idle.hkx",
    "meshes/actors/character/animations/deathanimationa.hkx",
    "meshes/actors/character/animations/spectatorcheer.hkx",
    "meshes/actors/character/animations/idlesalute.hkx",
    "meshes/actors/character/animations/idlemagic_01.hkx",
    "meshes/actors/character/animations/idlelaugh.hkx",
    "meshes/actors/character/animations/1hm_blockidle.hkx",
    "meshes/actors/character/animations/mt_sprintforwardsword.hkx",
    "meshes/actors/character/animations/mt_idle_a_arms_crossed.hkx",
    "meshes/actors/character/animations/npc_applaud2.hkx",
]


def main():
    archives = ArchiveSet(max_bytes=1500 * 1024 * 1024, verbose=False)
    resolver = TextureResolver(archives, ASSETS, verbose=False)
    missing = []
    for group, items in (("nif", NIFS), ("anim", ANIMS)):
        for rel in items:
            target = ASSETS / rel
            if not target.exists():
                got = archives.extract(rel, ASSETS)
                if got is None:
                    missing.append(rel)
                    continue
            if group == "nif":
                found, miss = resolver.ensure_for_nif(target)
                missing.extend(miss)
    print("MISSING", len(missing))
    for rel in missing[:40]:
        print("  ", rel)
    print("DONE", len(list(ASSETS.rglob("*"))))


if __name__ == "__main__":
    main()
