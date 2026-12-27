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
        "En el iPad u otro dispositivo":
            ("On your iPad or another device", "在 iPad 或其他设备上"),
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
        "Canciones":
            ("Songs", "歌曲"),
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
