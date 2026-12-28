# Instalar Lunody

**Español** · [English](install.en.md) · [简体中文](install.zh-CN.md) · [Volver al inicio](../README.es.md)

Todo se procesa en tu computadora, sin tarjeta gráfica y sin subir la música a internet. Solo se conecta si le pides una canción desde un enlace o cuando descarga algo que necesita, como los modelos de la letra, y antes te lo dice. Al abrir también pregunta a GitHub si hay una versión nueva, sin enviar nada tuyo.

## Qué computadora hace falta

No necesitas tarjeta gráfica ni una computadora potente. Los modelos son pequeños y funcionan con el procesador normal:

| | Mínimo | Recomendado |
|---|---|---|
| Tarjeta gráfica | No hace falta | No hace falta |
| Memoria (RAM) | 8 GB | 16 GB |
| Procesador | Intel o AMD de 64 bits con 2 núcleos, o cualquier chip Apple | 4 núcleos o más |
| Sistema | Windows 10 u 11, macOS 14 (chip Apple) o 13 (Intel), o Linux | El mismo |
| Disco | 1 GB | 3.1 GB, para que la app también pueda escribir la letra |

Sacar los acordes de una canción de cuatro minutos tardó unos 4 segundos en una PC de escritorio con Ryzen 5 8600G, 7 en una MacBook Air M1 con 8 GB y 11 en una laptop con Ryzen 5 5500U y 8 GB. La primera canción después de instalar tarda más, a veces un par de minutos, porque la app se prepara.

## Instalarlo

- **Windows 10 u 11:** descarga el proyecto en el botón verde **Code**, "Download ZIP", descomprímelo y haz doble clic en `Lunody.exe`. La primera vez dice qué va a descargar (unos 190 MB: Python y los paquetes que analizan el audio) y lo guarda dentro de esa misma carpeta, sin permisos de administrador. Cuando está listo, "Abrir en el navegador" abre la app. Lunody sigue encendido mientras esa ventana esté abierta.
- **Mac:** descarga `Lunody.dmg` desde [Releases](https://github.com/EdgarConD/lunody/releases/latest), ábrelo y arrastra Lunody a Aplicaciones. Lleva dentro todo lo que necesita y sirve para Macs con chip Apple (macOS 14 o posterior) y con Intel (macOS 13 o posterior). La primera vez hay que darle permiso, como se explica abajo.
- **Linux:** instala Python entre 3.10 y 3.14, descarga el proyecto como en Windows, abre una terminal en su carpeta y escribe `sh iniciar.sh`. La primera vez descarga los paquetes; después abre la app en el navegador.

En la computadora la dirección es <http://127.0.0.1:8765>.

`Lunody.exe` tiene que quedarse en su carpeta, porque abre los archivos que tiene al lado; para tenerlo en el escritorio, crea un acceso directo. No lleva firma digital, así que Windows puede avisar que no conoce al editor. Su código está en `launcher/`.

## La primera vez en un Mac

La app no está registrada con Apple, porque eso cuesta 99 dólares al año, así que el Mac no la abre a la primera:

1. Haz doble clic en Lunody. Sale un aviso de que Apple no pudo comprobarla: ciérralo, sin moverla a la papelera.
2. Abre Configuración (o Ajustes) del Sistema, Privacidad y seguridad, baja hasta el final y pulsa "Abrir igualmente".
3. Confírmalo con tu contraseña. Ya no lo vuelve a preguntar.

Su código está en `mac/`.

## Dónde se guardan tus canciones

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

## Cambiar a una versión nueva

Cuando hay una, la app lo dice encima de tus canciones, con el enlace para descargarla. Tus canciones, correcciones y modelos descargados se conservan. Cierra Lunody antes de cambiarla.

- **Windows y Linux:** en [Releases](https://github.com/EdgarConD/lunody/releases/latest), descarga "Source code (zip)", descomprímelo y copia lo que trae a tu carpeta de Lunody, aceptando reemplazar. Si la versión nueva necesita otros paquetes, los descarga al abrir.
- **Mac:** descarga el `.dmg` y arrastra Lunody a Aplicaciones, aceptando reemplazar.

## En el iPad o el teléfono

En la ventana de Lunody, activa "Permitir otros dispositivos de mi wifi" y apunta la cámara del iPad al código, o escribe la dirección que sale al lado. En Linux, `./iniciar.sh --lan` la muestra. Si Windows pregunta por el firewall, permite las redes privadas; si el Mac pregunta si aceptas conexiones entrantes, permítelas.

> [!NOTE]
> Mientras esté activado, cualquiera en tu red puede ver y cambiar tus canciones.

### Cantar con el micrófono del iPad o del teléfono

Hace falta una conexión segura, porque los navegadores solo prestan el micrófono ahí. Al tocar el micrófono, la app te ofrece ir a ella. La primera vez Safari avisa que la conexión no es privada, porque el certificado lo hace tu propia computadora y nadie más responde por él: toca "Mostrar detalles" y luego "visitar este sitio web". Puede volver a avisar si tu computadora cambia de dirección en el wifi. Un teléfono administrado por una empresa puede no permitirlo; todo lo demás funciona igual.

## Desinstalar

En Windows, pulsa "Desinstalar" en la ventana de Lunody, o búscalo en Configuración, Aplicaciones. Quita el programa, Python y todo lo que descargó. Tus canciones se conservan, a menos que elijas borrarlas también; las de una carpeta que elegiste tú no se tocan.
En Mac, arrastra Lunody de Aplicaciones a la papelera; en Linux, borra la carpeta del programa. Tus canciones se quedan en su carpeta, por si quieres borrarla también.

### Qué borra exactamente

Solo borra lo que es suyo: si guardaste algo más en la carpeta, se queda, y si la carpeta es un repositorio de git, también se queda el código. Una copia del programa de unos 100 KB hace el trabajo desde la carpeta temporal de Windows y ahí se queda hasta que Windows la limpie.
