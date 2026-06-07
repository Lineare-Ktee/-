from datetime import date

from app.data.rhythm_mappings import (
    GROUP_LABELS,
    THEME_PROFILES,
    get_five_element_for_group,
    get_solar_term_profile,
    get_zhouyi_profile,
)


def test_rhythm_mappings_cover_core_training_groups() -> None:
    assert GROUP_LABELS["legs"] == "腿部"
    assert get_five_element_for_group("legs")["element"] == "wood"
    assert get_five_element_for_group("chest")["label"] == "金行"


def test_rhythm_mappings_return_expected_solar_term_profile() -> None:
    profile = get_solar_term_profile(date(2026, 6, 6))

    assert profile["term"] == "芒种"
    assert profile["guidance"] == "宜收心定节奏，先稳再进。"


def test_rhythm_mappings_support_twenty_four_solar_terms_boundaries() -> None:
    assert get_solar_term_profile(date(2026, 2, 4))["term"] == "立春"
    assert get_solar_term_profile(date(2026, 2, 19))["term"] == "雨水"
    assert get_solar_term_profile(date(2026, 3, 20))["term"] == "春分"
    assert get_solar_term_profile(date(2026, 5, 21))["term"] == "小满"
    assert get_solar_term_profile(date(2026, 8, 23))["term"] == "处暑"
    assert get_solar_term_profile(date(2026, 11, 22))["term"] == "小雪"


def test_rhythm_mappings_define_theme_profiles() -> None:
    profile = THEME_PROFILES["稳中轮换"]

    assert "yi_base" in profile
    assert "ji_base" in profile
    assert profile["tone"] == "balanced"


def test_rhythm_mappings_return_expected_zhouyi_profile() -> None:
    profile = get_zhouyi_profile("稳中轮换")

    assert profile["name"] == "复卦"
    assert profile["symbol"] == "地雷复"
    assert profile["guidance"] == "有节奏地回转调整，再图推进。"
