<p align="center"><img src="docs/images/banner.svg" alt="Lunody" width="100%"></p>

<p align="center"><b>Los acordes de tus canciones, sincronizados con la grabación.</b><br>Corrígelos, toca encima, prueba una versión jazz y expórtalos en PDF.</p>

<p align="center"><a href="README.md">English</a> · <b>Español</b> · <a href="README.zh-CN.md">简体中文</a></p>

<p align="center">
  <img src="docs/images/badge-systems.svg" alt="Windows, Mac y Linux">
  <a href="LICENSE"><img src="docs/images/badge-license.es.svg" alt="Licencia MIT"></a>
  <a href="https://ko-fi.com/edgarcond"><img src="docs/images/badge-kofi.es.svg" alt="Apoyar en Ko-fi"></a>
</p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/chords-dark.es.png">
  <img src="docs/images/chords-light.es.png" alt="Una canción en Lunody: el acorde que suena, su diagrama de piano, las notas de la voz y la hoja con la letra debajo de los acordes" width="100%">
</picture>

Todo se procesa en tu computadora, sin tarjeta gráfica y sin subir la música a internet. Solo se conecta si le pides una canción desde un enlace o cuando descarga algo que necesita, como los modelos de la letra, y antes te lo dice. Al abrir también pregunta a GitHub si hay una versión nueva, sin enviar nada tuyo.

## Qué hace

<table>
  <tr>
    <td width="56"><img src="docs/images/icon-chords.svg" width="40" alt=""></td>
    <td width="44%"><b>Encuentra los acordes</b><br>De un audio o un video, con sus bajos, sus compases y sus cambios de tonalidad.</td>
    <td width="56"><img src="docs/images/icon-correct.svg" width="40" alt=""></td>
    <td width="44%"><b>Te deja corregirlos</b><br>Marca los dudosos y ofrece los más probables según lo que se oye.</td>
  </tr>
  <tr>
    <td><img src="docs/images/icon-jazz.svg" width="40" alt=""></td>
    <td><b>Propone una versión jazz</b><br>En tres niveles, con varias opciones por acorde y el porqué de cada una.</td>
    <td><img src="docs/images/icon-diagrams.svg" width="40" alt=""></td>
    <td><b>Enseña cómo se tocan</b><br>Con diagramas de piano y de guitarra que siguen la canción.</td>
  </tr>
  <tr>
    <td><img src="docs/images/icon-voice.svg" width="40" alt=""></td>
    <td><b>Escribe las notas de la voz</b><br>Y si cantas con el micrófono, dibuja tu línea encima de la del cantante.</td>
    <td><img src="docs/images/icon-lyrics.svg" width="40" alt=""></td>
    <td><b>Sincroniza la letra</b><br>La escribe sola o usa la que pegues. Es opcional.</td>
  </tr>
  <tr>
    <td><img src="docs/images/icon-key.svg" width="40" alt=""></td>
    <td><b>Cambia el tono y la velocidad</b><br>De los acordes y también de la grabación. Repite los compases que elijas.</td>
    <td><img src="docs/images/icon-export.svg" width="40" alt=""></td>
    <td><b>Exporta</b><br>En PDF, con letra o sin ella, en texto y en MIDI.</td>
  </tr>
</table>

La app está en español, inglés y chino simplificado, en claro y en oscuro.

### Versión jazz

<img src="docs/images/jazz.es.png" alt="La misma canción en la versión jazz, con un diagrama de piano debajo de cada acorde" width="100%">

### Vista Voz

<img src="docs/images/voice.es.png" alt="La vista Voz: las notas que se cantan en grande, con la letra y los acordes debajo" width="100%">

### Tus canciones

<img src="docs/images/home.es.png" alt="La biblioteca: cada canción lleva una portada dibujada con su armonía" width="100%">

<sub>La canción de las capturas se escribió para este README.</sub>

## Cómo abrirlo

No necesitas tarjeta gráfica ni una computadora potente. Los modelos son pequeños y funcionan con el procesador normal:

| | Mínimo | Recomendado |
|---|---|---|
| Tarjeta gráfica | No hace falta | No hace falta |
| Memoria (RAM) | 8 GB | 16 GB |
| Procesador | Intel o AMD de 64 bits con 2 núcleos, o cualquier chip Apple | 4 núcleos o más |
| Sistema | Windows 10 u 11, macOS 14 (chip Apple) o 13 (Intel), o Linux | El mismo |
| Disco | 1 GB | 3.1 GB, para que la app también pueda escribir la letra |

Sacar los acordes de una canción de cuatro minutos tardó 7 segundos en una MacBook Air M1 con 8 GB, de 8 a 10 en una PC de escritorio con Ryzen 5 8600G y unos 20 en una laptop con Ryzen 5 5500U y 8 GB. La primera canción después de instalar tarda más, a veces un par de minutos, porque la app se prepara.

