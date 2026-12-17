"""Command-line interface for CorrecTest."""
import argparse
import json
import shutil
import sys
from pathlib import Path

from . import correction, generator, i18n, internals, prepare, template
from .i18n import t

CONFIG_TEMPLATE = """{comment}
plantillas = [{templates}]
opciones = "ABCD"

acierto = 1.0
fallo = -0.3333333333   {fallo_comment}
blanco = 0.0
nota_sobre = 10.0

{keys_comment}
{keys}
"""


def _config_text(template_names, keys_section):
    return CONFIG_TEMPLATE.format(
        comment=t("# Configuración del examen"),
        templates=", ".join(json.dumps(name) for name in template_names),
        fallo_comment=t("# penalización por fallo; pon 0 si no penaliza"),
        keys_comment=t("# Respuestas correctas seguidas, una por pregunta. Usa - para anular una pregunta."),
        keys=keys_section,
    )


def create_project(pdf_paths, folder):
    folder = Path(folder)
    target = folder / "examen.toml"
    if target.exists():
        raise ValueError(t("{destino} ya existe; no lo sobrescribo.", destino=target))
    sheets = [(Path(pdf), template.load(pdf)) for pdf in pdf_paths]
    codes = [loaded.code for _path, loaded in sheets]
    if None in codes:
        raise ValueError(t("La plantilla no está preparada. Usa una hoja preparada o genera una nueva."))
    if len(set(codes)) < len(codes):
        raise ValueError(t("Con varias hojas, todas deben estar preparadas y ser distintas."))
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "escaneos").mkdir(exist_ok=True)
    names = []
    for path, loaded in sheets:
        names.append(f"hoja_{loaded.code}.pdf" if loaded.code else "hoja.pdf")
        if path.resolve() != (folder / names[-1]).resolve():
            shutil.copy(path, folder / names[-1])
    if None in codes:
        keys_section = f'clave = "{"?" * len(sheets[0][1].questions)}"'
    else:
        keys_section = "[claves]\n" + "\n".join(
            f'{loaded.code} = "{"?" * len(loaded.questions)}"' for _path, loaded in sheets)
    internals.atomic_write_text(target, _config_text(names, keys_section))
    print(t("Creado {destino}. Rellena las respuestas correctas y pon los escaneos en {carpeta}.",
            destino=target, carpeta=folder / "escaneos"))


class _ArgumentParser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)


def _detect_language(arguments):
    language = "es"
    for index, argument in enumerate(arguments):
        if argument == "--idioma" and index + 1 < len(arguments):
            language = arguments[index + 1]
        elif argument.startswith("--idioma="):
            language = argument.split("=", 1)[1]
    return language


def _idioma_option(parser, suppress=False):
    options = {"choices": ("es", "eu", "en"),
               "help": t("idioma de la hoja y de los mensajes (es, eu, en)")}
    if suppress:
        options["default"] = argparse.SUPPRESS
    else:
        options["default"] = "es"
    parser.add_argument("--idioma", **options)


