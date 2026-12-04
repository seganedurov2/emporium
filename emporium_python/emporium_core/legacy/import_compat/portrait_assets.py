"""
Portrait asset manifest (headless).

Ports the deterministic 2D portrait selection from portraitAssets.ts. The 3D
model manifest (Tier C render layer) is stubbed to zero models so characters
never receive a model3d URL in the headless core, matching the plan's scope.
"""

from __future__ import annotations
import math
from typing import Optional

from emporium_core.rng import RandomFn, default_random

PortraitSex = str  # Literal['men', 'women', 'trans']

PORTRAIT_COUNTS: dict[str, dict[str, int]] = {
    '01_north_america_central_caribbean': {'men': 46, 'trans': 47, 'women': 77},
    '02_south_america': {'men': 35, 'trans': 41, 'women': 57},
    '03_western_europe_nordics': {'men': 36, 'trans': 30, 'women': 77},
    '04_eastern_europe_balkans_european_russia': {'men': 36, 'trans': 37, 'women': 67},
    '05_middle_east_caucasus': {'men': 29, 'trans': 36, 'women': 72},
    '06_north_africa_sahara_horn': {'men': 36, 'trans': 41, 'women': 67},
    '07_west_africa': {'men': 30, 'trans': 29, 'women': 63},
    '08_central_africa': {'men': 35, 'trans': 34, 'women': 52},
    '09_east_south_africa': {'men': 31, 'trans': 41, 'women': 54},
    '10_central_asia_siberia': {'men': 35, 'trans': 31, 'women': 58},
    '11_east_asia': {'men': 33, 'trans': 31, 'women': 52},
    '12_south_asia': {'men': 34, 'trans': 35, 'women': 53},
    '13_southeast_asia': {'men': 34, 'trans': 32, 'women': 49},
    '14_australia_oceania': {'men': 35, 'trans': 36, 'women': 50},
    '15_roma': {'men': 19, 'trans': 22, 'women': 31},
    '16_jewish_diaspora': {'men': 21, 'trans': 20, 'women': 36},
    '17_kurdish': {'men': 17, 'trans': 20, 'women': 46},
    '18_assyrian': {'men': 21, 'trans': 21, 'women': 39},
    '19_native_american': {'men': 21, 'trans': 24, 'women': 40},
    '20_maya': {'men': 20, 'trans': 19, 'women': 40},
    '21_andean': {'men': 22, 'trans': 23, 'women': 39},
    '99_CEO': {'men': 18, 'trans': 18, 'women': 18},
}

DEFAULT_PORTRAIT_FOLDER = '03_western_europe_nordics'

CEO_PORTRAIT_INDEX_COUNT = 9

CEO_SUFFIXES: dict[str, list[str]] = {
    'men': ['mo', 'my'],
    'women': ['fo', 'fy'],
    'trans': ['ftm', 'mtf'],
}

# 3D models: stubbed to zero (render layer, out of scope).
PORTRAIT_3D_COUNTS: dict[str, dict[str, int]] = {
    folder: {'men': 0, 'trans': 0, 'women': 0} for folder in PORTRAIT_COUNTS
}


def pick_ceo_portrait_name(sex: PortraitSex, random: RandomFn = None) -> str:
    if random is None:
        random = default_random
    suffixes = CEO_SUFFIXES[sex]
    index = math.floor(random() * CEO_PORTRAIT_INDEX_COUNT) + 1
    suffix = suffixes[math.floor(random() * len(suffixes))]
    return f'{index}{suffix}'


def ceo_portrait_file_names(sex: PortraitSex) -> list[str]:
    suffixes = CEO_SUFFIXES[sex]
    names: list[str] = []
    for index in range(1, CEO_PORTRAIT_INDEX_COUNT + 1):
        for suffix in suffixes:
            names.append(f'{index}{suffix}')
    return names


def has_portrait_folder(folder: str) -> bool:
    return folder in PORTRAIT_COUNTS


def portrait_file_count(folder: str, sex: PortraitSex) -> int:
    return PORTRAIT_COUNTS.get(folder, {}).get(sex, 0)


def pick_portrait_file_number(folder: str, sex: PortraitSex, random: RandomFn = None) -> int:
    if random is None:
        random = default_random
    count = portrait_file_count(folder, sex)
    if count <= 0:
        return 1
    return math.floor(random() * count) + 1


def portrait_model_count(folder: str, sex: PortraitSex) -> int:
    return PORTRAIT_3D_COUNTS.get(folder, {}).get(sex, 0)


def has_portrait_model(folder: str, sex: PortraitSex) -> bool:
    return portrait_model_count(folder, sex) > 0


def pick_portrait_model_number(folder: str, sex: PortraitSex, random: RandomFn = None) -> int:
    if random is None:
        random = default_random
    count = portrait_model_count(folder, sex)
    if count <= 0:
        return 0
    return math.floor(random() * count) + 1


def portrait_model_file_name(region_code: str, sex: PortraitSex, file_num: int) -> Optional[str]:
    if file_num <= 0:
        return None
    gender_code = 'w' if sex == 'women' else 'm' if sex == 'men' else 't'
    return f'portrait{region_code}{gender_code}_{str(file_num).zfill(3)}.glb'


def pick_portrait_model_path(
    folder: str, region_code: str, sex: PortraitSex, random: RandomFn = None
) -> Optional[str]:
    file_num = pick_portrait_model_number(folder, sex, random)
    file_name = portrait_model_file_name(region_code, sex, file_num)
    if not file_name:
        return None
    return f'/portraits3d/{folder}/{sex}/{file_name}'


def pick_ceo_model_path(sex: PortraitSex, random: RandomFn = None) -> Optional[str]:
    if portrait_model_count('99_CEO', sex) <= 0:
        return None
    return f'/portraits3d/99_CEO/{sex}/{pick_ceo_portrait_name(sex, random)}.glb'


__all__ = [
    'PortraitSex',
    'PORTRAIT_COUNTS',
    'DEFAULT_PORTRAIT_FOLDER',
    'CEO_PORTRAIT_INDEX_COUNT',
    'CEO_SUFFIXES',
    'PORTRAIT_3D_COUNTS',
    'pick_ceo_portrait_name',
    'ceo_portrait_file_names',
    'has_portrait_folder',
    'portrait_file_count',
    'pick_portrait_file_number',
    'portrait_model_count',
    'has_portrait_model',
    'pick_portrait_model_number',
    'portrait_model_file_name',
    'pick_portrait_model_path',
    'pick_ceo_model_path',
]