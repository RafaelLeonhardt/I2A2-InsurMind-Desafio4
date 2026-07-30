import zipfile
from pathlib import Path

from src.data.ingest import ingest_zip
from src.data.store import DuckDBStore


def _make_zip(tmp_path: Path) -> Path:
    csv_path = tmp_path / "notas_fiscais_cabecalho.csv"
    csv_path.write_text("id,valor\n1,100.0\n2,200.0\n")
    zip_path = tmp_path / "dados.zip"
    with zipfile.ZipFile(zip_path, "w") as zf:
        zf.write(csv_path, arcname=csv_path.name)
    return zip_path


def test_ingest_zip_registers_table(tmp_path):
    zip_path = _make_zip(tmp_path)
    store = DuckDBStore(db_path=tmp_path / "warehouse.duckdb")

    loaded = ingest_zip(zip_path, store, dest_dir=tmp_path / "raw")

    assert loaded == {"notas_fiscais_cabecalho": "notas_fiscais_cabecalho.csv"}
    assert "notas_fiscais_cabecalho" in store.list_tables()
    df = store.query("SELECT SUM(valor) AS total FROM notas_fiscais_cabecalho")
    assert df["total"][0] == 300.0
