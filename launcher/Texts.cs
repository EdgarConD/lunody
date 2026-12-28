using System.Collections.Generic;
using System.Globalization;

namespace Lunody;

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
        ["Falta la carpeta de Lunody"] = ("The Lunody folder is missing", "找不到 Lunody 文件夹"),
        ["Este programa abre los archivos que tiene al lado. Déjalo en la carpeta de Lunody. Para tenerlo en el escritorio, crea un acceso directo."] =
            ("This program opens the files next to it. Leave it in the Lunody folder. To have it on the desktop, create a shortcut.",
             "这个程序要打开它旁边的文件，请把它留在 Lunody 文件夹里。如果想放在桌面上，请创建快捷方式。"),
        ["Antes de empezar"] = ("Before you start", "开始之前"),
        ["Lunody necesita descargar esto una sola vez, unos {0} MB:"] = ("Lunody needs to download this just once, about {0} MB:", "Lunody 需要下载以下内容，只需一次，约 {0} MB："),
        ["Python {0}, de sus autores (nuget.org)"] = ("Python {0}, from its authors (nuget.org)", "Python {0}，由其作者发布（nuget.org）"),
        ["Los paquetes que analizan el audio (pypi.org)"] = ("The packages that analyse the audio (pypi.org)", "分析音频所需的软件包（pypi.org）"),
        ["Todo queda dentro de esta carpeta, sin permisos de administrador. Se quita desde esta ventana o desde las aplicaciones de Windows."] =
            ("Everything stays inside this folder, with no administrator rights. You can remove it from this window or from the apps list of Windows.", "所有内容都保存在这个文件夹里，不需要管理员权限。可以在这个窗口或 Windows 的应用列表中卸载。"),
        ["Descargar y abrir"] = ("Download and open", "下载并打开"),
        ["Preparando Lunody"] = ("Getting Lunody ready", "正在准备 Lunody"),
        ["Actualizando lo que usa Lunody"] = ("Updating what Lunody uses", "正在更新 Lunody 所需的组件"),
        ["Solo pasa la primera vez."] = ("This only happens the first time.", "只有第一次需要这样做。"),
        ["Esta versión necesita revisar sus paquetes."] = ("This version needs to check its packages.", "这个版本需要检查软件包。"),
        ["Preparando el espacio de Lunody"] = ("Preparing a place for Lunody", "正在准备 Lunody 的环境"),
        ["Buscando los paquetes"] = ("Looking for the packages", "正在查找软件包"),
        ["Descargando Python {0}"] = ("Downloading Python {0}", "正在下载 Python {0}"),
        ["Descargando {0}"] = ("Downloading {0}", "正在下载 {0}"),
        ["Instalando los paquetes. Puede tardar un par de minutos"] = ("Installing the packages. It can take a couple of minutes", "正在安装软件包，可能需要几分钟"),
        ["La descarga de Python llegó dañada o no es la original. No se usó."] = ("The Python download arrived damaged or is not the original. It was not used.", "下载的 Python 已损坏或不是原版，未使用。"),
        ["La instalación se detuvo (código {0}). Suele ser por la conexión a internet."] = ("The installation stopped (code {0}). It is usually the internet connection.", "安装已停止（代码 {0}），通常是网络连接的问题。"),
        ["Cancelar"] = ("Cancel", "取消"),
        ["Abriendo Lunody"] = ("Opening Lunody", "正在打开 Lunody"),
        ["Lunody está abierto"] = ("Lunody is open", "Lunody 已打开"),
        ["Abrir en el navegador"] = ("Open in the browser", "在浏览器中打开"),
        ["Copiar"] = ("Copy", "复制"),
        ["Copiado"] = ("Copied", "已复制"),
        ["Explicación"] = ("Explanation", "说明"),
        ["Tu iPad o tu teléfono abren Lunody en su navegador, con las mismas canciones."] =
            ("Your iPad or phone opens Lunody in its browser, with the same songs.", "iPad 或手机可以在浏览器中打开 Lunody，使用同样的歌曲。"),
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
        ["Al cerrar esta ventana, Lunody se apaga."] = ("Closing this window turns Lunody off.", "关闭这个窗口后，Lunody 会停止运行。"),
        ["Idioma"] = ("Language", "语言"),
        ["Apoyar Lunody en Ko-fi"] = ("Support Lunody on Ko-fi", "在 Ko-fi 上支持 Lunody"),
        ["Tus canciones"] = ("Your songs", "你的歌曲"),
        ["Se están copiando. Puedes seguir usando Lunody."] = ("They are being copied. You can go on using Lunody.", "正在复制，你可以继续使用 Lunody。"),
        ["No se pudieron copiar. Siguen donde estaban, en:"] = ("They could not be copied. They are still where they were, in:", "无法复制。歌曲仍在原来的位置："),
        ["Elegir otra carpeta"] = ("Choose another folder", "选择其他文件夹"),
        ["Tus canciones ya están en esa carpeta:"] = ("Your songs are already in that folder:", "你的歌曲已经在这个文件夹里："),
        ["Esa carpeta es de Lunody o está dentro de la de tus canciones:"] = ("That folder belongs to Lunody or is inside the one of your songs:", "这个文件夹属于 Lunody，或在歌曲文件夹里面："),
        ["No hay espacio ahí para copiar tus canciones, que ocupan {0} MB:"] = ("There is no room there to copy your songs, which take {0} MB:", "那里的空间不足，歌曲共 {0} MB："),
        ["No se puede escribir en esa carpeta:"] = ("That folder cannot be written to:", "无法写入这个文件夹："),
        ["Se guardarán en:"] = ("They will be kept in:", "将保存到："),
        ["Se copian las que tienes ahora: {0}, con {1} MB."] = ("The ones you have now are copied: {0}, with {1} MB.", "将复制现有的歌曲：{0} 首，共 {1} MB。"),
        ["Tus canciones se quedan también donde están ahora."] = ("Your songs also stay where they are now.", "现在的位置也会保留这些歌曲。"),
        ["Ahí ya hay canciones de Lunody: {0}. Se juntan con las tuyas."] = ("There are already Lunody songs there: {0}. They join yours.", "那里已有 Lunody 歌曲：{0} 首，会与你的歌曲合并。"),
        ["Si es una carpeta de tu nube, elige la misma en tu otra computadora cuando termine de sincronizar."] = ("If it is a folder of your cloud, choose the same one on your other computer when it finishes syncing.", "如果这是云盘文件夹，请等同步完成后，在另一台电脑上选择同一个文件夹。"),
        ["Usar esta carpeta"] = ("Use this folder", "使用这个文件夹"),
        ["Abrir carpeta"] = ("Open folder", "打开文件夹"),
        ["Cambiar carpeta"] = ("Change folder", "更改文件夹"),
        ["Volver a la de siempre"] = ("Go back to the usual one", "恢复默认文件夹"),
        ["Si eliges una carpeta de iCloud, Google Drive u OneDrive, las tendrás también en tus otras computadoras."] = ("If you choose a folder of iCloud, Google Drive or OneDrive, you will also have them on your other computers.", "如果选择 iCloud、Google Drive 或 OneDrive 的文件夹，在其他电脑上也能使用这些歌曲。"),
        ["Borrar la copia anterior ({0} MB)"] = ("Delete the earlier copy ({0} MB)", "删除旧副本（{0} MB）"),
        ["Elige dónde guardar tus canciones"] = ("Choose where to keep your songs", "选择保存歌曲的位置"),
        ["Se borra la copia anterior para siempre. Tus canciones siguen en {0}. ¿Borrar la copia?"] = ("The earlier copy is deleted for good. Your songs are still in {0}. Delete the copy?", "旧副本会被永久删除。你的歌曲仍在 {0}。要删除副本吗？"),
        ["No se encuentra la carpeta de tus canciones"] = ("The folder of your songs cannot be found", "找不到你的歌曲文件夹"),
        ["Comprueba que el disco esté conectado o que el programa de tu nube esté abierto. Lunody no ha borrado nada."] = ("Check that the disk is connected or that the program of your cloud is open. Lunody has not deleted anything.", "请检查磁盘是否已连接，或云盘程序是否已打开。Lunody 没有删除任何内容。"),
        ["Lo que hay en la carpeta que elegiste para tus canciones no se toca:"] = ("What is in the folder you chose for your songs is not touched:", "你为歌曲选择的文件夹不受影响："),
        ["Canciones"] = ("Songs", "歌曲"),
        ["Modelos y créditos"] = ("Models and credits", "模型与致谢"),
        ["Licencias"] = ("Licences", "许可证"),
        ["Código"] = ("Code", "源代码"),
        ["Desinstalar"] = ("Uninstall", "卸载"),
        ["Desinstalar Lunody"] = ("Uninstall Lunody", "卸载 Lunody"),
        ["Se borra el programa, con Python y todo lo que descargó, de esta carpeta:"] = ("The program is deleted from this folder, with Python and everything it downloaded:", "将从以下文件夹中删除程序、Python 以及所有下载的内容："),
        ["Se borra lo que el programa descargó en esta carpeta. El código se queda, porque es un repositorio de git:"] =
            ("What the program downloaded in this folder is deleted. The code stays, because it is a git repository:", "将删除程序在这个文件夹中下载的内容。由于它是一个 git 仓库，代码会保留："),
        ["Son {0} MB."] = ("It is {0} MB.", "共 {0} MB。"),
        ["Borrar también mis canciones ({0})"] = ("Delete my songs too ({0})", "同时删除我的歌曲（{0}）"),
        ["Se conservan, con los acordes que corregiste, y vuelven a aparecer si instalas Lunody otra vez."] =
            ("They are kept, with the chords you corrected, and come back if you install Lunody again.", "歌曲和你修改过的和弦都会保留，重新安装 Lunody 后会再次出现。"),
        ["Se borran para siempre, con los acordes que corregiste. No se pueden recuperar."] = ("They are deleted for good, with the chords you corrected. They cannot be recovered.", "歌曲和你修改过的和弦会被永久删除，无法恢复。"),
        ["Desinstalando Lunody"] = ("Uninstalling Lunody", "正在卸载 Lunody"),
        ["Lunody se desinstaló"] = ("Lunody was uninstalled", "Lunody 已卸载"),
        ["Gracias por usarlo."] = ("Thank you for using it.", "感谢使用。"),
        ["Tus canciones siguen en:"] = ("Your songs are still in:", "你的歌曲仍保存在："),
        ["Cerrar"] = ("Close", "关闭"),
        ["No se pudo quitar todo"] = ("Not everything could be removed", "未能全部删除"),
        ["Lunody ya estaba abierto"] = ("Lunody was already open", "Lunody 已经在运行"),
        ["Puedes usarlo así. Para manejarlo desde aquí, cierra la otra ventana de Lunody y pulsa \"Volver a intentarlo\"."] =
            ("You can use it as it is. To handle it from here, close the other Lunody window and press \"Try again\".", "可以直接使用。如果想在这里管理，请关闭另一个 Lunody 窗口，再点“重试”。"),
        ["No se pudo abrir Lunody"] = ("Lunody could not be opened", "无法打开 Lunody"),
        ["Otro programa ya usa su dirección, {0}. Ciérralo y vuelve a intentarlo."] = ("Another program already uses its address, {0}. Close it and try again.", "另一个程序占用了它的地址 {0}。请关闭该程序后重试。"),
        ["Lunody se detuvo sin avisar."] = ("Lunody stopped without warning.", "Lunody 意外停止。"),
        ["No se pudo preparar Lunody"] = ("Lunody could not be made ready", "无法完成 Lunody 的准备"),
        ["Volver a intentarlo"] = ("Try again", "重试"),
        ["Ver detalles"] = ("Show details", "查看详情"),
        ["Ocultar detalles"] = ("Hide details", "隐藏详情"),
        ["Reportar un problema"] = ("Report a problem", "反馈问题"),
        ["Se abre GitHub con la versión de Lunody, la de Windows y el final de los detalles. Nadie lo ve hasta que lo publiques ahí, con una cuenta gratuita. Los detalles completos se copian, por si los quieres pegar. ¿Continuar?"] =
            ("GitHub opens with the version of Lunody, the one of Windows and the end of the details. Nobody sees it until you publish it there, with a free account. The complete details are copied, in case you want to paste them. Continue?",
             "将打开 GitHub，并填入 Lunody 和 Windows 的版本以及详情的末尾部分。在你用免费账号发布之前，没有人能看到。完整的详情会被复制，方便你粘贴。要继续吗？"),
        ["No hay espacio en el disco para preparar Lunody: hacen falta {0} GB libres y quedan {1}."] =
            ("There is no room on the disk to get Lunody ready: it needs {0} GB free and there are {1}.", "磁盘空间不足，无法准备 Lunody：需要 {0} GB 可用空间，目前只有 {1} GB。"),
        ["El disco se llenó. Libera espacio y vuelve a intentarlo."] = ("The disk filled up. Free up some space and try again.", "磁盘已满。请释放一些空间，然后重试。"),
        ["No se pudo descargar Python de nuget.org. Comprueba tu conexión a internet y vuelve a intentarlo."] =
            ("Python could not be downloaded from nuget.org. Check your internet connection and try again.", "无法从 nuget.org 下载 Python。请检查网络连接，然后重试。"),
        ["Copiar detalles"] = ("Copy details", "复制详情"),
        ["Hay una canción en proceso. Si cierras, se detiene. ¿Cerrar Lunody?"] = ("A song is being processed. If you close, it stops. Close Lunody?", "有一首歌曲正在处理，关闭后会中断。要关闭 Lunody 吗？"),
        ["Hay {0} canciones en proceso. Si cierras, se detienen. ¿Cerrar Lunody?"] = ("{0} songs are being processed. If you close, they stop. Close Lunody?", "有 {0} 首歌曲正在处理，关闭后会中断。要关闭 Lunody 吗？"),
    };
}
