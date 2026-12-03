from tests.helpers import exact_contains, txt_contains


def test_exact_comparison_preserves_arabic_character_differences():
    assert not exact_contains("إدارة", "ادارة")
    assert txt_contains("إدارة", "ادارة")


def test_exact_comparison_preserves_whitespace():
    assert not exact_contains("خطة  المشروع", "خطة المشروع")
    assert txt_contains("خطة  المشروع", "خطة المشروع")
