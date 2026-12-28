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

Tu música se queda en tu computadora: Lunody la escucha ahí, sin tarjeta gráfica y sin subirla a internet. Solo se conecta para buscar versiones nuevas y para descargar lo que le pidas.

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

<table>
  <tr>
    <td width="50%"><b>Versión jazz</b><br><img src="docs/images/jazz.es.png" alt="La misma canción en la versión jazz, con un diagrama de piano debajo de cada acorde" width="100%"></td>
    <td width="50%"><b>Vista Voz</b><br><img src="docs/images/voice.es.png" alt="La vista Voz: las notas que se cantan en grande, con la letra y los acordes debajo" width="100%"></td>
  </tr>
</table>

<sub>La canción de las capturas se escribió para este README.</sub>

## Instalar

**Windows 10 u 11**

1. [Descarga Lunody](https://github.com/EdgarConD/lunody/archive/refs/heads/main.zip) y descomprímelo.
2. Haz doble clic en `Lunody.exe`. La primera vez descarga lo que necesita (unos 190 MB).

Si Windows avisa que no conoce al editor, pulsa "Más información" y "Ejecutar de todas formas".

**Mac**

1. Descarga `Lunody.dmg` desde [Releases](https://github.com/EdgarConD/lunody/releases/latest), ábrelo y arrastra Lunody a Aplicaciones.
2. Ábrelo. La primera vez macOS lo bloquea: ve a Configuración (o Ajustes) del Sistema, Privacidad y seguridad, y pulsa "Abrir igualmente".

**Linux**

Con Python entre 3.10 y 3.14, [descarga Lunody](https://github.com/EdgarConD/lunody/archive/refs/heads/main.zip), descomprímelo y ejecuta `sh iniciar.sh` en su carpeta.

Basta una computadora con 8 GB de memoria. En la [guía de instalación](docs/instalar.md) están los requisitos y cómo usarlo en el iPad, compartir tus canciones entre computadoras, actualizar y desinstalar.

## Cómo se usa

1. **Añade** una canción: elige archivos, una carpeta entera o un enlace directo a un audio.
2. **Toca** encima mientras la hoja sigue la música. Clic en un compás para ir ahí, barra espaciadora para reproducir o pausar.
3. **Corrige** en pausa: clic en un pulso y escribe el acorde, o elige uno de los que ofrece la app.
4. **Pasa a Jazz** para oír la rearmonización y **exporta** la versión que prefieras.

Todo lo demás está en la [guía completa](docs/guia.md).

## Qué tan preciso es

En grabaciones de guitarra que no se usaron para entrenar, acierta la nota raíz el 84 % del tiempo y el acorde exacto el 72 %. Lo que más le cuesta son los bajos y los acordes de paso cortos. Todas las medidas están en la [guía](docs/guia.md#qué-tan-preciso-es).

## Desarrollo

El análisis es Python (`chordmaker/`), la interfaz es TypeScript con React (`frontend/`) y los programas que la abren son C# (`launcher/`) y Swift (`mac/`). Para empezar, mira las [notas de desarrollo](docs/desarrollo.md).

## Créditos y licencia

El código de Lunody tiene [licencia MIT](LICENSE). Usa BTC, Beat This!, Spleeter, FCPE, SwiftF0, Qwen3-ASR, Omnilingual ASR y FFmpeg, GuitarSet para entrenar, y los sonidos de Salamander Grand Piano y FluidR3. Varios modelos aprendieron de música con derechos de autor o de datos que no permiten el uso comercial. Los autores y las licencias están en los [créditos](docs/creditos.md).
