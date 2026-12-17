"""Headless self-test to check that the packaged executable works."""
import json
import tempfile
from pathlib import Path

import cv2
from openpyxl import load_workbook

from . import correction, generator, internals, reports, template
from .resources import license_text


def run():
    license_value = license_text()
    assert "MIT License" in license_value and "Rubén Olveira-Araujo" in license_value
    with tempfile.TemporaryDirectory(prefix="correctest_") as folder:
        base = Path(folder)
        pdf = base / "plantilla_A1.pdf"
        generator.generate_template(pdf, "A", 1, None, 12)
        loaded = template.load(pdf)
        assert len(loaded.questions) == 12

        scans = base / "escaneos"
        scans.mkdir()
        image = loaded.image.copy()
        for rows in loaded.questions:
            x0, y0, x1, y1 = rows[0][0]
            cv2.rectangle(image, (int(x0 + 1), int(y0 + 1)), (int(x1 - 1), int(y1 - 1)), 20, -1)
        cv2.imwrite(str(scans / "prueba.png"), image)

        config_path = base / "examen.toml"
        config_path.write_text(
            f"plantillas = [{json.dumps(str(pdf), ensure_ascii=False)}]\n"
            'opciones = "ABCD"\nacierto = 1.0\nfallo = -0.3333333333\nblanco = 0.0\n'
            f'nota_sobre = 10.0\n\n[claves]\nA1 = "{"A" * 12}"\n',
            encoding="utf-8")
        output = base / "resultados"
        summary = correction.grade(config_path, scans, output)
        assert summary["hojas_leidas"] == 1 and summary["corregidas"] == 1, summary
        workbook = load_workbook(output / reports.MASTER_WORKBOOK_NAME)
        assert {"Resumen", "Alumnos", "Respuestas", "Análisis de ítems", "Incidencias"} <= \
            set(workbook.sheetnames)
        assert not any((output / name).exists() for name in (
            "datos.json", "resumen.json", "correccion.toml", "correcciones.csv", "control",
            "resumen.xlsx", "notas.csv", "alumnos.csv", "respuestas.csv", "items.csv",
            "errores.csv"))
        internal = output / internals.FOLDER
        assert (internal / internals.DATA).is_file()
        assert (internal / internals.SUMMARY).is_file()
        assert (internal / internals.CONFIG).is_file()
        assert list((internal / internals.CONTROL).glob("*.png"))
        workbooks = list((output / "examenes" / "bloque_1").glob("*.xlsx"))
        assert workbooks
        individual = load_workbook(workbooks[0])
        assert "Imagen corregida" in individual.sheetnames
        assert len(individual["Imagen corregida"]._images) == 1
        return {"ok": True, "hojas_leidas": summary["hojas_leidas"],
                "corregidas": summary["corregidas"]}