- **Windows 10 u 11:** descarga el proyecto en el botón verde **Code**, "Download ZIP", descomprímelo y haz doble clic en `Lunody.exe`. La primera vez dice qué va a descargar (unos 190 MB: Python y los paquetes que analizan el audio) y lo guarda dentro de esa misma carpeta, sin permisos de administrador. Cuando está listo, "Abrir en el navegador" abre la app. Lunody sigue encendido mientras esa ventana esté abierta.
- **Mac:** descarga `Lunody.dmg` desde [Releases](https://github.com/EdgarConD/lunody/releases/latest), ábrelo y arrastra Lunody a Aplicaciones. Lleva dentro todo lo que necesita y sirve para Macs con chip Apple (macOS 14 o posterior) y con Intel (macOS 13 o posterior). La primera vez hay que darle permiso, como se explica abajo.
- **Linux:** instala Python entre 3.10 y 3.14, descarga el proyecto como en Windows, abre una terminal en su carpeta y escribe `sh iniciar.sh`. La primera vez descarga los paquetes; después abre la app en el navegador.

En la computadora la dirección es <http://127.0.0.1:8765>.

`Lunody.exe` tiene que quedarse en su carpeta, porque abre los archivos que tiene al lado; para tenerlo en el escritorio, crea un acceso directo. No lleva firma digital, así que Windows puede avisar que no conoce al editor. Su código está en `launcher/`.

<details>
<summary><b>La primera vez en un Mac</b></summary>
<br>

La app no está registrada con Apple, porque eso cuesta 99 dólares al año, así que el Mac no la abre a la primera:

1. Haz doble clic en Lunody. Sale un aviso de que Apple no pudo comprobarla: ciérralo, sin moverla a la papelera.
2. Abre Configuración (o Ajustes) del Sistema, Privacidad y seguridad, baja hasta el final y pulsa "Abrir igualmente".
3. Confírmalo con tu contraseña. Ya no lo vuelve a preguntar.

Su código está en `mac/`.
</details>

<details>
<summary><b>Dónde se guardan tus canciones</b></summary>
<br>

Tus canciones y correcciones se guardan aparte del programa:

| Sistema | Carpeta |
|---|---|
| Windows | `%LOCALAPPDATA%\Lunody\library` |
| Mac | `~/Library/Application Support/Lunody/library` |
| Linux | `~/.local/share/lunody/library` |

Para guardarlas en otra, pulsa "Cambiar carpeta" en la ventana de Lunody (en Linux, `./iniciar.sh --songs CARPETA`). Si eliges una de iCloud, Google Drive u OneDrive y luego la misma en tu otra computadora, las dos tienen las mismas canciones y correcciones. Las que ya tenías se copian y las de antes no se borran. Los modelos no van a la nube.

> [!TIP]
> Antes de cambiar de computadora, espera a que tu nube termine de sincronizar. Si corriges la misma canción en las dos antes de eso, se queda la que llega al final y la otra pasa a "Versiones anteriores".

Hasta la 0.47 la app se llamaba Harmoscope, y esa carpeta también. Hasta la 0.41 las canciones estaban en la carpeta `Chord Maker` de tu usuario. La app lo pasa todo sola la primera vez que abre.
</details>

<details>
<summary><b>Cambiar a una versión nueva</b></summary>
<br>

Cuando hay una, la app lo dice encima de tus canciones, con el enlace para descargarla. Tus canciones, correcciones y modelos descargados se conservan. Cierra Lunody antes de cambiarla.

- **Windows y Linux:** en [Releases](https://github.com/EdgarConD/lunody/releases/latest), descarga "Source code (zip)", descomprímelo y copia lo que trae a tu carpeta de Lunody, aceptando reemplazar. Si la versión nueva necesita otros paquetes, los descarga al abrir.
- **Mac:** descarga el `.dmg` y arrastra Lunody a Aplicaciones, aceptando reemplazar.
</details>

### En el iPad o el teléfono

En la ventana de Lunody, activa "Permitir otros dispositivos de mi wifi" y apunta la cámara del iPad al código, o escribe la dirección que sale al lado. En Linux, `./iniciar.sh --lan` la muestra. Si Windows pregunta por el firewall, permite las redes privadas; si el Mac pregunta si aceptas conexiones entrantes, permítelas.

> [!NOTE]
> Mientras esté activado, cualquiera en tu red puede ver y cambiar tus canciones.

<details>
<summary><b>Cantar con el micrófono del iPad o del teléfono</b></summary>
<br>

Hace falta una conexión segura, porque los navegadores solo prestan el micrófono ahí. Al tocar el micrófono, la app te ofrece ir a ella. La primera vez Safari avisa que la conexión no es privada, porque el certificado lo hace tu propia computadora y nadie más responde por él: toca "Mostrar detalles" y luego "visitar este sitio web". Puede volver a avisar si tu computadora cambia de dirección en el wifi. Un teléfono administrado por una empresa puede no permitirlo; todo lo demás funciona igual.
</details>

### Desinstalar

En Windows, pulsa "Desinstalar" en la ventana de Lunody, o búscalo en Configuración, Aplicaciones. Quita el programa, Python y todo lo que descargó. Tus canciones se conservan, a menos que elijas borrarlas también; las de una carpeta que elegiste tú no se tocan.
En Mac, arrastra Lunody de Aplicaciones a la papelera; en Linux, borra la carpeta del programa. Tus canciones se quedan en su carpeta, por si quieres borrarla también.

<details>
<summary><b>Qué borra exactamente</b></summary>
<br>

Solo borra lo que es suyo: si guardaste algo más en la carpeta, se queda, y si la carpeta es un repositorio de git, también se queda el código. Una copia del programa de unos 100 KB hace el trabajo desde la carpeta temporal de Windows y ahí se queda hasta que Windows la limpie.
</details>

## Cómo se usa

1. **Añade** una canción: elige archivos, una carpeta entera o un enlace directo a un audio.
2. **Toca** encima mientras la hoja sigue la música. Clic en un compás para ir ahí, barra espaciadora para reproducir o pausar.
3. **Corrige** en pausa: clic en un pulso y escribe el acorde, o elige uno de los que ofrece la app.
4. **Pasa a Jazz** para oír la rearmonización y **exporta** la versión que prefieras.

Todo lo demás está en la [guía completa](docs/guia.md).

## Qué tan preciso es

Medido por pulso con 60 grabaciones de guitarra de [GuitarSet](https://zenodo.org/records/3371780), de tres guitarristas que no se usaron para entrenar:

| Acorde tocado | Mayor | Menor | 7 | m7b5 | maj7 | m7 | Todos |
|---|---|---|---|---|---|---|---|
| Escrito igual | 95 % | 91 % | 68 % | 61 % | 55 % | 44 % | 72 % |

La nota raíz es correcta el 84 % del tiempo. Los bajos, los acordes de paso, las notas de la voz y la letra tienen sus propias medidas y límites, contados en la [guía](docs/guia.md#qué-tan-preciso-es).

## Desarrollo

Lunody es el programa; chord-maker es el sistema de dentro, el que escucha la música y escribe los acordes (`chordmaker/`). El análisis y el servidor son Python, la interfaz es TypeScript con React (`frontend/`) y los programas que la abren son C# en Windows (`launcher/`) y Swift en Mac (`mac/`).

```
pip install -e ".[dev]"
pytest
python -m chordmaker --no-browser
```

Lo demás, desde la interfaz hasta los modelos, está en las [notas de desarrollo](docs/desarrollo.md).

## Créditos

- Acordes: [BTC](https://github.com/jayg996/BTC-ISMIR19), Park et al., ISMIR 2019 (MIT).
- Tipo de acorde (maj7, m7b5, dim, aug): red propia, entrenada con canciones generadas con el banco de sonidos FluidR3 (Frank Wen, MIT) y con [GuitarSet](https://zenodo.org/records/3371780), Xi et al., ISMIR 2018 (CC BY 4.0).
- Pulso y compases: [Beat This!](https://github.com/CPJKU/beat_this), Foscarin et al., ISMIR 2024, convertido por [beat-this-rs](https://github.com/danigb/beat-this-rs) (MIT).
- Voz separada de la música: [Spleeter](https://github.com/deezer/spleeter), Hennequin et al., [JOSS 2020](https://doi.org/10.21105/joss.02154) (MIT), convertido por [sherpa-onnx](https://huggingface.co/csukuangfj/sherpa-onnx-spleeter-2stems).
- Tono de la voz: [FCPE](https://github.com/CNChTu/FCPE) (MIT).
- Nota de quien canta en el micrófono: [SwiftF0](https://github.com/lars76/swift-f0), Lars Nieradzik (MIT).
- Letra: [Qwen3-ASR 1.7B](https://github.com/QwenLM/Qwen3-ASR) (Apache 2.0), convertido por [craigandrews](https://huggingface.co/craigandrews/qwen3-asr-1.7b-onnx-int4-merged). Momento de cada palabra: [Omnilingual ASR](https://github.com/facebookresearch/omnilingual-asr) CTC 300M (Apache 2.0), convertido por [OpenVoiceOS](https://huggingface.co/OpenVoiceOS-Model-Exports/omnilingual-asr-ctc-300m-onnx). Se descargan aparte.
- Lectura de audio y video: [FFmpeg](https://ffmpeg.org/) (GPL). No viene con el proyecto: lo descarga [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg) al instalar. La app de Mac lleva el suyo, hecho de su código sin las partes GPL (LGPL).
- Sonidos de los acordes: el piano de cola es [Salamander Grand Piano](https://freepats.zenvoid.org/Piano/acoustic-grand-piano.html), de Alexander Holm (CC BY 3.0); los demás salen del banco FluidR3, de Frank Wen (MIT).
- Tipografías: Archivo y Fredoka (OFL), DejaVu y [Noto Sans](https://github.com/notofonts/noto-cjk) (OFL), recortada al peso normal y a los caracteres necesarios.

El código de Lunody tiene licencia MIT. Las licencias de lo demás están en `licenses/`. Varios modelos aprendieron de música con derechos reservados o de datos que no permiten uso comercial; esa música no viene aquí, y el botón "Modelos" de la app cuenta lo que se sabe de cada uno.
