# Harmoscope

*In English:* Harmoscope finds the chords of a song and shows them in time with the recording, to correct, play along and export. The app is also in English; this guide is only in Spanish.

*中文：* Harmoscope 识别歌曲的和弦，并与录音同步显示，可以修改、跟弹和导出。应用提供简体中文界面；本说明只有西班牙语。

Abre un audio o un video, mira sus acordes sincronizados, corrígelos, tócalos encima y expórtalos en PDF.
Todo se procesa en tu computadora, sin tarjeta gráfica y sin subir la música a internet. Solo se conecta si le pides una canción desde un enlace.

## Cómo abrirlo

- **Windows 10 u 11:** doble clic en `Harmoscope.exe`. La primera vez dice qué va a descargar (unos 190 MB: Python y los paquetes que analizan el audio) y lo guarda dentro de esta misma carpeta, sin permisos de administrador. Cuando está listo, "Abrir en el navegador" abre la app. Harmoscope sigue encendido mientras esa ventana esté abierta.
- **Mac o Linux:** `./iniciar.sh`, con [Python](https://www.python.org/downloads/) 3.10 o posterior.

En la computadora la dirección es <http://127.0.0.1:8765>.
Tus canciones y correcciones se guardan aparte, en `%LOCALAPPDATA%\Harmoscope\library` (Windows), `~/Library/Application Support/Harmoscope/library` (Mac) o `~/.local/share/harmoscope/library` (Linux). Hasta la 0.41 estaban en la carpeta `Chord Maker` de tu usuario; la app las mueve sola la primera vez que abre.

Harmoscope es el programa; chord-maker es el sistema de dentro, el que escucha la música y escribe los acordes (`chordmaker/`).

`Harmoscope.exe` tiene que quedarse en esta carpeta, porque abre los archivos que tiene al lado; para tenerlo en el escritorio, crea un acceso directo. No lleva firma digital, así que Windows puede avisar que no conoce al editor si lo descargaste de internet. Su código está en `launcher/`.

### En el iPad o el teléfono

En la ventana de Harmoscope, activa "Permitir otros dispositivos de mi wifi" y apunta la cámara del iPad al código, o escribe la dirección que sale al lado. En Mac o Linux, `./iniciar.sh --lan` la muestra. Si Windows pregunta por el firewall, permite las redes privadas.

Para cantar con el micrófono de otro dispositivo hace falta una conexión segura, porque los navegadores solo lo prestan ahí. Al tocar el micrófono, la app te ofrece ir a ella. La primera vez Safari avisa que la conexión no es privada, porque el certificado lo hace tu propia computadora y nadie más responde por él: toca "Mostrar detalles" y luego "visitar este sitio web". Puede volver a avisar si tu computadora cambia de dirección en el wifi. Un teléfono administrado por una empresa puede no permitirlo; todo lo demás funciona igual.
Mientras esté activado, cualquiera en tu red puede ver y cambiar tus canciones.

### Desinstalar

En Windows, pulsa "Desinstalar" en la ventana de Harmoscope, o búscalo en Configuración, Aplicaciones. Quita el programa, Python y todo lo que descargó. Tus canciones se conservan, a menos que elijas borrarlas también. Solo borra lo que es suyo: si guardaste algo más en la carpeta, se queda, y si la carpeta es un repositorio de git, también se queda el código. Una copia del programa de unos 100 KB hace el trabajo desde la carpeta temporal de Windows y ahí se queda hasta que Windows la limpie.
En Mac o Linux, borra la carpeta del programa y, si quieres, la de las canciones.

## Cómo se usa

- **Idioma:** la app está en español, inglés y chino simplificado. La primera vez usa el del navegador; para cambiarlo, toca el globo en la pantalla de inicio o "Idioma" en las Opciones de la canción. También cambian las explicaciones de la versión jazz, el PDF y el texto. Cada dispositivo recuerda el suyo.
- **Tus canciones:** la pantalla de inicio las muestra con su portada. Búscalas por título, artista o tonalidad, y elige el orden. Con los dos botones de la derecha las ves como tarjetas o como lista; en la lista, toca el nombre de una columna para ordenar por ella. Cada dispositivo recuerda la vista y el orden.
- **Añadir canciones:** elige uno o muchos archivos, una carpeta entera con "Carpeta", o suéltalos en cualquier parte de la pantalla. Entran de una en una, y mientras tanto puedes abrir y tocar las que ya están; solo hay que dejar abierta la página donde las elegiste. Las que ya tenías no se repiten, así que puedes volver a elegir la misma carpeta cuando le agregues música.
- **Añadir desde un enlace:** en "Enlace", pega uno o varios, uno por línea. Tienen que llevar directo a un archivo de audio o video de hasta 500 MB. Los de YouTube, Bilibili, Spotify y SoundCloud no sirven, porque sus reglas no permiten que otros programas descarguen su música, tampoco con una suscripción. La música que compras en tiendas como Bandcamp o iTunes sí viene en archivos que puedes añadir.
- **Qué sacar de cada canción:** al añadir, la app pregunta una vez para todas las que elegiste. Los acordes se buscan siempre, porque lo demás se apoya en ellos; la voz y la letra son opcionales y se pueden pedir después, dentro de la canción. Con "Hacer siempre lo mismo, sin preguntar" recuerda tu respuesta; para cambiarla, está debajo de las canciones.
- **Portadas:** salen de la carátula del archivo o, en los videos, de un cuadro. Sin ninguna de las dos, la app dibuja la armonía de la canción: en rosa y al centro el acorde de la tonalidad, y los demás, más arriba o abajo cuanto más lejos quedan en el círculo de quintas. Puedes poner tu propia imagen en "Editar información".
- **Menú de cada canción (los tres puntos):** exporta la versión original en PDF, en PDF con la letra debajo de los acordes si ya la tiene, o en texto; edita título, artista y portada, vuelve a detectar los acordes o borra la canción.
- **En proceso:** encima de las canciones sale la cola: las que se están añadiendo, las que buscan otra vez sus acordes, las que escuchan la voz y las que escriben su letra. Los acordes se buscan en una canción a la vez y las demás esperan su turno. "Cancelar" quita cualquiera, también la que está en marcha: una canción nueva no se añade, al volver a detectar se quedan los acordes que había, y las notas de la voz se piden después dentro de la canción. La cola se ve igual desde otro dispositivo, menos los archivos que aún no se han copiado.
- **Qué está listo de cada canción:** tres marcas dicen si están sus acordes, las notas de la voz y la letra. Llena es que está, punteada es que falta, y parpadea mientras se hace. Tócalas para leerlo con palabras.
- **Volver a detectar:** reemplaza los acordes, también los que corregiste. Antes guarda la hoja completa, y "Versiones anteriores", en el mismo menú, la recupera cuando quieras. Sirve para las canciones añadidas con una versión anterior de la app; en las demás salen los mismos acordes de la primera vez.
- **Arriba solo está lo que se usa al tocar:** la canción a la izquierda, el reproductor en medio y, a la derecha, lo que cambia la hoja: Original o Jazz, el tono y "Opciones". Es igual en todas las vistas. Lo demás está en "Opciones": las vistas, la velocidad, el nivel y el análisis de la versión jazz, los acordes dudosos, los pulsos por compás, repetir, el sonido, los diagramas, qué se muestra, la apariencia y exportar. Lo que no se puede usar en ese momento se ve apagado en su lugar, así que nada se mueve al cambiar algo. "Deshacer" aparece cuando hay algo que deshacer.
- **Vistas:** en "Opciones" eliges cómo ver la canción, y cada dispositivo recuerda lo suyo. La flecha hacia arriba, al final del menú, lo oculta; la que queda abajo o en la esquina lo devuelve.
  - **Acordes:** la hoja. En cada compás eliges "Nombre", "Piano" o "Guitarra". Con "Nombre", el diagrama del acorde que suena sale arriba, entre su nombre y la voz. Con las otras dos, cada acorde lleva su dibujo debajo del nombre, en gris hasta que llega su compás. Un acorde que dura un pulso tiene tanto sitio como uno que dura tres, y donde hay muchos acordes seguidos esos cuatro compases se escriben en dos líneas o más, para que los dibujos se puedan leer.
  - **Voz:** las notas que se cantan en grande, con la letra y los acordes debajo, y el diagrama del acorde que suena en la esquina. Cuando viene un cambio grande de notas, la vista se aleja antes para que quepan todas, y se vuelve a acercar cuando el rango baja.
- **Cantar con el micrófono:** en Voz, el botón del micrófono lo prende, y su luz roja se ilumina mientras escucha. Una línea dibuja las notas que haces, encima de las del cantante. Es rosa cuando vas a tono, a medio tono o menos y en cualquier octava; si cambias de octava, la línea entera se acomoda en menos de un segundo. El sonido se escucha en el momento y no se guarda ni sale de tu navegador; el micrófono se apaga al salir de la vista. Con audífonos te sigue mejor. Por bocinas, la app nota que el micrófono oye la canción, te lo dice y dibuja solo lo que suena más fuerte que ella; si está muy alta, pierde parte de tu voz.
- **Con voz o sin voz:** en Voz, "Cantante", en "Opciones", quita al cantante de la grabación. La primera vez en cada canción tarda unos segundos, y puede quedar algo de la voz o faltar algo de la música.
- **Tocar encima:** en "Sonido", dentro de "Opciones", cambia la velocidad sin cambiar el tono y repite los compases que elijas: "Repetir", "Desde este compás", y luego ajusta cuáles junto al reproductor. Ahí también están los volúmenes de la música y de los acordes, que son los mismos en Original y en Jazz; con "Acordes" en cero solo suena la canción. En "Suenan a" eliges con qué suenan: piano de cola, piano eléctrico, órgano, guitarra, cuerdas o el sonido sencillo. La barra espaciadora reproduce y pausa, también después de hacer clic en un compás o en un botón. Si el botón de reproducir tiene un anillo que gira, está esperando el sonido.
- **Cambiar de tono:** el botón con el tono de la canción, como `Db` o `Bm`, ofrece los doce tonos. Se mueven los acordes, los bajos, las notas de la voz, la versión jazz y la grabación, sin cambiar la velocidad, y también lo que exportas. Si la canción cambia de tonalidad a la mitad, ese cambio se conserva. Lo guardado sigue en el tono de la grabación: para volver, elige "original". La primera vez en cada tono la música tarda un poco en sonar, y la voz suena menos natural cuanto más la alejas.
- **Notas de la voz:** mientras suena la canción ves la nota que canta la voz, con su octava (`A4` es el la de 440 Hz), y las que vienen después. La primera vez que abres una canción tarda unos segundos en escucharlas, también en las que ya tenías guardadas; si al añadirla no pediste la voz, espera a que la pidas. Se escriben según la tonalidad y los acordes, así que cambian si los corriges. Detrás hay dos líneas por octava, la tónica y la quinta, con su nombre a la izquierda. La franja sube y baja con la voz cuando da un salto grande, así que la nota que suena siempre se ve. Se ocultan en "Notas de la voz", en "Opciones".
- **Ir a una nota:** toca una nota de la voz y la canción salta a donde empieza. Con el teclado, las flechas pasan de una a otra cuando la franja de notas está seleccionada.
- **Diagramas de acordes:** muestran cómo se toca cada acorde en piano o en guitarra. El de arriba, que sale con "Nombre", se elige o se oculta en "Diagrama arriba". Siguen lo que ves: Original o Jazz, el tono elegido y lo que corrijas. Cada dispositivo recuerda lo suyo.
  - **Piano:** la tecla de la izquierda es el bajo, que es lo que distingue `C/E` de `C`, y las demás van juntas en la mano derecha. Desde cuatro notas, la derecha no repite la del bajo, y en acordes como `C7#11` puede faltar la quinta. Si ocultas las notas de la voz, también cabe el acorde que sigue.
  - **Guitarra:** los números son los dedos, del 1 (índice) al 4 (meñique); `x` es una cuerda que no suena y `o`, una al aire. Siempre salen el acorde de ahora y, más pequeño y sin rosa, el que sigue. Es una posición cómoda, no la única, y puede faltarle la quinta; en acordes de cinco notas con otro bajo, a veces también la raíz.
- **Letra:** en Acordes eliges, en "Opciones", si va en los compases, cada palabra debajo de donde se canta, o arriba, un verso a la vez con sus acordes. En Voz eliges su tamaño: "Normal" corre junto a las notas; "Grande" y "Enorme" muestran el verso completo, que se llena al ritmo de la voz. En las dos vistas, "Oculta" la quita. Toca una palabra o un verso para ir ahí. En las partes instrumentales una onda se mueve con el pulso, y los cuatro últimos pulsos antes de la voz la llenan uno a uno.
- **Obtener la letra:** es opcional y está en "Opciones". Antes de descargar nada dice lo que usa cada forma. Si la app la escribe, son 2.1 GB de disco y unos 3 GB de memoria durante uno a tres minutos. Si pegas la tuya, 328 MB de disco y unos 2 GB de memoria durante un minuto. La descarga es una sola vez y después funciona sin internet. Mientras trabaja puedes detenerla. Con la descarga hecha, en "Opciones" puedes pedir que la escriba sola en cada canción que abras.
- **Corregir o pegar la letra:** con "Corregir la letra", en "Opciones", corriges lo que oyó mal o pegas la letra completa, un verso por línea. Al guardar, la app busca cuándo se canta cada palabra. Si la escribió en otro idioma, elígelo ahí mismo y pídele que la escriba otra vez.
- **Exportar MIDI:** guarda la melodía de la voz en un `.mid`. Las notas conservan su duración y su momento en la grabación, y las barras de compás son las de la hoja, así que se puede abrir en un editor de partituras o junto al audio en un programa de grabación.
- **Corregir:** en pausa, haz clic en cualquier pulso. Escribe el acorde (`Bbm7`, `C7b9`, `F/A`) o elígelo con los botones. "Quizá" ofrece los acordes más probables según lo que se oye en ese tramo, y "O bien", otros nombres para las mismas notas, como `Gb/Ab` en lugar de `Absus4`.
- **Dos acordes en un pulso:** escribe los dos juntos, `Bb/D Eb`, o pulsa "Partir el pulso en dos" y añade el segundo. En el texto exportado van entre corchetes, `[Bb/D Eb]`.
- **Exportar:** elige PDF o texto; sale la versión que estás viendo, la original o la jazz. El texto guarda los acordes por compás y pulso en un `.txt` que puedes editar con el Bloc de notas. Al final anota lo que corregiste en la app. En el PDF, el título y la letra pueden estar en chino, japonés, coreano, cirílico o griego. En árabe, hebreo, tailandés o hindi el título todavía no sale bien y la letra no se puede incluir. Los emojis se omiten.
- **PDF con la letra:** marca "PDF con la letra" en "Opciones", junto a "Exportar", si la canción ya tiene letra. Cada palabra va debajo del pulso en que se canta. Donde no caben en cuatro compases por línea, esa parte se escribe en dos líneas o más.
- **Acordes dudosos:** los que el modelo no tiene claros llevan un `?`, como en el texto exportado. Se revisan uno por uno en Original, con "Dudosos" en "Opciones".
- **Tonalidad:** la app busca los cambios de tonalidad y escribe las notas según cada una. Si se equivocó, toca el primer pulso y corrígela en "Tonalidad desde aquí"; eso cambia los nombres de las notas, no la música. Para mover o quitar un cambio, usa lo mismo en el pulso donde cambia.
- **Versión jazz:** se cambia arriba, entre "Original" y "Jazz", también mientras suena y sin perder el punto. Propone una rearmonización a partir de los acordes de la canción; lo que encontró en ellos está en "Análisis". Con los volúmenes de "Música" y "Acordes", en "Sonido", los oyes juntos o por separado; si en tu equipo los acordes entran tarde o pronto, corrígelo en "Entran".
- **Corregir en la versión jazz:** en pausa, toca un acorde. Arriba salen las propuestas de la app y debajo puedes escribir el tuyo o elegir nota, tipo y bajo. Solo cambia la versión jazz, también en lo que suena y en lo que exportas; el original se queda igual. Tu acorde lleva la palabra "tuyo", y tocar cualquier propuesta lo reemplaza.
- **Nivel de la versión jazz:** en "Opciones" eliges cuánto se arriesga. Se guarda con cada canción y empieza en el 2.
  1. **Conservador:** solo añade séptimas, sextas y novenas a los acordes que ya están.
  2. **Jazz:** añade acordes de paso, dominantes que llevan al acorde siguiente, el ii-V, y mueve los acordes que duran dos compases.
  3. **Atrevido:** añade colores con notas de fuera de la tonalidad, como `m(maj9)` y `maj9#5`. Los recomienda en acordes de dos compases y, en los de uno, solo donde la voz canta una nota del color o, si nadie canta, donde sube hacia el acorde que sigue. En los demás quedan como opción. También cambia de vez en cuando un dominante por su sustituto tritonal (`Dm7 – Db7 – Cmaj7`), y usa un dominante alterado donde la voz ya canta la nota alterada.
- **Elegir otra opción:** en pausa, toca un acorde subrayado. Salen el original y las opciones de ese lugar, primero la recomendada; toca una para oírla y usarla. Debajo se explica por qué encaja, cómo queda con la voz, qué se oye, cómo enlaza con el acorde que sigue y qué tener en cuenta. El texto exportado lleva la misma explicación.
- **Ideas de jazz:** en muchos acordes la app no recomienda cambiar nada, pero guarda ideas: un II–V hacia el acorde que sigue, un disminuido de paso, un bajo que camina, una inversión, una oncena o un dominante alterado. No llevan marca. "Análisis" dice en qué compases están; al tocar un compás se abren sus ideas. Si un lugar pone "nivel 3", sube el nivel para verlo.
- **Jazz y la voz:** cada opción se compara con lo que canta la voz. Si la voz sostiene la raíz, recomienda la sexta (`C6`) en lugar de la séptima mayor (`Cmaj7`). Los acordes que pueden chocar llevan un `!`. Una nota corta que sigue por grado no cuenta como choque.
- **Compases:** si un compás empieza en otro pulso, selecciónalo y pulsa "Empezar compás aquí".
- **Modelos instalados:** el botón "Modelos", en la pantalla de canciones, muestra cada modelo que usa la app: para qué sirve, cuánto ocupa, si ya está descargado, en qué carpeta está, quién lo hizo y su licencia.
- **Animaciones:** al abrir una canción y al volver, una pantalla se funde con la otra. Cuando una canción está lista, su portada se dibuja de principio a fin; si la añadiste sola, se abre un segundo después. Al pasar a Jazz giran solo los acordes que cambian, empezando por el compás que suena. Ninguna retrasa la música ni los botones. Si en Windows o en el iPad pediste menos movimiento, la app no las usa.
- **Claro u oscuro:** se elige con el botón del círculo a medio llenar, en la pantalla de canciones, o en "Opciones" dentro de una. "Como el dispositivo" sigue lo que uses en Windows o en el iPad. Cada dispositivo recuerda lo suyo. El PDF sale siempre en blanco, para imprimirlo.

## Qué tan preciso es

Medido por pulso con 60 grabaciones de guitarra de [GuitarSet](https://zenodo.org/records/3371780), de tres guitarristas que no se usaron para entrenar:

| Acorde tocado | Escrito igual |
|---|---|
| Mayor | 95 % |
| Menor | 91 % |
| 7 | 68 % |
| m7b5 | 61 % |
| maj7 | 55 % |
| m7 | 44 % |
| Todos | 72 % |

La nota raíz es correcta el 84 % del tiempo. En dos baladas con banda, corregidas de oído por un músico, el 89 % y el 85 % en la raíz, y el 71 % y el 62 % en el acorde exacto, sin contar las tensiones.
Los dim y aug solo se pudieron medir con canciones generadas: reconoce más de la mitad.
Los acordes de paso que duran un pulso se le escapan con facilidad, y los de medio pulso no los busca: se añaden a mano. De las tensiones solo escribe 7b9 y 7#5, cuando suenan claras; las demás se añaden a mano.

El bajo distinto de la raíz (`F#/A#`) solo se busca cuando hay un instrumento grave, y se le escapan muchos.
En cuatro canciones encontró el 56 %, el 61 %, el 67 % y el 75 % del tiempo que un músico había marcado, sin contar los compases por confirmar.

Las notas de la voz son una guía, no una transcripción. En 20 voces de [Vocadito](https://zenodo.org/records/5578807) mezcladas con música, el 55 % coincide en inicio y tono con lo que anotó una persona; dos personas coinciden entre sí en el 73 %.
Si hay coros, la app sigue la voz del centro de la grabación y descarta los graves que solo se explican por la mezcla de voces. Con coros fuertes, o si el coro también está en el centro, todavía puede equivocarse de nota.
Después la app acerca a la tonalidad o al acorde las notas breves o dudosas, y ese paso puede borrar un cromatismo real. Por eso un aviso de choque puede estar equivocado, o faltar.

Tu voz en el micrófono se midió con las 40 grabaciones de Vocadito, de personas que cantan solas: la línea sigue el 92 % de lo cantado a menos de medio tono, el 97 % en las notas de más de medio segundo y el 87 % en las de menos de 0.2 segundos. Son grabaciones limpias; con ruido o por bocinas baja.

La letra se midió con canciones de [JamendoLyrics](https://huggingface.co/datasets/jamendolyrics/jamendolyrics) que traen el momento de cada palabra. En las dos en español falla el 8 % y el 18 % de las palabras; en las dos en inglés, el 9 % y el 18 %. De las que acierta, entre el 97 % y el 100 % se marcan a menos de 0.3 segundos de donde se cantan. Si das la letra exacta, entre el 92 % y el 100 %.
En coreano y japonés coloca peor las palabras que en español, inglés o chino. Donde nadie canta palabras, solo vocales largas, puede inventar alguna.

## Desarrollo

```
pip install -e ".[dev]"
pytest
python -m chordmaker --no-browser     # servidor
cd frontend && npm install && npm run dev   # interfaz con recarga automática
npm test && npm run build                   # la compila en chordmaker/web
dotnet build launcher -c Release      # Harmoscope.exe, también desde Mac o Linux
```

Python analiza el audio y sirve la API (`chordmaker/`). La interfaz es TypeScript con React (`frontend/`). El programa que la abre en Windows es C# (`launcher/`), sobre el .NET Framework que Windows ya trae; habla con Python por su entrada y su salida (`chordmaker/window.py`).
Los colores están solo al principio de `frontend/src/style.css`, una lista para claro y otra para oscuro; `npm test` avisa si una regla usa un color suelto o si un texto no se lee bien.
Los textos están en español en el código, dentro de `tr("…")`, y sus traducciones en `chordmaker/translations/` y `frontend/src/translations/`, un archivo por idioma. Al cambiar un texto hay que cambiarlo también ahí: si falta uno, no compila o fallan las pruebas. Para añadir un idioma, pon sus dos archivos y su nombre en `frontend/src/translate.ts`.
La grabación suena por Web Audio, con el mismo reloj que los acordes (`frontend/src/player.ts`): el servidor la decodifica y la página pide las muestras por tramos.
Si faltan muestras, la canción entera espera y sigue junta. No la pases por un `<video>` o `<audio>`: en Safari, su sonido se queda atrasado después de un tirón.
Los sonidos de los acordes son notas grabadas, una cada tres semitonos (`frontend/src/sounds/`), y los toca `frontend/src/sound.ts`. Cada nota se apaga a su propio ritmo, dure lo que dure el acorde: si dependiera de él, los acordes seguidos se oirían mucho más bajo.
Cada canción es una carpeta con `song.json`, la grabación, su portada (`cover.jpg`) y, si se volvió a detectar, las hojas anteriores en `earlier/`. Las rutas de la biblioteca están en `chordmaker/library.py`.
La cola está en `chordmaker/work.py`, y `GET /api/work` la cuenta junto con las letras en curso. Los archivos que la página aún no envía solo los conoce ella (`frontend/src/adding.ts`); `frontend/src/work.ts` junta las dos listas.
Los enlaces se descargan en `chordmaker/links.py`. Como cualquiera en tu red puede pegar uno, solo se conecta a direcciones públicas y solo abre formatos que no llevan a otros archivos.
El micrófono lo abre `frontend/src/singer.ts`, que también dibuja la línea. `tap.ts` toma el sonido con el mismo reloj de la canción, `listener.ts` lo escucha aparte de la página y `hearing.ts` empareja el volumen y separa la voz de la canción que entra por bocinas. Las notas las oye SwiftF0, una red pequeña escrita a mano en `pitch.ts`; `tools/pitch.c` es su parte lenta, compilada en `swiftf0.wasm`.
No actives `echoCancellation` ni `noiseSuppression`: están hechos para llamadas y borran la voz de quien canta sobre la canción, sobre todo en las notas largas.
La dirección segura está en `chordmaker/secure.py`, en el puerto siguiente al de la app. El certificado y su clave se guardan en la carpeta `secure` de tus canciones.
"Sin voz" es la grabación menos la voz que separa `chordmaker/melody.py`. Se hace la primera vez que se pide y queda en `band.flac`, en la carpeta de la canción; se puede borrar.
Los diagramas se calculan en la página: `frontend/src/piano.ts` reparte las notas entre las manos y `frontend/src/guitar.ts` busca la posición más fácil, salvo las que todo el mundo aprende, que están en una lista.
La lista de modelos está en `chordmaker/models.py`. Una prueba falla si se añade un modelo sin ponerlo ahí.
La letra está en `chordmaker/lyrics.py`: `writer.py` la escribe a partir de la voz separada, `placer.py` busca cuándo suena cada palabra y `languages.py` reconoce el idioma. Los dos modelos no vienen con la app: `weights.py` los descarga una vez en la carpeta `models` de tus canciones, en una versión fija y comprobando cada archivo.
Cada canción guarda su letra en `lyrics.json`, y en `letters.npz` lo que se oyó en la voz, para que una corrección se coloque enseguida.
La versión jazz sale de reglas de armonía escritas en `chordmaker/reharmony.py`, sin modelo. `ideas.py` pone las ideas que no se recomiendan solas, `opportunities.py` responde las preguntas de "Análisis" y `roles.py` dice qué hace cada acorde en su tonalidad.
`tools/export_btc.py` vuelve a generar el modelo de acordes desde el repositorio original.
`tools/export_melody.py` vuelve a generar los modelos que escuchan la voz.
`tools/export_pitch.py` vuelve a preparar la red que oye el micrófono.
`tools/export_sounds.py` vuelve a preparar los sonidos de los acordes.
`tools/export_fonts.py` vuelve a recortar las tipografías de los títulos y las letras en chino, japonés y coreano.
`tools/practice_songs.py` y `tools/train_refiner.py` vuelven a entrenar la red que afina el tipo de acorde.

## Créditos

- Acordes: [BTC](https://github.com/jayg996/BTC-ISMIR19), Park et al., ISMIR 2019 (MIT).
- Tipo de acorde (maj7, m7b5, dim, aug): red propia, entrenada con canciones generadas con el banco de sonidos FluidR3 (Frank Wen, MIT) y con [GuitarSet](https://zenodo.org/records/3371780), Xi et al., ISMIR 2018 (CC BY 4.0).
- Pulso y compases: [Beat This!](https://github.com/CPJKU/beat_this), Foscarin et al., ISMIR 2024, convertido por [beat-this-rs](https://github.com/danigb/beat-this-rs) (MIT).
- Voz separada de la música: [Spleeter](https://github.com/deezer/spleeter), Hennequin et al., [JOSS 2020](https://doi.org/10.21105/joss.02154) (MIT), convertido por [sherpa-onnx](https://huggingface.co/csukuangfj/sherpa-onnx-spleeter-2stems).
- Tono de la voz: [FCPE](https://github.com/CNChTu/FCPE) (MIT).
- Nota de quien canta en el micrófono: [SwiftF0](https://github.com/lars76/swift-f0), Lars Nieradzik (MIT).
- Letra: [Qwen3-ASR 1.7B](https://github.com/QwenLM/Qwen3-ASR) (Apache 2.0), convertido por [craigandrews](https://huggingface.co/craigandrews/qwen3-asr-1.7b-onnx-int4-merged). Momento de cada palabra: [Omnilingual ASR](https://github.com/facebookresearch/omnilingual-asr) CTC 300M (Apache 2.0), convertido por [OpenVoiceOS](https://huggingface.co/OpenVoiceOS-Model-Exports/omnilingual-asr-ctc-300m-onnx). Se descargan aparte.
- Sonidos de los acordes: el piano de cola es [Salamander Grand Piano](https://freepats.zenvoid.org/Piano/acoustic-grand-piano.html), de Alexander Holm (CC BY 3.0); los demás salen del banco FluidR3, de Frank Wen (MIT).
- Tipografías: Archivo (OFL), DejaVu y [Noto Sans](https://github.com/notofonts/noto-cjk) (OFL), recortada al peso normal y a los caracteres necesarios.

El código de Harmoscope tiene licencia MIT. Las licencias de lo demás están en `licenses/`.
