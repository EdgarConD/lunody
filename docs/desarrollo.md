# Desarrollo de Lunody

**Español** · [English](development.en.md) · [简体中文](development.zh-CN.md) · [Volver al inicio](../README.es.md)

```
pip install -e ".[dev]"
pytest
python -m chordmaker --no-browser     # servidor
cd frontend && npm install && npm run dev   # interfaz con recarga automática
npm test && npm run build                   # la compila en chordmaker/web
dotnet build launcher -c Release      # Lunody.exe, también desde Mac o Linux
bash mac/build.sh                     # build/Lunody.dmg, solo desde un Mac
```

Python analiza el audio y sirve la API (`chordmaker/`). La interfaz es TypeScript con React (`frontend/`). El programa que la abre en Windows es C# (`launcher/`), sobre el .NET Framework que Windows ya trae; habla con Python por su entrada y su salida (`chordmaker/window.py`). En Mac lo hace uno en Swift (`mac/`), que lleva dentro Python, los paquetes y ffmpeg, para los dos procesadores. GitHub lo construye y lo prueba en un Mac de cada tipo al pulsar "Run workflow" en Actions, Mac (`mac/try.sh`).
El README y los documentos de esta carpeta están en español, inglés y chino. Al cambiar uno, cambia también los otros dos.

## Interfaz y textos

- Los colores están solo al principio de `frontend/src/style.css`, una lista para claro y otra para oscuro; `npm test` avisa si una regla usa un color suelto o si un texto no se lee bien.
- Los textos están en español en el código, dentro de `tr("…")`, y sus traducciones en `chordmaker/translations/` y `frontend/src/translations/`, un archivo por idioma. Al cambiar un texto hay que cambiarlo también ahí: si falta uno, no compila o fallan las pruebas. Para añadir un idioma, pon sus dos archivos y su nombre en `frontend/src/translate.ts`.
- Los diagramas se calculan en la página: `frontend/src/piano.ts` reparte las notas entre las manos y `frontend/src/guitar.ts` busca la posición más fácil, salvo las que todo el mundo aprende, que están en una lista.

## Sonido

- La grabación suena por Web Audio, con el mismo reloj que los acordes (`frontend/src/player.ts`): el servidor la decodifica y la página pide las muestras por tramos.
- Si faltan muestras, la canción entera espera y sigue junta. No la pases por un `<video>` o `<audio>`: en Safari, su sonido se queda atrasado después de un tirón.
- Los sonidos de los acordes son notas grabadas, una cada tres semitonos (`frontend/src/sounds/`), y los toca `frontend/src/sound.ts`. Cada nota se apaga a su propio ritmo, dure lo que dure el acorde: si dependiera de él, los acordes seguidos se oirían mucho más bajo.

## Canciones, cola y enlaces

- Cada canción es una carpeta con `song.json`, la grabación, su portada (`cover.jpg`) y, si se volvió a detectar, las versiones anteriores en `earlier/`; las que llevan la marca `words` guardan solo la letra. Las rutas de la biblioteca están en `chordmaker/library.py`.
- La carpeta de las canciones se elige en la ventana; `chordmaker/place.py` recuerda cuál es y `moving.py` las copia. Lo que es solo de esta computadora se queda en la de siempre: los modelos, el certificado y `written/`, con lo último que escribió aquí de cada canción.
- Las nubes se quedan con la versión que llega al final y pueden descartar la otra sin avisar. Por eso `song.json` y `lyrics.json` llevan en `hands` cuántas veces los escribió cada computadora. Si la versión de la carpeta no contaba con la última de aquí, `store.py` guarda la de aquí en `earlier/` con la marca `crossed` (`chordmaker/memory.py`). Lee y escribe esos dos archivos siempre con `Store`.
- La cola está en `chordmaker/work.py`, y `GET /api/work` la cuenta junto con las letras en curso. Los archivos que la página aún no envía solo los conoce ella (`frontend/src/adding.ts`); `frontend/src/work.ts` junta las dos listas.
- Los enlaces se descargan en `chordmaker/links.py`. Como cualquiera en tu red puede pegar uno, solo se conecta a direcciones públicas y solo abre formatos que no llevan a otros archivos.

## Voz y micrófono

