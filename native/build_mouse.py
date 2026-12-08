"""Cross-build the mouse-state extension with Zig and CPython 3.12 sources."""

import argparse
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--zig', required=True, type=Path)
    parser.add_argument('--cpython-source', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    zig = args.zig.resolve()
    source = Path(__file__).with_name('mouse_guard.c').resolve()
    args.output.mkdir(parents=True, exist_ok=True)

    with TemporaryDirectory() as temporary:
        work = Path(temporary)
        headers = work / 'include'
        shutil.copytree(args.cpython_source / 'Include', headers)
        shutil.copyfile(args.cpython_source / 'PC' / 'pyconfig.h', headers / 'pyconfig.h')
        for minor in (12, 13, 14, 15):
            dll = f'python3{minor}.dll'
            exports = work / 'python.def'
            exports.write_text(
                f'LIBRARY {dll}\nEXPORTS\n    PyBool_FromLong\n    PyModuleDef_Init\n',
                encoding='ascii',
            )
            import_library = work / 'python.lib'
            subprocess.run([
                zig, 'dlltool', '-m', 'i386:x86-64', '-d', exports, '-l', import_library,
            ], check=True)
            output = args.output / f'_minilab3_mouse.cp3{minor}-win_amd64.pyd'
            subprocess.run([
                zig, 'cc', '-target', 'x86_64-windows-gnu', '-shared', '-O2', '-s',
                '-Wall', '-Wextra', '-Werror', '-I', headers, source, import_library, '-luser32',
                '-o', output,
            ], check=True)


if __name__ == '__main__':
    main()
