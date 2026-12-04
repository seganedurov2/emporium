"""Portrait asset manifest — port of ``src/portraitAssets.ts``.

Counts are declared per region folder and sex. The pickers use the *global*
random source (mirroring ``Math.random``), independent of any seeded week RNG,
exactly as in TS — so candidate ``image``/``model3d`` are not seed-deterministic.
"""

from __future__ import annotations

import random as _random
from typing import Literal

PortraitSex = Literal["men", "women", "trans"]

PORTRAIT_COUNTS: dict[str, dict[PortraitSex, int]] = {
    "01_north_america_central_caribbean": {"men": 46, "trans": 47, "women": 77},
    "02_south_america": {"men": 35, "trans": 41, "women": 57},
    "03_western_europe_nordics": {"men": 36, "trans": 30, "women": 77},
    "04_eastern_europe_balkans_european_russia": {"men": 36, "trans": 37, "women": 67},
    "05_middle_east_caucasus": {"men": 29, "trans": 36, "women": 72},
    "06_north_africa_sahara_horn": {"men": 36, "trans": 41, "women": 67},
    "07_west_africa": {"men": 30, "trans": 29, "women": 63},
    "08_central_africa": {"men": 35, "trans": 34, "women": 52},
    "09_east_south_africa": {"men": 31, "trans": 41, "women": 54},
    "10_central_asia_siberia": {"men": 35, "trans": 31, "women": 58},
    "11_east_asia": {"men": 33, "trans": 31, "women": 52},
    "12_south_asia": {"men": 34, "trans": 35, "women": 53},
    "13_southeast_asia": {"men": 34, "trans": 32, "women": 49},
    "14_australia_oceania": {"men": 35, "trans": 36, "women": 50},
    "15_roma": {"men": 19, "trans": 22, "women": 31},
    "16_jewish_diaspora": {"men": 21, "trans": 20, "women": 36},
    "17_kurdish": {"men": 17, "trans": 20, "women": 46},
    "18_assyrian": {"men": 21, "trans": 21, "women": 39},
    "19_native_american": {"men": 21, "trans": 24, "women": 40},
    "20_maya": {"men": 20, "trans": 19, "women": 40},
    "21_andean": {"men": 22, "trans": 23, "women": 39},
    "99_CEO": {"men": 18, "trans": 18, "women": 18},
}

DEFAULT_PORTRAIT_FOLDER = "03_western_europe_nordics"

CEO_PORTRAIT_INDEX_COUNT = 9

CEO_SUFFIXES: dict[PortraitSex, list[str]] = {
    "men": ["mo", "my"],
    "women": ["fo", "fy"],
    "trans": ["ftm", "mtf"],
}

PORTRAIT_3D_DIR = "portraits3d"

PORTRAIT_3D_COUNTS: dict[str, dict[PortraitSex, int]] = {
    "01_north_america_central_caribbean": {"men": 3, "trans": 3, "women": 3},
    "02_south_america": {"men": 3, "trans": 3, "women": 3},
    "03_western_europe_nordics": {"men": 3, "trans": 3, "women": 3},
    "04_eastern_europe_balkans_european_russia": {"men": 3, "trans": 3, "women": 3},
    "05_middle_east_caucasus": {"men": 3, "trans": 3, "women": 3},
    "06_north_africa_sahara_horn": {"men": 3, "trans": 3, "women": 3},
    "07_west_africa": {"men": 3, "trans": 3, "women": 3},
    "08_central_africa": {"men": 3, "trans": 3, "women": 3},
    "09_east_south_africa": {"men": 3, "trans": 3, "women": 3},
    "10_central_asia_siberia": {"men": 3, "trans": 3, "women": 3},
    "11_east_asia": {"men": 3, "trans": 3, "women": 3},
    "12_south_asia": {"men": 3, "trans": 3, "women": 3},
    "13_southeast_asia": {"men": 3, "trans": 3, "women": 3},
    "14_australia_oceania": {"men": 3, "trans": 3, "women": 3},
    "15_roma": {"men": 3, "trans": 3, "women": 3},
    "16_jewish_diaspora": {"men": 3, "trans": 3, "women": 3},
    "17_kurdish": {"men": 0, "trans": 0, "women": 0},
    "18_assyrian": {"men": 0, "trans": 0, "women": 0},
    "19_native_american": {"men": 0, "trans": 0, "women": 0},
    "20_maya": {"men": 0, "trans": 0, "women": 0},
    "21_andean": {"men": 0, "trans": 0, "women": 0},
    "99_CEO": {"men": 0, "trans": 0, "women": 0},
}


def portrait_file_count(folder: str, sex: PortraitSex) -> int:
    return PORTRAIT_COUNTS.get(folder, {}).get(sex, 0)


def pick_portrait_file_number(folder: str, sex: PortraitSex) -> int:
    count = portrait_file_count(folder, sex)
    if count <= 0:
        return 1
    return int(_random.random() * count) + 1


def portrait_model_count(folder: str, sex: PortraitSex) -> int:
    return PORTRAIT_3D_COUNTS.get(folder, {}).get(sex, 0)


def has_portrait_model(folder: str, sex: PortraitSex) -> bool:
    return portrait_model_count(folder, sex) > 0


def pick_portrait_model_number(folder: str, sex: PortraitSex) -> int:
    count = portrait_model_count(folder, sex)
    if count <= 0:
        return 0
    return int(_random.random() * count) + 1


def portrait_model_file_name(region_code: str, sex: PortraitSex, file_num: int) -> str | None:
    if file_num <= 0:
        return None
    gender_code = "w" if sex == "women" else "m" if sex == "men" else "t"
    return f"portrait{region_code}{gender_code}_{file_num:03d}.glb"


def pick_portrait_model_path(folder: str, region_code: str, sex: PortraitSex) -> str | None:
    file_num = pick_portrait_model_number(folder, sex)
    file_name = portrait_model_file_name(region_code, sex, file_num)
    if not file_name:
        return None
    return f"/{PORTRAIT_3D_DIR}/{folder}/{sex}/{file_name}"


def pick_ceo_portrait_name(sex: PortraitSex) -> str:
    suffixes = CEO_SUFFIXES[sex]
    index = int(_random.random() * CEO_PORTRAIT_INDEX_COUNT) + 1
    suffix = suffixes[int(_random.random() * len(suffixes))]
    return f"{index}{suffix}"


def ceo_portrait_file_names(sex: PortraitSex) -> list[str]:
    suffixes = CEO_SUFFIXES[sex]
    names: list[str] = []
    for index in range(1, CEO_PORTRAIT_INDEX_COUNT + 1):
        for suffix in suffixes:
            names.append(f"{index}{suffix}")
    return names


def has_portrait_folder(folder: str) -> bool:
    return folder in PORTRAIT_COUNTS


def pick_ceo_model_path(sex: PortraitSex) -> str | None:
    if portrait_model_count("99_CEO", sex) <= 0:
        return None
    return f"/{PORTRAIT_3D_DIR}/99_CEO/{sex}/{pick_ceo_portrait_name(sex)}.glb"