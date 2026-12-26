using System.Collections.Generic;
using System.Globalization;

namespace Harmoscope;

/// <summary>The window in the language the person chose, or the one of Windows, or English. As in the rest of the app, the code has its texts in Spanish.</summary>
static class Texts
{
    /// <summary>Each one by its own name, as in translate.ts.</summary>
    public static readonly Dictionary<string, string> Languages = new() { ["es"] = "Español", ["en"] = "English", ["zh"] = "中文" };

    static string language = Known(Settings.Language) ?? Known(CultureInfo.CurrentUICulture.TwoLetterISOLanguageName) ?? "en";
    public static string Language { get => language; set => language = Known(value) ?? language; }
    static string? Known(string? one) => one != null && Languages.ContainsKey(one) ? one : null;

    public static bool Chinese => Language == "zh";

    public static string T(string text, params object[] values)
    {
        var said = Language == "es" ? text : Chinese ? Said[text].Chinese : Said[text].English;
        return values.Length == 0 ? said : string.Format(said, values);
    }

    static readonly Dictionary<string, (string English, string Chinese)> Said = new()
    {
        ["Falta la carpeta de Harmoscope"] = ("The Harmoscope folder is missing", "找不到 Harmoscope 文件夹"),
        ["Este programa abre los archivos que tiene al lado. Déjalo en la carpeta de Harmoscope. Para tenerlo en el escritorio, crea un acceso directo."] =
            ("This program opens the files next to it. Leave it in the Harmoscope folder. To have it on the desktop, create a shortcut.",
             "这个程序要打开它旁边的文件，请把它留在 Harmoscope 文件夹里。如果想放在桌面上，请创建快捷方式。"),
        ["Antes de empezar"] = ("Before you start", "开始之前"),
        ["Harmoscope necesita descargar esto una sola vez, unos {0} MB:"] = ("Harmoscope needs to download this just once, about {0} MB:", "Harmoscope 需要下载以下内容，只需一次，约 {0} MB："),
        ["Python {0}, de sus autores (nuget.org)"] = ("Python {0}, from its authors (nuget.org)", "Python {0}，由其作者发布（nuget.org）"),
        ["Los paquetes que analizan el audio (pypi.org)"] = ("The packages that analyse the audio (pypi.org)", "分析音频所需的软件包（pypi.org）"),
        ["Todo queda dentro de esta carpeta, sin permisos de administrador. Se quita desde esta ventana o desde las aplicaciones de Windows."] =
            ("Everything stays inside this folder, with no administrator rights. You can remove it from this window or from the apps list of Windows.", "所有内容都保存在这个文件夹里，不需要管理员权限。可以在这个窗口或 Windows 的应用列表中卸载。"),
        ["Descargar y abrir"] = ("Download and open", "下载并打开"),
        ["Preparando Harmoscope"] = ("Getting Harmoscope ready", "正在准备 Harmoscope"),
        ["Actualizando lo que usa Harmoscope"] = ("Updating what Harmoscope uses", "正在更新 Harmoscope 所需的组件"),
        ["Solo pasa la primera vez."] = ("This only happens the first time.", "只有第一次需要这样做。"),
        ["Esta versión necesita revisar sus paquetes."] = ("This version needs to check its packages.", "这个版本需要检查软件包。"),
        ["Preparando el espacio de Harmoscope"] = ("Preparing a place for Harmoscope", "正在准备 Harmoscope 的环境"),
        ["Buscando los paquetes"] = ("Looking for the packages", "正在查找软件包"),
        ["Descargando Python {0}"] = ("Downloading Python {0}", "正在下载 Python {0}"),
        ["Descargando {0}"] = ("Downloading {0}", "正在下载 {0}"),
        ["Instalando los paquetes. Puede tardar un par de minutos"] = ("Installing the packages. It can take a couple of minutes", "正在安装软件包，可能需要几分钟"),
        ["La descarga de Python llegó dañada o no es la original. No se usó."] = ("The Python download arrived damaged or is not the original. It was not used.", "下载的 Python 已损坏或不是原版，未使用。"),
        ["La instalación se detuvo (código {0}). Suele ser por la conexión a internet."] = ("The installation stopped (code {0}). It is usually the internet connection.", "安装已停止（代码 {0}），通常是网络连接的问题。"),
        ["Cancelar"] = ("Cancel", "取消"),
        ["Abriendo Harmoscope"] = ("Opening Harmoscope", "正在打开 Harmoscope"),
        ["Harmoscope está abierto"] = ("Harmoscope is open", "Harmoscope 已打开"),
        ["Abrir en el navegador"] = ("Open in the browser", "在浏览器中打开"),
        ["Copiar"] = ("Copy", "复制"),
        ["Copiado"] = ("Copied", "已复制"),
        ["En el iPad u otro dispositivo"] = ("On your iPad or another device", "在 iPad 或其他设备上"),
        ["Permitir otros dispositivos de mi wifi"] = ("Allow other devices on my Wi-Fi", "允许同一 Wi-Fi 中的其他设备"),
        ["Mientras esté activado, cualquiera en tu wifi puede ver y cambiar tus canciones."] =
            ("While this is on, anyone on your Wi-Fi can see and change your songs.", "开启期间，同一 Wi-Fi 中的任何人都能查看和修改你的歌曲。"),
        ["Con el mismo wifi, apunta la cámara al código o escribe en el navegador:"] =
            ("On the same Wi-Fi, point the camera at the code or type this in the browser:", "连接同一个 Wi-Fi，用相机扫描二维码，或在浏览器中输入："),
        ["No hay conexión segura, así que el micrófono no funcionará en otros dispositivos. Lo demás sí."] =
            ("There is no secure connection, so the microphone will not work on other devices. Everything else will.", "无法建立安全连接，因此其他设备上不能使用麦克风，其余功能正常。"),
        ["Si Windows pregunta por el firewall, permite las redes privadas."] = ("If Windows asks about the firewall, allow private networks.", "如果 Windows 弹出防火墙提示，请允许专用网络。"),
        ["No se encontró ninguna red. Conecta la computadora al wifi y vuelve a activarlo."] =
            ("No network was found. Connect the computer to the Wi-Fi and turn this on again.", "未找到网络。请将电脑连接到 Wi-Fi，然后重新开启。"),
        ["¿No abre?"] = ("It does not open?", "打不开？"),
        ["Tu computadora está en más de una red. Prueba con:"] = ("Your computer is on more than one network. Try:", "你的电脑连接了多个网络，请试试："),
        ["Al cerrar esta ventana, Harmoscope se apaga."] = ("Closing this window turns Harmoscope off.", "关闭这个窗口后，Harmoscope 会停止运行。"),
        ["Idioma"] = ("Language", "语言"),
        ["Apoyar Harmoscope en Ko-fi"] = ("Support Harmoscope on Ko-fi", "在 Ko-fi 上支持 Harmoscope"),
        ["Canciones"] = ("Songs", "歌曲"),
        ["Modelos y créditos"] = ("Models and credits", "模型与致谢"),
        ["Licencias"] = ("Licences", "许可证"),
        ["Código"] = ("Code", "源代码"),
        ["Desinstalar"] = ("Uninstall", "卸载"),
        ["Desinstalar Harmoscope"] = ("Uninstall Harmoscope", "卸载 Harmoscope"),
        ["Se borra el programa, con Python y todo lo que descargó, de esta carpeta:"] = ("The program is deleted from this folder, with Python and everything it downloaded:", "将从以下文件夹中删除程序、Python 以及所有下载的内容："),
        ["Se borra lo que el programa descargó en esta carpeta. El código se queda, porque es un repositorio de git:"] =
            ("What the program downloaded in this folder is deleted. The code stays, because it is a git repository:", "将删除程序在这个文件夹中下载的内容。由于它是一个 git 仓库，代码会保留："),
        ["Son {0} MB."] = ("It is {0} MB.", "共 {0} MB。"),
        ["Borrar también mis canciones ({0})"] = ("Delete my songs too ({0})", "同时删除我的歌曲（{0}）"),
        ["Se conservan, con los acordes que corregiste, y vuelven a aparecer si instalas Harmoscope otra vez."] =
            ("They are kept, with the chords you corrected, and come back if you install Harmoscope again.", "歌曲和你修改过的和弦都会保留，重新安装 Harmoscope 后会再次出现。"),
        ["Se borran para siempre, con los acordes que corregiste. No se pueden recuperar."] = ("They are deleted for good, with the chords you corrected. They cannot be recovered.", "歌曲和你修改过的和弦会被永久删除，无法恢复。"),
        ["Desinstalando Harmoscope"] = ("Uninstalling Harmoscope", "正在卸载 Harmoscope"),
        ["Harmoscope se desinstaló"] = ("Harmoscope was uninstalled", "Harmoscope 已卸载"),
        ["Gracias por usarlo."] = ("Thank you for using it.", "感谢使用。"),
        ["Tus canciones siguen en:"] = ("Your songs are still in:", "你的歌曲仍保存在："),
        ["Cerrar"] = ("Close", "关闭"),
        ["No se pudo quitar todo"] = ("Not everything could be removed", "未能全部删除"),
        ["Harmoscope ya estaba abierto"] = ("Harmoscope was already open", "Harmoscope 已经在运行"),
        ["Puedes usarlo así. Para manejarlo desde aquí, cierra la otra ventana de Harmoscope y pulsa \"Volver a intentarlo\"."] =
            ("You can use it as it is. To handle it from here, close the other Harmoscope window and press \"Try again\".", "可以直接使用。如果想在这里管理，请关闭另一个 Harmoscope 窗口，再点“重试”。"),
        ["No se pudo abrir Harmoscope"] = ("Harmoscope could not be opened", "无法打开 Harmoscope"),
        ["Otro programa ya usa su dirección, {0}. Ciérralo y vuelve a intentarlo."] = ("Another program already uses its address, {0}. Close it and try again.", "另一个程序占用了它的地址 {0}。请关闭该程序后重试。"),
        ["Harmoscope se detuvo sin avisar."] = ("Harmoscope stopped without warning.", "Harmoscope 意外停止。"),
        ["No se pudo preparar Harmoscope"] = ("Harmoscope could not be made ready", "无法完成 Harmoscope 的准备"),
        ["Volver a intentarlo"] = ("Try again", "重试"),
        ["Ver detalles"] = ("Show details", "查看详情"),
        ["Ocultar detalles"] = ("Hide details", "隐藏详情"),
        ["Copiar detalles"] = ("Copy details", "复制详情"),
        ["Hay una canción en proceso. Si cierras, se detiene. ¿Cerrar Harmoscope?"] = ("A song is being processed. If you close, it stops. Close Harmoscope?", "有一首歌曲正在处理，关闭后会中断。要关闭 Harmoscope 吗？"),
        ["Hay {0} canciones en proceso. Si cierras, se detienen. ¿Cerrar Harmoscope?"] = ("{0} songs are being processed. If you close, they stop. Close Harmoscope?", "有 {0} 首歌曲正在处理，关闭后会中断。要关闭 Harmoscope 吗？"),
    };
}
