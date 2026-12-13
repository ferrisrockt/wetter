"""Prints the unpacked contents of the Windows packages in dist/ to check them.

The packages are compressed, so searching the files themselves would find nothing.
The installer contains the same program as the portable one.
"""

import marshal
import sys
import zipfile
from pathlib import Path

from PyInstaller.archive.readers import CArchiveReader

dist = Path("dist")
out = sys.stdout.buffer

[single_file] = dist.glob("*.pyz")
with zipfile.ZipFile(single_file) as archive:
    for name in archive.namelist():
        out.write(name.encode() + b"\n" + archive.read(name) + b"\n")

[portable] = dist.glob("*-portable.exe")
program = CArchiveReader(str(portable))
for name, entry in program.toc.items():
    if entry[-1] == "z":  # the Python modules
        modules = program.open_embedded_archive(name)
        for module in modules.toc:
            out.write(module.encode() + b"\n" + marshal.dumps(modules.extract(module)) + b"\n")
    else:
        out.write(name.encode() + b"\n" + program.extract(name) + b"\n")
