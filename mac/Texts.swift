import Foundation

/// The window in the language the person chose, or the one of the Mac, or English. As in the rest of the app, the code has its texts in Spanish.
enum Texts {
    /// Each one by its own name, as in translate.ts.
    static let languages = [("es", "Español"), ("en", "English"), ("zh", "中文")]

    static var language = known(UserDefaults.standard.string(forKey: "language")) ?? known(Locale.preferredLanguages.first) ?? "en" {
        didSet { UserDefaults.standard.set(language, forKey: "language") }
    }

    /// Tags look like zh-Hans-CN.
    private static func known(_ tag: String?) -> String? { languages.first { $0.0 == tag?.prefix { $0 != "-" }.lowercased() }?.0 }

    static let said: [String: (en: String, zh: String)] = [
        "Cancelar":
            ("Cancel", "取消"),
        "Abriendo Harmoscope":
            ("Opening Harmoscope", "正在打开 Harmoscope"),
        "Harmoscope está abierto":
            ("Harmoscope is open", "Harmoscope 已打开"),
        "Abrir en el navegador":
            ("Open in the browser", "在浏览器中打开"),
        "Copiar":
            ("Copy", "复制"),
        "Copiado":
            ("Copied", "已复制"),
        "Explicación":
            ("Explanation", "说明"),
        "Tu iPad o tu teléfono abren Harmoscope en su navegador, con las mismas canciones.":
            ("Your iPad or phone opens Harmoscope in its browser, with the same songs.", "iPad 或手机可以在浏览器中打开 Harmoscope，使用同样的歌曲。"),
        "Permitir otros dispositivos de mi wifi":
            ("Allow other devices on my Wi-Fi", "允许同一 Wi-Fi 中的其他设备"),
        "Mientras esté activado, cualquiera en tu wifi puede ver y cambiar tus canciones.":
            ("While this is on, anyone on your Wi-Fi can see and change your songs.", "开启期间，同一 Wi-Fi 中的任何人都能查看和修改你的歌曲。"),
        "Con el mismo wifi, apunta la cámara al código o escribe en el navegador:":
            ("On the same Wi-Fi, point the camera at the code or type this in the browser:", "连接同一个 Wi-Fi，用相机扫描二维码，或在浏览器中输入："),
        "No hay conexión segura, así que el micrófono no funcionará en otros dispositivos. Lo demás sí.":
            ("There is no secure connection, so the microphone will not work on other devices. Everything else will.", "无法建立安全连接，因此其他设备上不能使用麦克风，其余功能正常。"),
        "No se encontró ninguna red. Conecta la computadora al wifi y vuelve a activarlo.":
            ("No network was found. Connect the computer to the Wi-Fi and turn this on again.", "未找到网络。请将电脑连接到 Wi-Fi，然后重新开启。"),
        "¿No abre?":
            ("It does not open?", "打不开？"),
        "Tu computadora está en más de una red. Prueba con:":
            ("Your computer is on more than one network. Try:", "你的电脑连接了多个网络，请试试："),
        "Al cerrar esta ventana, Harmoscope se apaga.":
            ("Closing this window turns Harmoscope off.", "关闭这个窗口后，Harmoscope 会停止运行。"),
        "Idioma":
            ("Language", "语言"),
        "Apoyar Harmoscope en Ko-fi":
            ("Support Harmoscope on Ko-fi", "在 Ko-fi 上支持 Harmoscope"),
        "Tus canciones":
            ("Your songs", "你的歌曲"),
        "Se están copiando. Puedes seguir usando Harmoscope.":
            ("They are being copied. You can go on using Harmoscope.", "正在复制，你可以继续使用 Harmoscope。"),
        "No se pudieron copiar. Siguen donde estaban, en:":
            ("They could not be copied. They are still where they were, in:", "无法复制。歌曲仍在原来的位置："),
        "Elegir otra carpeta":
            ("Choose another folder", "选择其他文件夹"),
        "Tus canciones ya están en esa carpeta:":
            ("Your songs are already in that folder:", "你的歌曲已经在这个文件夹里："),
        "Esa carpeta es de Harmoscope o está dentro de la de tus canciones:":
            ("That folder belongs to Harmoscope or is inside the one of your songs:", "这个文件夹属于 Harmoscope，或在歌曲文件夹里面："),
        "No hay espacio ahí para copiar tus canciones, que ocupan {0} MB:":
            ("There is no room there to copy your songs, which take {0} MB:", "那里的空间不足，歌曲共 {0} MB："),
        "No se puede escribir en esa carpeta:":
            ("That folder cannot be written to:", "无法写入这个文件夹："),
        "Se guardarán en:":
            ("They will be kept in:", "将保存到："),
        "Se copian las que tienes ahora: {0}, con {1} MB.":
            ("The ones you have now are copied: {0}, with {1} MB.", "将复制现有的歌曲：{0} 首，共 {1} MB。"),
        "Tus canciones se quedan también donde están ahora.":
            ("Your songs also stay where they are now.", "现在的位置也会保留这些歌曲。"),
        "Ahí ya hay canciones de Harmoscope: {0}. Se juntan con las tuyas.":
            ("There are already Harmoscope songs there: {0}. They join yours.", "那里已有 Harmoscope 歌曲：{0} 首，会与你的歌曲合并。"),
        "Si es una carpeta de tu nube, elige la misma en tu otra computadora cuando termine de sincronizar.":
            ("If it is a folder of your cloud, choose the same one on your other computer when it finishes syncing.", "如果这是云盘文件夹，请等同步完成后，在另一台电脑上选择同一个文件夹。"),
        "Usar esta carpeta":
            ("Use this folder", "使用这个文件夹"),
        "Abrir carpeta":
            ("Open folder", "打开文件夹"),
        "Cambiar carpeta":
            ("Change folder", "更改文件夹"),
        "Volver a la de siempre":
            ("Go back to the usual one", "恢复默认文件夹"),
        "Si eliges una carpeta de iCloud, Google Drive u OneDrive, las tendrás también en tus otras computadoras.":
            ("If you choose a folder of iCloud, Google Drive or OneDrive, you will also have them on your other computers.", "如果选择 iCloud、Google Drive 或 OneDrive 的文件夹，在其他电脑上也能使用这些歌曲。"),
        "Borrar la copia anterior ({0} MB)":
            ("Delete the earlier copy ({0} MB)", "删除旧副本（{0} MB）"),
        "Elige dónde guardar tus canciones":
            ("Choose where to keep your songs", "选择保存歌曲的位置"),
        "Se borra la copia anterior para siempre. Tus canciones siguen en {0}. ¿Borrar la copia?":
            ("The earlier copy is deleted for good. Your songs are still in {0}. Delete the copy?", "旧副本会被永久删除。你的歌曲仍在 {0}。要删除副本吗？"),
        "No se encuentra la carpeta de tus canciones":
            ("The folder of your songs cannot be found", "找不到你的歌曲文件夹"),
        "Comprueba que el disco esté conectado o que el programa de tu nube esté abierto. Harmoscope no ha borrado nada.":
            ("Check that the disk is connected or that the program of your cloud is open. Harmoscope has not deleted anything.", "请检查磁盘是否已连接，或云盘程序是否已打开。Harmoscope 没有删除任何内容。"),
        "Modelos y créditos":
            ("Models and credits", "模型与致谢"),
        "Licencias":
            ("Licences", "许可证"),
        "Código":
            ("Code", "源代码"),
        "Cerrar":
            ("Close", "关闭"),
        "Harmoscope ya estaba abierto":
            ("Harmoscope was already open", "Harmoscope 已经在运行"),
        "Puedes usarlo así. Para manejarlo desde aquí, cierra la otra ventana de Harmoscope y pulsa \"Volver a intentarlo\".":
            ("You can use it as it is. To handle it from here, close the other Harmoscope window and press \"Try again\".", "可以直接使用。如果想在这里管理，请关闭另一个 Harmoscope 窗口，再点“重试”。"),
        "No se pudo abrir Harmoscope":
            ("Harmoscope could not be opened", "无法打开 Harmoscope"),
        "Otro programa ya usa su dirección, {0}. Ciérralo y vuelve a intentarlo.":
            ("Another program already uses its address, {0}. Close it and try again.", "另一个程序占用了它的地址 {0}。请关闭该程序后重试。"),
        "Harmoscope se detuvo sin avisar.":
            ("Harmoscope stopped without warning.", "Harmoscope 意外停止。"),
        "Volver a intentarlo":
            ("Try again", "重试"),
        "Ver detalles":
            ("Show details", "查看详情"),
        "Ocultar detalles":
            ("Hide details", "隐藏详情"),
        "Reportar un problema":
            ("Report a problem", "反馈问题"),
        "Se abre GitHub con la versión de Harmoscope, la de macOS y el final de los detalles. Nadie lo ve hasta que lo publiques ahí, con una cuenta gratuita. Los detalles completos se copian, por si los quieres pegar.":
            ("GitHub opens with the version of Harmoscope, the one of macOS and the end of the details. Nobody sees it until you publish it there, with a free account. The complete details are copied, in case you want to paste them.",
             "将打开 GitHub，并填入 Harmoscope 和 macOS 的版本以及详情的末尾部分。在你用免费账号发布之前，没有人能看到。完整的详情会被复制，方便你粘贴。"),
        "Continuar":
            ("Continue", "继续"),
        "Copiar detalles":
            ("Copy details", "复制详情"),
        "Hay una canción en proceso. Si cierras, se detiene. ¿Cerrar Harmoscope?":
            ("A song is being processed. If you close, it stops. Close Harmoscope?", "有一首歌曲正在处理，关闭后会中断。要关闭 Harmoscope 吗？"),
        "Hay {0} canciones en proceso. Si cierras, se detienen. ¿Cerrar Harmoscope?":
            ("{0} songs are being processed. If you close, they stop. Close Harmoscope?", "有 {0} 首歌曲正在处理，关闭后会中断。要关闭 Harmoscope 吗？"),
        "La primera vez puede tardar un minuto.":
            ("The first time it can take a minute.", "第一次可能需要一分钟。"),
        "Si el Mac pregunta si aceptas conexiones entrantes, permítelas.":
            ("If the Mac asks whether to accept incoming connections, allow them.", "如果 Mac 询问是否接受传入连接，请允许。"),
        "Acerca de Harmoscope":
            ("About Harmoscope", "关于 Harmoscope"),
        "Ocultar Harmoscope":
            ("Hide Harmoscope", "隐藏 Harmoscope"),
        "Salir de Harmoscope":
            ("Quit Harmoscope", "退出 Harmoscope"),
        "Edición":
            ("Edit", "编辑"),
        "Ventana":
            ("Window", "窗口"),
        "Minimizar":
            ("Minimise", "最小化"),
    ]
}

/// This Spanish text in the language of the window. The values fill the gaps, written as {0}.
func T(_ text: String, _ values: Any...) -> String {
    let other = Texts.said[text]
    let said = Texts.language == "es" ? text : (Texts.language == "zh" ? other?.zh : other?.en) ?? text
    return values.enumerated().reduce(said) { $0.replacingOccurrences(of: "{\($1.offset)}", with: "\($1.element)") }
}
