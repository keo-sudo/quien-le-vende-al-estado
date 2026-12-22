from fastapi.testclient import TestClient
import api.main as main

client = TestClient(main.app)


def test_salud():
    r = client.get("/salud")
    assert r.status_code == 200 and r.json() == {"ok": True}


def test_ranking_devuelve_filas(monkeypatch):
    monkeypatch.setattr(main, "consultar", lambda sql, params=None: [{"proveedor_id": "PE-RUC-20100000001", "monto_total": 100}])
    r = client.get("/ranking/proveedores?limit=5")
    assert r.status_code == 200
    assert r.json()[0]["monto_total"] == 100


def test_ranking_rechaza_limite_alto():
    assert client.get("/ranking/proveedores?limit=500").status_code == 422


def test_buscar_exige_3_caracteres():
    assert client.get("/proveedores/buscar?q=ab").status_code == 422


def test_buscar_es_seguro_contra_inyeccion(monkeypatch):
    capturado = {}
    def falso(sql, params=None):
        capturado["sql"], capturado["params"] = sql, params
        return []
    monkeypatch.setattr(main, "consultar", falso)
    texto = "x' or 1=1--"
    assert client.get("/proveedores/buscar", params={"q": texto}).status_code == 200
    assert "1=1" not in capturado["sql"]
    assert capturado["params"]["q"] == texto


def test_proveedor_inexistente_da_404(monkeypatch):
    monkeypatch.setattr(main, "consultar", lambda sql, params=None: [])
    assert client.get("/proveedores/99999999999").status_code == 404


def test_alertas_rechaza_nivel_invalido():
    assert client.get("/alertas?nivel=critico").status_code == 422