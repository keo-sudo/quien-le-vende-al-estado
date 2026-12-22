from etl.descargar import meses


def test_meses_cruza_el_anio():
    assert list(meses("2025-11", (2026, 2))) == [(2025, 11), (2025, 12), (2026, 1), (2026, 2)]


def test_un_solo_mes():
    assert list(meses("2026-05", (2026, 5))) == [(2026, 5)]


def test_rango_vacio():
    assert list(meses("2026-03", (2026, 2))) == []