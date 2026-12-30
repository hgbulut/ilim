"""Build from an explicit allowlist without local databases or optional collections."""
import os
from pathlib import Path
import PyInstaller.__main__

root = Path(__file__).resolve().parent
os.chdir(root)
os.environ['PYINSTALLER_CONFIG_DIR'] = str(root / 'build/cache')
patterns = [
    'uygulama/*.sql', 'uygulama/ilim.ico', 'uygulama/web/*.css','uygulama/web/*.js',
    'uygulama/web/*.json','uygulama/web/*.html','uygulama/web/*.svg',
    'uygulama/web/*.LICENSE','uygulama/web/fonts/AmiriQuran-*',
    'arsiv/usul/*.json','arsiv/usul/arapca/*.json','arsiv/kuran/tanzil-uthmani-1.1/*',
    'arsiv/kuran/calisma-kaynaklari/manifest.json','arsiv/kuran/calisma-kaynaklari/baslangic.json',
    'arsiv/kuran/calisma-kaynaklari/fatiha-sozluk.json',
    'on-arastirma/10c-arapca-pasajlar.json','on-arastirma/06?-*.md','on-arastirma/08-*.md'
]
args = ['--name=Ilim','--onefile','--windowed','--icon='+str(root / 'uygulama/ilim.ico'),'--noconfirm',
        '--specpath=build','--log-level=WARN','--paths='+str(root),'--hidden-import=uvicorn.loops.asyncio',
        '--hidden-import=uvicorn.protocols.http.h11_impl','--hidden-import=uvicorn.lifespan.on',
        '--hidden-import=win32crypt','--collect-data=authlib']
for pattern in patterns:
    for src in root.glob(pattern):
        if src.is_file():
            args.append(f'--add-data={src}:{src.parent.relative_to(root)}')
PyInstaller.__main__.run(args+['uygulama/masaustu.py'])