def main(argv=None):
    arguments = list(sys.argv[1:] if argv is None else argv)
    requested = _detect_language(arguments)
    if requested in i18n.LANGUAGES:
        i18n.set_language(requested)
    parser = _ArgumentParser(prog="correctest", description=t("Corrige exámenes tipo test en papel."))
    _idioma_option(parser)
    sub = parser.add_subparsers(dest="order", required=True)
    prepare_parser = sub.add_parser("preparar", help=t("añade marcas de esquina y casillas de DNI a la hoja"))
    prepare_parser.add_argument("input")
    prepare_parser.add_argument("output")
    prepare_parser.add_argument("--modelo", help=t("solo si la hoja no lo pone en el encabezado"))
    prepare_parser.add_argument("--bloque", type=int)
    _idioma_option(prepare_parser, suppress=True)

    generate_parser = sub.add_parser("generar", help=t("genera una hoja de respuestas nueva en PDF"))
    generate_parser.add_argument("output")
    generate_parser.add_argument("--modelo", default="A", help=t("letra de modelo (A-F)"))
    generate_parser.add_argument("--bloque", type=int, help=t("bloque opcional (1-4)"))
    generate_parser.add_argument("--items", type=int, default=generator.DEFAULT_ITEMS,
                                 help=t("número de preguntas (1-50; por defecto 30)"))
    generate_parser.add_argument("--opciones", type=int, default=4, choices=range(2, 6),
                                 help=t("número de opciones de respuesta (2-5, además de la columna X)"))
    generate_parser.add_argument("--asignatura", help=t("nombre de la asignatura (opcional; se imprime en mayúsculas)"))
    generate_parser.add_argument("--convocatoria", help=t("fecha o convocatoria del examen (opcional)"))
    generate_parser.add_argument("--instrucciones", help=t("instrucciones separadas por saltos de línea"))
    generate_parser.add_argument("--logo", help=t("ruta a un logo PNG, JPG o JPEG (opcional; por defecto, el de la EHU)"))
    _idioma_option(generate_parser, suppress=True)

    init_parser = sub.add_parser("init", help=t("prepara la carpeta de un examen a partir de la hoja en PDF"))
    init_parser.add_argument("pdfs", nargs="+", help=t("una hoja preparada por modelo y bloque"))
    init_parser.add_argument("-o", "--carpeta", default=".")
    _idioma_option(init_parser, suppress=True)

    grade_parser = sub.add_parser("grade", aliases=["corregir"], help=t("corrige escaneos (imágenes o PDF)"))
    grade_parser.add_argument("input", help=t("carpeta o archivo"))
    grade_parser.add_argument("-c", "--config", default="examen.toml")
    grade_parser.add_argument("-o", "--salida", "--output", dest="output", default="resultados")
    _idioma_option(grade_parser, suppress=True)

    recalc_parser = sub.add_parser("recalcular", aliases=["notas"],
                                   help=t("calcula o actualiza notas de una corrección ya leída"))
    recalc_parser.add_argument("output", help=t("carpeta de resultados de una corrección anterior"))
    recalc_parser.add_argument("--clave", action="append", default=[], metavar="CODIGO=TEXTO",
                               help=t("respuestas correctas de un examen, p. ej. A1=ABCD...; repetible"))
    recalc_parser.add_argument("--acierto", type=float)
    recalc_parser.add_argument("--fallo", type=float)
    recalc_parser.add_argument("--blanco", type=float)
    recalc_parser.add_argument("--nota-sobre", dest="nota_sobre", type=float)
    recalc_parser.add_argument("--ponderacion", choices=("igual", "preguntas", "manual"),
                               help=t("ponderación de la nota final: igual (por defecto), preguntas o manual"))
    recalc_parser.add_argument("--peso", action="append", default=[], metavar="CODIGO=VALOR",
                               help=t("peso personalizado de un examen, p. ej. A1=2; repetible (implica manual)"))
    _idioma_option(recalc_parser, suppress=True)

    try:
        args = parser.parse_args(arguments)
        i18n.set_language(getattr(args, "idioma", requested))
        order = args.order
        if order == "preparar":
            code = prepare.prepare(args.input, args.output, args.modelo, args.bloque)
            print(t("Creado {salida} (modelo {modelo}, bloque {bloque}). Imprime esta versión.",
                    salida=args.output, modelo=code[0], bloque=code[1:]))
            return 0
        if order == "generar":
            layout = generator.generate_template(
                args.output, args.modelo, args.bloque, args.instrucciones, args.items,
                args.opciones, subject=args.asignatura, session=args.convocatoria, logo=args.logo)
            block = layout["bloque"] if layout["bloque"] is not None else t("sin bloque")
            print(t("Creado {ruta} (modelo {modelo}, bloque {bloque}, {items} ítems, "
                    "opciones {opciones}).", ruta=args.output, modelo=layout["modelo"],
                    bloque=block, items=layout["items"], opciones=layout["opciones"]))
            return 0
        if order == "init":
            create_project(args.pdfs, args.carpeta)
            return 0
        if order in ("recalcular", "notas"):
            keys = {}
            for item in args.clave:
                if "=" not in item:
                    raise ValueError(t("Indica las respuestas correctas como CODIGO=TEXTO (recibido: {item}).",
                                       item=item))
                code, text = item.split("=", 1)
                keys[code.strip()] = text.strip()
            scoring = {key: value for key, value in {
                "acierto": args.acierto, "fallo": args.fallo, "blanco": args.blanco,
                "nota_sobre": args.nota_sobre}.items() if value is not None}
            if args.ponderacion:
                scoring["ponderacion"] = args.ponderacion
            if args.peso:
                weights = {}
                for item in args.peso:
                    if "=" not in item:
                        raise ValueError(t("Indica el peso como CODIGO=VALOR (recibido: {item}).",
                                           item=item))
                    code, value = item.split("=", 1)
                    try:
                        weights[code.strip()] = float(value.strip().replace(",", "."))
                    except ValueError:
                        raise ValueError(t("El peso de {codigo} no es un número.",
                                           codigo=code.strip())) from None
                scoring["pesos"] = weights
                scoring.setdefault("ponderacion", "manual")
            summary = correction.recalculate_and_export(args.output, keys, scoring)
            print(json.dumps(summary, ensure_ascii=False, indent=2))
            return 2 if correction.needs_review(summary) else 0
        summary = correction.grade(args.config, args.input, args.output)
    except (ValueError, KeyError, OSError, RuntimeError) as exc:
        print(t("Error: {mensaje}", mensaje=exc), file=sys.stderr)
        return 1
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 2 if correction.needs_review(summary) else 0
