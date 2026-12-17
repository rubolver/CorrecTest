"""Generate the Windows version resource (VSVersionInfo) for the CorrecTest executable.

Usage: python generar_version_info.py <output_path>
"""
import sys
from pathlib import Path

from PyInstaller.utils.win32.versioninfo import (
    FixedFileInfo,
    StringFileInfo,
    StringStruct,
    StringTable,
    VarFileInfo,
    VarStruct,
    VSVersionInfo,
)

from correctest import __version__

AUTHOR = "Rubén Olveira-Araujo"
COPYRIGHT = f"© 2026 {AUTHOR}. Licencia MIT"
DESCRIPTION = "CorrecTest: corrección automática de exámenes tipo test"


def _four_part_version(version):
    parts = []
    for part in version.split(".")[:4]:
        digits = "".join(char for char in part if char.isdigit())
        parts.append(int(digits) if digits else 0)
    return tuple((parts + [0, 0, 0, 0])[:4])


def build_version_info(version=__version__):
    parts = _four_part_version(version)
    return VSVersionInfo(
        ffi=FixedFileInfo(filevers=parts, prodvers=parts, mask=0x3F, flags=0x0,
                          OS=0x40004, fileType=0x1, subtype=0x0, date=(0, 0)),
        kids=[
            StringFileInfo([StringTable("0C0A04B0", [
                StringStruct("CompanyName", AUTHOR),
                StringStruct("FileDescription", DESCRIPTION),
                StringStruct("FileVersion", ".".join(str(part) for part in parts)),
                StringStruct("InternalName", "CorrecTest"),
                StringStruct("LegalCopyright", COPYRIGHT),
                StringStruct("OriginalFilename", "CorrecTest.exe"),
                StringStruct("ProductName", "CorrecTest"),
                StringStruct("ProductVersion", version),
            ])]),
            VarFileInfo([VarStruct("Translation", [3082, 1200])]),
        ],
    )


def main(argv=None):
    arguments = list(sys.argv[1:] if argv is None else argv)
    if len(arguments) != 1:
        raise SystemExit("Usage: python generar_version_info.py <output_path>")
    output = Path(arguments[0])
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(str(build_version_info()), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
