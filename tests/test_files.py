from flower_tools import safe_filename


def test_safe_filename_normalizes_for_cross_platform_use():
    assert safe_filename('  My: Album / Name.  ') == "my_ album _ name"
    assert safe_filename("Mixed Case", casefold=False) == "Mixed Case"