- "Sin voz" es la grabación menos la voz que separa `chordmaker/melody.py`. Se hace la primera vez que se pide y queda en `band.flac`, en la carpeta de la canción o, si elegiste otra carpeta, en `bands/` de esta computadora; se puede borrar.
- El micrófono lo abre `frontend/src/singer.ts`, que también dibuja la línea. `tap.ts` toma el sonido con el mismo reloj de la canción, `listener.ts` lo escucha aparte de la página y `hearing.ts` empareja el volumen y separa la voz de la canción que entra por bocinas. Las notas las oye SwiftF0, una red pequeña escrita a mano en `pitch.ts`; `tools/pitch.c` es su parte lenta, compilada en `swiftf0.wasm`.
- No actives `echoCancellation` ni `noiseSuppression`: están hechos para llamadas y borran la voz de quien canta sobre la canción, sobre todo en las notas largas.
- La dirección segura está en `chordmaker/secure.py`, en el puerto siguiente al de la app. El certificado y su clave se guardan en la carpeta `secure` de esta computadora.

## Modelos, letra y versión jazz

- La lista de modelos está en `chordmaker/models.py`. Una prueba falla si se añade un modelo sin ponerlo ahí.
- Abre los modelos con `chordmaker/nets.py`, que devuelve la memoria después de cada trozo. onnxruntime se la queda si no se le dice otra cosa, y eso era casi todo lo que ocupaba la app.
- La canción se escucha por trozos, varios a la vez y cada uno en un núcleo, con `side_by_side` de `chordmaker/work.py`. Es más rápido que repartir cada paso de un modelo entre todos los núcleos.
- `placer.onnx` y `placer_ears.onnx`, en `chordmaker/models`, solo dicen qué cuentas hacer: los números están en el modelo que se descarga. Si cambias esa descarga, vuelve a generarlos con `tools/faster.py`.
- `beat_this_pieces.onnx` tampoco lleva los números: usa los de `beat_this_small.onnx`, y solo sirve para trozos de 30 segundos. Las canciones más cortas usan el original.
- La letra está en `chordmaker/lyrics.py`: `writer.py` la escribe a partir de la voz separada, `placer.py` busca cuándo suena cada palabra y `languages.py` reconoce el idioma. Los dos modelos no vienen con la app: `weights.py` los descarga una vez en la carpeta `models` de esta computadora, en una versión fija y comprobando cada archivo.
- Cada canción guarda su letra en `lyrics.json`, y en `letters.npz` lo que se oyó en la voz, para que una corrección se coloque enseguida.
- Los fallos se explican en `chordmaker/trouble.py`: reconoce el disco lleno, la falta de memoria y los archivos que no se pueden leer, decide la duración máxima según la memoria y prepara el reporte de "Reportar un problema", sin rutas ni nombres de canciones. El servidor contesta 507 con el disco lleno, y la página deja entonces de añadir las que faltan. La parte de la página está en `frontend/src/reporting.ts` y `Report.tsx`.
- Un archivo o carpeta nuevo en la raíz del proyecto tiene que estar en `Shipped`, en `launcher/Uninstaller.cs`: el desinstalador solo borra lo que conoce.
- La versión jazz sale de reglas de armonía escritas en `chordmaker/reharmony.py`, sin modelo. `ideas.py` pone las ideas que no se recomiendan solas, `opportunities.py` responde las preguntas de "Análisis" y `roles.py` dice qué hace cada acorde en su tonalidad.

## Publicar una versión

- La app avisa de la última publicación de GitHub (`chordmaker/updates.py`), así que solo se anuncia lo que se publica en Releases. Los borradores y las marcadas como "pre-release" no se anuncian.
- La etiqueta tiene que ser el número de `chordmaker/__init__.py`, como `0.53.1` o `v0.53.1`. Con otro nombre no hay aviso.
- Mientras el repositorio sea privado, GitHub no responde y la app no avisa.

## Herramientas

- `tools/export_btc.py` vuelve a generar el modelo de acordes desde el repositorio original.
- `tools/export_melody.py` vuelve a generar los modelos que escuchan la voz.
- `tools/faster.py` vuelve a ordenar las cuentas del modelo del pulso y del que coloca la letra, para que tarden menos con los mismos números.
- `tools/export_pitch.py` vuelve a preparar la red que oye el micrófono.
- `tools/export_sounds.py` vuelve a preparar los sonidos de los acordes.
- `tools/export_fonts.py` vuelve a recortar las tipografías de los títulos y las letras en chino, japonés y coreano.
- `tools/practice_songs.py` y `tools/train_refiner.py` vuelven a entrenar la red que afina el tipo de acorde.
