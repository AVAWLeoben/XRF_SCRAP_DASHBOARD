"""Build the complete static site; generated app is the Pages entry point."""
from pathlib import Path
from panel.io.convert import convert_app
import shutil
from image_assets import publish_images

if __name__ == '__main__':
    Path('dist').mkdir(exist_ok=True)
    publish_images('data/Object_Images', 'dist')
    convert_app('app.py', dest_path='dist', runtime='pyodide-worker',
                requirements=[line.strip() for line in Path('requirements-browser.txt').read_text().splitlines()
                              if line.strip() and not line.startswith('#')],
                resources=['xrf_core.py', 'theme.py', 'data/XRF_Daten_30.10.26_NORMALISED.xlsx',
                               'data/objektgroessen_von_fotos.xlsx'],
                prerender=True, verbose=True)
    output = Path('dist')
    if not (output / 'app.html').is_file() or not (output / 'app.js').is_file():
        raise RuntimeError('Panel conversion did not produce the expected HTML and worker')
    # Apply the UI pin to transitive requests as well as direct requirements.
    # Micropip resolves concurrent package requests in the browser.
    worker = output / 'app.js'
    js = worker.read_text()
    install = 'await micropip.install('
    failure = 'msg: `Error while installing packages`'
    if js.count(install) != 1 or js.count(failure) != 1:
        raise RuntimeError('Unexpected Panel worker template. Check the browser bootstrap.')
    ui_pin, = [line.strip() for line in Path('requirements-browser.txt').read_text().splitlines()
               if line.strip().startswith('panel-material-ui==')]
    js = js.replace(install, f'micropip.set_constraints([{ui_pin!r}])\n      ' + install)
    js = js.replace(failure, "msg: 'Package installation failed: ' + String(e).split('\\n').filter(Boolean).pop()")
    marker = '  }\n  console.log("Environment loaded!");'
    if js.count(marker) != 1:
        raise RuntimeError('Missing end of Panel worker installation handler.')
    worker.write_text(js.replace(marker, '    return;\n' + marker))
    shutil.copyfile('object_preview.js', output / 'object_preview.js')
    html = (output / 'app.html').read_text()
    html = html.replace('loading_msg.innerHTML = msg.msg', 'loading_msg.textContent = msg.msg')
    html = html.replace('</body>', '<script src="./object_preview.js" defer></script>\n</body>')
    (output / 'app.html').write_text(html)
    (output / 'index.html').write_text(html)
    (output / '.nojekyll').touch()
