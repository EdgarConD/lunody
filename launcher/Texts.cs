using System.Collections.Generic;
using System.Globalization;

namespace Harmoscope;

/// <summary>The window in the language of Windows. As in the rest of the app, the code has its texts in Spanish. Without that language, English.</summary>
static class Texts
{
    static readonly string Language = CultureInfo.CurrentUICulture.TwoLetterISOLanguageName;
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
        ["Todo queda dentro de esta carpeta, sin permisos de administrador. Para quitarlo, borra la carpeta: tus canciones están en otra."] =
            ("Everything stays inside this folder, with no administrator rights. To remove it, delete the folder: your songs are in another one.", "所有内容都保存在这个文件夹里，不需要管理员权限。删除文件夹即可卸载，你的歌曲保存在另一个文件夹中。"),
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
        ["La primera vez, Safari avisa que no conoce la página. Toca \"Mostrar detalles\" y luego \"visitar este sitio web\"."] =
            ("The first time, Safari warns that it does not know the page. Tap \"Show Details\" and then \"visit this website\".", "第一次打开时，Safari 会提示不认识这个页面。请点“显示详细信息”，再点“访问此网站”。"),
        ["No hay conexión segura, así que el micrófono no funcionará en otros dispositivos. Lo demás sí."] =
            ("There is no secure connection, so the microphone will not work on other devices. Everything else will.", "无法建立安全连接，因此其他设备上不能使用麦克风，其余功能正常。"),
        ["Si Windows pregunta por el firewall, permite las redes privadas."] = ("If Windows asks about the firewall, allow private networks.", "如果 Windows 弹出防火墙提示，请允许专用网络。"),
        ["No se encontró ninguna red. Conecta la computadora al wifi y vuelve a activarlo."] =
            ("No network was found. Connect the computer to the Wi-Fi and turn this on again.", "未找到网络。请将电脑连接到 Wi-Fi，然后重新开启。"),
        ["¿No abre?"] = ("It does not open?", "打不开？"),
        ["Tu computadora está en más de una red. Prueba con:"] = ("Your computer is on more than one network. Try:", "你的电脑连接了多个网络，请试试："),
        ["Al cerrar esta ventana, Harmoscope se apaga."] = ("Closing this window turns Harmoscope off.", "关闭这个窗口后，Harmoscope 会停止运行。"),
        ["Carpeta de canciones"] = ("Songs folder", "歌曲文件夹"),
        ["Código en GitHub"] = ("Code on GitHub", "GitHub 源代码"),
        ["Donar en Ko-fi"] = ("Donate on Ko-fi", "在 Ko-fi 上捐赠"),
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
