using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Windows.Forms;
using static Harmoscope.Texts;

namespace Harmoscope;

/// <summary>The only window. It shows one thing at a time, one below another, and is as tall as that needs.</summary>
sealed class MainWindow : Form
{
    static readonly int Inside = Look.Px(430), Side = Look.Px(24);

    readonly App app;
    readonly FlowLayoutPanel page = new() { FlowDirection = FlowDirection.TopDown, WrapContents = false, AutoSize = true, AutoSizeMode = AutoSizeMode.GrowAndShrink };
    readonly StringBuilder details = new();
    readonly Tongue tongue;
    Server? server;
    CancellationTokenSource? installing;
    bool mended;
    Devices? lastDevices;

    // What the part of the songs shows.
    Shelf? shelf;
    Plan? plan;
    double? copying;
    bool notCopied;
    readonly HashSet<string> explained = []; // the (?) that are open
    Action? again; // shows once more what is on screen, in another language

    // The parts of what is on screen that change while it is there.
    Label? step;
    Progress? bar;
    TextBox? log;
    FlowLayoutPanel? devices, songs;
    Progress? copied;

    public MainWindow(App app, Icon? icon, Action<MainWindow> begin)
    {
        this.app = app;
        Text = "Harmoscope";
        if (icon != null) Icon = icon;
        BackColor = Look.Paper;
        ForeColor = Look.Ink;
        Font = Look.Text;
        AutoScaleMode = AutoScaleMode.None; // Look.Px already measures for this screen
        FormBorderStyle = FormBorderStyle.FixedSingle;
        MaximizeBox = false;
        StartPosition = FormStartPosition.CenterScreen;
        ClientSize = new Size(Inside + 2 * Side, Look.Px(420));
        var header = new Panel { Dock = DockStyle.Top, Height = Look.Px(64), BackColor = Look.Header };
        header.Paint += PaintHeader;
        header.Controls.Add(tongue = new Tongue(() => again?.Invoke()) { TabIndex = 1 });
        tongue.Location = new Point(Inside + 2 * Side - Look.Px(20) - tongue.Width, (header.Height - tongue.Height) / 2);
        page.Location = new Point(Side, header.Height + Look.Px(22));
        page.SizeChanged += (_, _) => FitHeight();
        Controls.Add(page);
        Controls.Add(header);
        HandleCreated += (_, _) => Look.DarkenBar(Handle);
        Shown += (_, _) => begin(this);
    }

    void PaintHeader(object sender, PaintEventArgs e)
    {
        var (width, height) = (((Control)sender).Width, ((Control)sender).Height);
        Look.Mark(e.Graphics, Side, Look.Px(14), Look.Px(36));
        var (left, plain) = (Side + Look.Px(46), TextFormatFlags.VerticalCenter | TextFormatFlags.Left | TextFormatFlags.NoPadding);
        TextRenderer.DrawText(e.Graphics, "harmoscope", Look.Title, new Rectangle(left, 0, width, height), Color.White, plain);
        left += TextRenderer.MeasureText(e.Graphics, "harmoscope", Look.Title, new Size(width, height), plain).Width + Look.Px(10);
        TextRenderer.DrawText(e.Graphics, app.Version, Look.Small, new Rectangle(left, Look.Px(3), width, height), Look.HeaderSoft, plain);
    }

    void FitHeight()
    {
        var height = page.Bottom + Look.Px(22);
        if (height == ClientSize.Height) return;
        ClientSize = new Size(ClientSize.Width, height);
        var screen = Screen.FromControl(this).WorkingArea;
        if (Bottom > screen.Bottom) Top = Math.Max(screen.Top, screen.Bottom - Height);
    }

    // What it does

    public void Begin()
    {
        again = Begin;
        if (!app.Exists) Show(Title(T("Falta la carpeta de Harmoscope")), Words(T("Este programa abre los archivos que tiene al lado. Déjalo en la carpeta de Harmoscope. Para tenerlo en el escritorio, crea un acceso directo.")));
        else if (!app.Installed) Offer();
        else
        {
            try { app.FollowFolder(); }
            catch (Exception problem) when (problem is IOException or UnauthorizedAccessException) { Log(problem.Message); } // if it matters, opening it will say so
            if (app.UpToDate) Open();
            else Install();
        }
    }

    async void Install()
    {
        var before = app.Installed;
        Working(before);
        using var stop = installing = new CancellationTokenSource();
        try
        {
            await new Installer(app, Log, (doing, share) => Later(() => Advance(doing, share))).Install(stop.Token);
            if (!IsDisposed) Open();
        }
        catch (OperationCanceledException) { if (!IsDisposed) { if (before) Open(); else Offer(); } }
        catch (Exception problem)
        {
            Log(problem.Message);
            if (IsDisposed) return;
            if (before) Open(); // without internet, what there was may well be enough
            else Trouble("No se pudo preparar Harmoscope", () => problem.Message);
        }
        finally { installing = null; }
    }

    void Open()
    {
        server?.Dispose();
        Opening();
        System.Threading.Tasks.Task.Run(() => Uninstaller.Register(app));
        var mine = server = new Server(app, Log);
        void when(Action act) => Later(() => { if (server == mine) act(); });
        mine.Opened += () => when(() => Running(mine));
        mine.DevicesChanged += now => when(() => ShowDevices(now));
        mine.ShelfChanged += now => when(() => { (shelf, plan, copying, notCopied) = (now, null, null, false); ShowSongs(); });
        mine.Planned += found => when(() => { plan = found; ShowSongs(); });
        mine.Copying += share => when(() =>
        {
            copying = share;
            if (copied is { IsDisposed: false }) copied.Share = share;
            else ShowSongs();
        });
        mine.NotCopied += why => when(() => { Log(why); (copying, notCopied) = (null, true); ShowSongs(); });
        mine.Lost += (folder, usual) => when(() => NoFolder(folder, usual));
        mine.Taken += url => when(() => AlreadyThere(url));
        mine.Failed += why => when(() =>
        {
            // It may be that the Python it was installed with is no longer in the computer. Installing puts another one, but once: if it was not that, the person has to know.
            if (mine.Url == null && why == null && !mended) { mended = true; Install(); }
            else Trouble("No se pudo abrir Harmoscope", () => why ?? T("Harmoscope se detuvo sin avisar."));
        });
        lastDevices = null;
        (shelf, plan, copying, notCopied) = (null, null, null, false);
        try { mine.Start(Settings.Devices); }
        catch (System.ComponentModel.Win32Exception problem) { Trouble("No se pudo abrir Harmoscope", () => problem.Message); }
    }

    static void Go(string address)
    {
        try { Process.Start(new ProcessStartInfo(address) { UseShellExecute = true })?.Dispose(); }
        catch (System.ComponentModel.Win32Exception) { } // without a browser, the address can still be copied
    }

    public void AskToUninstall()
    {
        if (!app.Exists) { Begin(); return; }
        Farewell(new Uninstaller(app), false);
    }

    void Uninstall(bool songs)
    {
        if (!MayStop()) return;
        server?.Dispose();
        server = null;
        try { Uninstaller.Leave(app, songs); }
        catch (Exception problem) when (problem is IOException or UnauthorizedAccessException or System.ComponentModel.Win32Exception) { Trouble("No se pudo quitar todo", () => problem.Message); return; }
        Close();
    }

    /// <summary>In the copy that is left alone to do it.</summary>
    public async void Remove(bool songs)
    {
        again = null; // it takes a moment
        Show(Title(T("Desinstalando Harmoscope")), Space(6), bar = new Progress(Inside));
        try
        {
            var kept = removal ??= new Uninstaller(app);
            await System.Threading.Tasks.Task.Run(() => kept.Remove(songs));
            Gone(songs || kept.Songs == 0 ? null : kept.Libraries.First(Directory.Exists));
        }
        catch (Exception problem) when (problem is IOException or UnauthorizedAccessException or InvalidOperationException)
        {
            Show(Title(T("No se pudo quitar todo")), Words(problem.Message, Look.Berry), Space(10),
                Row(new Push(T("Volver a intentarlo"), Kind.Main, () => Remove(songs)), new Push(T("Cerrar"), Kind.Plain, Close)));
        }
    }

    Uninstaller? removal;

    /// <summary>Asks before losing a song that is being listened to.</summary>
    bool MayStop() => server?.Busy() is not (> 0 and var songs)
        || MessageBox.Show(this, songs == 1 ? T("Hay una canción en proceso. Si cierras, se detiene. ¿Cerrar Harmoscope?") : T("Hay {0} canciones en proceso. Si cierras, se detienen. ¿Cerrar Harmoscope?", songs),
            "Harmoscope", MessageBoxButtons.YesNo, MessageBoxIcon.Warning, MessageBoxDefaultButton.Button2) == DialogResult.Yes;

    protected override void OnFormClosing(FormClosingEventArgs e)
    {
        if (e.CloseReason == CloseReason.UserClosing) e.Cancel = !MayStop();
        if (!e.Cancel)
        {
            installing?.Cancel();
            server?.Dispose();
        }
        base.OnFormClosing(e);
    }

    protected override void WndProc(ref Message m)
    {
        if (m.Msg == Program.ComeForward && m.Msg != 0)
        {
            if (WindowState == FormWindowState.Minimized) WindowState = FormWindowState.Normal;
            Activate();
            if (m.WParam != IntPtr.Zero && installing == null && app.Exists) AskToUninstall();
        }
        base.WndProc(ref m);
    }

    /// <summary>On the thread of the window, unless it has gone.</summary>
    void Later(Action act)
    {
        try { if (IsHandleCreated) BeginInvoke(() => { if (!IsDisposed) act(); }); }
        catch (InvalidOperationException) { }
    }

    void Log(string line)
    {
        lock (details) details.AppendLine(line);
        Later(() => { if (log is { IsDisposed: false }) log.AppendText(line + Environment.NewLine); });
    }

    // What it shows

    void Offer()
    {
        again = Offer;
        Show(
            Explained(Title(T("Antes de empezar")), T("Todo queda dentro de esta carpeta, sin permisos de administrador. Se quita desde esta ventana o desde las aplicaciones de Windows.")),
            Words(T("Harmoscope necesita descargar esto una sola vez, unos {0} MB:", Installer.TotalSize)),
            Words("•  " + T("Python {0}, de sus autores (nuget.org)", Installer.PythonVersion)),
            Words("•  " + T("Los paquetes que analizan el audio (pypi.org)")),
            Space(10),
            new Push(T("Descargar y abrir"), Kind.Main, Install),
            Foot());
    }

    void Working(bool before)
    {
        again = () => Working(before);
        Show(
            Title(T(before ? "Actualizando lo que usa Harmoscope" : "Preparando Harmoscope")),
            Words(T(before ? "Esta versión necesita revisar sus paquetes." : "Solo pasa la primera vez."), Look.Soft),
            Space(10), bar = new Progress(Inside), Space(4), step = Words(" "), Space(4),
            Row(new Push(T("Cancelar"), Kind.Plain, () => installing?.Cancel()), Details()));
    }

    void Opening()
    {
        again = Opening;
        Show(Title(T("Abriendo Harmoscope")), Space(6), bar = new Progress(Inside));
    }

    void Advance(string doing, double share)
    {
        if (step is not { IsDisposed: false } || bar is not { IsDisposed: false }) return;
        step.Text = doing;
        bar.Share = share;
    }

    void Running(Server mine)
    {
        again = () => Running(mine);
        var url = mine.Url!;
        devices = Stack();
        songs = Stack();
        Show(
            Explained(Title(T("Harmoscope está abierto")), T("Al cerrar esta ventana, Harmoscope se apaga.")),
            Row(new Push(T("Abrir en el navegador"), Kind.Main, () => Go(url)), Address(url, false)),
            Rule(), songs, Rule(), devices, Foot());
        ShowSongs();
        if (lastDevices != null) ShowDevices(lastDevices);
    }

    /// <summary>Where the songs are, and the way to take them to another folder.</summary>
    void ShowSongs()
    {
        if (songs is not { IsDisposed: false } || shelf == null) return;
        var cloud = T("Si es una carpeta de tu nube, elige la misma en tu otra computadora cuando termine de sincronizar.");
        var parts = new List<Control>
        {
            Explained(Words(T("Tus canciones"), font: Look.Bold),
                copying != null || notCopied || plan is { Problem: not "" } || (plan == null && shelf.Fixed) ? []
                : plan is { Songs: > 0 } ? [T("Tus canciones se quedan también donde están ahora."), cloud]
                : plan != null || shelf.Folder != shelf.Usual ? [cloud]
                : [T("Si eliges una carpeta de iCloud, Google Drive u OneDrive, las tendrás también en tus otras computadoras.")]),
        };
        void tell(string text, Color? color = null) => parts.Add(Words(text, color));
        static long size(long bytes) => Math.Max(1, bytes / 1_000_000);
        void leave() { (plan, notCopied) = (null, false); ShowSongs(); }
        copied = null;
        if (copying is { } share)
        {
            tell(T("Se están copiando. Puedes seguir usando Harmoscope."));
            parts.AddRange([Space(4), copied = new Progress(Inside) { Share = share }]);
        }
        else if (notCopied)
        {
            tell(T("No se pudieron copiar. Siguen donde estaban, en:"), Look.Berry);
            tell(shelf.Folder, Look.Accent);
            parts.Add(Row(new Push(T("Elegir otra carpeta"), Kind.Plain, ChooseFolder), new Push(T("Cancelar"), Kind.Plain, leave)));
        }
        else if (plan is { Problem: not "" })
        {
            tell(plan.Problem switch
            {
                "same" => T("Tus canciones ya están en esa carpeta:"),
                "inside" => T("Esa carpeta es de Harmoscope o está dentro de la de tus canciones:"),
                "space" => T("No hay espacio ahí para copiar tus canciones, que ocupan {0} MB:", size(plan.Bytes)),
                _ => T("No se puede escribir en esa carpeta:"),
            }, Look.Berry);
            tell(plan.Folder, Look.Accent);
            parts.Add(Row(new Push(T("Elegir otra carpeta"), Kind.Plain, ChooseFolder), new Push(T("Cancelar"), Kind.Plain, leave)));
        }
        else if (plan is { } found)
        {
            tell(T("Se guardarán en:"));
            tell(found.Folder, Look.Accent);
            if (found.Songs > 0) tell(T("Se copian las que tienes ahora: {0}, con {1} MB.", found.Songs, size(found.Bytes)));
            if (found.There > 0) tell(T("Ahí ya hay canciones de Harmoscope: {0}. Se juntan con las tuyas.", found.There));
            parts.Add(Row(new Push(T("Usar esta carpeta"), Kind.Main, () => { (plan, copying) = (null, 0); ShowSongs(); server?.TakeSongs(found.Folder); }), new Push(T("Cancelar"), Kind.Plain, leave)));
        }
        else
        {
            tell(shelf.Folder, Look.Accent);
            var row = new List<Control> { new Push(T("Abrir carpeta"), Kind.Plain, () => Go(shelf.Folder)) };
            if (!shelf.Fixed) row.Add(new Push(T("Cambiar carpeta"), Kind.Plain, ChooseFolder));
            if (shelf.Folder != shelf.Usual) row.Add(Link(T("Volver a la de siempre"), () => server?.LookAt(shelf.Usual)));
            parts.Add(Row([.. row]));
            if (shelf.Before > 0)
            {
                var clear = Link(T("Borrar la copia anterior ({0} MB)", size(shelf.Before)), ForgetCopy);
                clear.Margin = Padding.Empty;
                parts.Add(clear);
            }
        }
        Fill(songs, parts);
    }

    void ChooseFolder()
    {
        if (Folders.Ask(Handle, T("Elige dónde guardar tus canciones")) is not { } folder) return;
        notCopied = false;
        server?.LookAt(folder);
    }

    void ForgetCopy()
    {
        if (MessageBox.Show(this, T("Se borra la copia anterior para siempre. Tus canciones siguen en {0}. ¿Borrar la copia?", shelf?.Folder ?? ""),
            "Harmoscope", MessageBoxButtons.YesNo, MessageBoxIcon.Warning, MessageBoxDefaultButton.Button2) == DialogResult.Yes) server?.ForgetCopy();
    }

    /// <summary>The disk is not connected, or the program of the cloud is closed. The app waits for an answer, and until then it has no address.</summary>
    void NoFolder(string folder, string usual)
    {
        again = () => NoFolder(folder, usual);
        Show(
            Title(T("No se encuentra la carpeta de tus canciones")),
            Words(folder, Look.Accent),
            Words(T("Comprueba que el disco esté conectado o que el programa de tu nube esté abierto. Harmoscope no ha borrado nada.")),
            Space(10),
            Row(new Push(T("Volver a intentarlo"), Kind.Main, Open),
                new Push(T("Elegir otra carpeta"), Kind.Plain, () => { if (Folders.Ask(Handle, T("Elige dónde guardar tus canciones")) is { } other) server?.UseFolder(other); }),
                Link(T("Volver a la de siempre"), () => server?.UseFolder(usual))),
            Foot());
    }

    void ShowDevices(Devices now)
    {
        lastDevices = now;
        if (devices is not { IsDisposed: false }) return;
        var parts = new List<Control>
        {
            Explained(new Switch(T("Permitir otros dispositivos de mi wifi"), Settings.Devices, Inside, yes => { Settings.Devices = yes; server?.LetDevicesIn(yes); }) { Font = Look.Bold },
                T("Tu iPad o tu teléfono abren Harmoscope en su navegador, con las mismas canciones."), T("Si Windows pregunta por el firewall, permite las redes privadas.")),
        };
        if (Settings.Devices && now.Address == null) parts.Add(Words(T("No se encontró ninguna red. Conecta la computadora al wifi y vuelve a activarlo."), Look.Berry));
        else if (now.Address != null)
        {
            var code = new Code(now.Code, now.Address, Look.Px(148));
            var room = Inside - code.Width - Look.Px(28);
            var beside = Stack(Words(T("Con el mismo wifi, apunta la cámara al código o escribe en el navegador:"), width: room), Address(now.Address, true));
            beside.Margin = new Padding(Look.Px(16), 0, 0, 0);
            if (now.Others.Length > 0) beside.Controls.Add(Reveal(T("¿No abre?"), T("Tu computadora está en más de una red. Prueba con:") + "\n" + string.Join("\n", now.Others), room));
            parts.AddRange([
                Space(8), Row(code, beside), Space(6),
                Words(T("Mientras esté activado, cualquiera en tu wifi puede ver y cambiar tus canciones."), Look.Soft),
            ]);
            if (now.Problem != "") parts.Add(Words(T("No hay conexión segura, así que el micrófono no funcionará en otros dispositivos. Lo demás sí."), Look.Berry));
            if (now.Problem != "") Log(now.Problem);
        }
        var typing = devices.ContainsFocus;
        Fill(devices, parts);
        if (typing) devices.Controls[0].Controls[0].Controls.OfType<Switch>().First().Focus();
    }

    void AlreadyThere(string url)
    {
        if (!Server.IsHarmoscope(url)) { Trouble("No se pudo abrir Harmoscope", () => T("Otro programa ya usa su dirección, {0}. Ciérralo y vuelve a intentarlo.", url)); return; }
        again = () => AlreadyThere(url);
        Show(
            Title(T("Harmoscope ya estaba abierto")),
            Words(T("Puedes usarlo así. Para manejarlo desde aquí, cierra la otra ventana de Harmoscope y pulsa \"Volver a intentarlo\".")),
            Space(10), Row(new Push(T("Abrir en el navegador"), Kind.Main, () => Go(url)), new Push(T("Volver a intentarlo"), Kind.Plain, Begin)), Foot());
    }

    void Trouble(string title, Func<string> why)
    {
        again = () => Trouble(title, why);
        Show(
            Title(T(title)), Words(why(), Look.Berry), Space(10),
            Row(new Push(T("Volver a intentarlo"), Kind.Main, Begin), new Push(T("Copiar detalles"), Kind.Plain, () => Copy(Told())), Details()),
            Link(T("Reportar un problema"), () => Report(why())), Foot());
    }

    /// <summary>What was written in the details, without the name of the person, which is in the path of their folders.</summary>
    string Told()
    {
        string said;
        lock (details) said = details.ToString();
        var home = Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
        return home == "" ? said : Regex.Replace(said, Regex.Escape(home) + "|" + Regex.Escape(home.Replace("\\", "\\\\")), "~", RegexOptions.IgnoreCase);
    }

    /// <summary>Opens the page of GitHub to write a report, already filled in. The person publishes it there, or not.</summary>
    void Report(string why)
    {
        if (MessageBox.Show(this, T("Se abre GitHub con la versión de Harmoscope, la de Windows y el final de los detalles. Nadie lo ve hasta que lo publiques ahí, con una cuenta gratuita. Los detalles completos se copian, por si los quieres pegar. ¿Continuar?"),
            "Harmoscope", MessageBoxButtons.YesNo, MessageBoxIcon.Information) != DialogResult.Yes) return;
        var said = Told().Trim();
        Copy(said);
        string address(int letters) => $"{app.Repository}/issues/new?title={Uri.EscapeDataString(why.Split('\n')[0])}&body=" + Uri.EscapeDataString(
            $"```\nHarmoscope {app.Version}\n{Environment.OSVersion.VersionString}\n{why}\n\n{said.Substring(said.Length - letters)}\n```");
        // Windows does not open longer ones.
        var most = Math.Min(said.Length, 1500);
        while (most > 0 && (char.IsLowSurrogate(said[said.Length - most]) || address(most).Length > 2000)) most--;
        Go(address(most));
    }

    void Farewell(Uninstaller what, bool songs)
    {
        if (again is { } before && !leaving) back = before;
        leaving = true;
        again = () => Farewell(what, songs);
        var parts = new List<Control>
        {
            Title(T("Desinstalar Harmoscope")),
            Words(T(what.Source ? "Se borra lo que el programa descargó en esta carpeta. El código se queda, porque es un repositorio de git:"
                : "Se borra el programa, con Python y todo lo que descargó, de esta carpeta:")),
            Words(app.Folder, Look.Accent),
        };
        var size = Words(" ", Look.Soft);
        parts.Add(size);
        System.Threading.Tasks.Task.Run(what.Size).ContinueWith(sum =>
        {
            if (sum.Status == System.Threading.Tasks.TaskStatus.RanToCompletion) Later(() => { if (!size.IsDisposed) size.Text = T("Son {0} MB.", sum.Result / 1_000_000); });
        });
        if (what.Songs > 0)
        {
            parts.Add(Rule());
            parts.Add(new Switch(T("Borrar también mis canciones ({0})", what.Songs), songs, Inside, yes => BeginInvoke(() => Farewell(what, yes))));
            parts.Add(songs ? Words(T("Se borran para siempre, con los acordes que corregiste. No se pueden recuperar."), Look.Berry)
                : Words(T("Se conservan, con los acordes que corregiste, y vuelven a aparecer si instalas Harmoscope otra vez."), Look.Soft));
        }
        if (App.Chosen is { } chosen) parts.AddRange([Rule(), Words(T("Lo que hay en la carpeta que elegiste para tus canciones no se toca:")), Words(chosen, Look.Accent)]);
        parts.Add(Space(12));
        parts.Add(Row(new Push(T("Cancelar"), Kind.Main, () => { leaving = false; if (back != null) back(); else Begin(); }), new Push(T("Desinstalar"), Kind.Plain, () => Uninstall(songs))));
        Show([.. parts]);
    }

    bool leaving;
    Action? back; // what was on screen before asking to uninstall

    void Gone(string? songs)
    {
        again = () => Gone(songs);
        var parts = new List<Control> { Title(T("Harmoscope se desinstaló")), Words(T("Gracias por usarlo.")) };
        if (songs != null) parts.AddRange([Words(T("Tus canciones siguen en:")), Words(songs, Look.Accent)]);
        parts.Add(Space(10));
        parts.Add(Row(songs == null ? [new Push(T("Cerrar"), Kind.Main, Close)] : [new Push(T("Cerrar"), Kind.Main, Close), new Push(T("Canciones"), Kind.Plain, () => Go(songs))]));
        Show([.. parts]);
    }

    // Its pieces

    void Show(params Control[] parts)
    {
        (step, bar, log, devices, songs) = (parts.Contains(step) ? step : null, parts.Contains(bar) ? bar : null, null, parts.Contains(devices) ? devices : null, parts.Contains(songs) ? songs : null);
        Fill(page, parts);
        page.Controls.OfType<Push>().Concat(page.Controls.OfType<FlowLayoutPanel>().SelectMany(row => row.Controls.OfType<Push>())).FirstOrDefault()?.Focus();
    }

    static void Fill(Control place, IEnumerable<Control> parts)
    {
        place.SuspendLayout();
        var old = place.Controls.Cast<Control>().ToArray();
        place.Controls.Clear();
        place.Controls.AddRange(parts.ToArray());
        foreach (var control in old) control.Dispose();
        place.ResumeLayout(true);
    }

    static FlowLayoutPanel Stack(params Control[] parts)
    {
        var stack = new FlowLayoutPanel { FlowDirection = FlowDirection.TopDown, WrapContents = false, AutoSize = true, AutoSizeMode = AutoSizeMode.GrowAndShrink, Margin = Padding.Empty };
        stack.Controls.AddRange(parts);
        return stack;
    }

    /// <summary>One beside another, or below when they do not fit.</summary>
    static FlowLayoutPanel Row(params Control[] parts)
    {
        var row = new FlowLayoutPanel { AutoSize = true, AutoSizeMode = AutoSizeMode.GrowAndShrink, MaximumSize = new Size(Inside, 0), Margin = Padding.Empty };
        foreach (var part in parts)
        {
            if (part.Margin == Padding.Empty) part.Margin = new Padding(0, 0, Look.Px(8), Look.Px(6));
            row.Controls.Add(part);
        }
        parts[parts.Length - 1].Margin = new Padding(parts[parts.Length - 1].Margin.Left, parts[parts.Length - 1].Margin.Top, 0, parts[parts.Length - 1].Margin.Bottom);
        return row;
    }

    static Label Words(string text, Color? color = null, Font? font = null, int width = 0) => new()
    {
        Text = text, ForeColor = color ?? Look.Ink, Font = font ?? Look.Text, AutoSize = true, UseMnemonic = false,
        MaximumSize = new Size(width > 0 ? width : Inside, 0), Margin = new Padding(0, 0, 0, Look.Px(5)), Padding = Padding.Empty,
    };

    static Label Title(string text)
    {
        var title = Words(text, font: Look.Title);
        title.Margin = new Padding(-Look.Px(2), 0, 0, Look.Px(8));
        return title;
    }

    /// <summary>A heading with a (?) after its words, that shows below what it explains or hides it again. Without anything to explain, only the heading.</summary>
    Control Explained(Control heading, params string[] said)
    {
        if (said.Length == 0) return heading;
        var (what, below) = (heading.Text, Stack());
        Ask ask = null!;
        void tell()
        {
            ask.Open = explained.Contains(what);
            Fill(below, ask.Open ? [.. said.Select(one => Words(one, Look.Soft)), Space(5)] : []);
        }
        ask = new Ask(what, () => { if (!explained.Remove(what)) explained.Add(what); tell(); });
        // A switch goes to the other side of the window, and the (?) is on top of it.
        var size = heading is Switch ? heading.Size : heading.GetPreferredSize(new Size(Inside, 0));
        var words = heading is Switch ? TextRenderer.MeasureText(what, heading.Font, Size.Empty, TextFormatFlags.NoPadding).Width + Look.Px(3) : size.Width + heading.Margin.Left;
        var line = new Panel { Size = new Size(Inside, Math.Max(size.Height, ask.Height)), Margin = new Padding(0, 0, 0, heading.Margin.Bottom) };
        heading.Location = new Point(heading.Margin.Left, (line.Height - size.Height) / 2);
        ask.Location = new Point(words + Look.Px(6), (line.Height - ask.Height) / 2);
        line.Controls.AddRange([heading, ask]);
        ask.BringToFront();
        (heading.TabIndex, ask.TabIndex) = (0, 1);
        tell();
        return Stack(line, below);
    }

    static Control Space(int height) => new Panel { Size = new Size(1, Look.Px(height)), Margin = Padding.Empty };

    static Control Rule() => new Panel { Size = new Size(Inside, 1), BackColor = Look.Line, Margin = new Padding(0, Look.Px(12), 0, Look.Px(14)) };

    static LinkLabel Link(string text, Action press)
    {
        var link = new LinkLabel
        {
            Text = text, Font = Look.Small, AutoSize = true, LinkColor = Look.Accent, ActiveLinkColor = Look.Accent, VisitedLinkColor = Look.Accent,
            LinkBehavior = LinkBehavior.AlwaysUnderline, Margin = new Padding(0, Look.Px(9), 0, 0), Padding = Padding.Empty,
        };
        link.LinkClicked += (_, _) => press();
        return link;
    }

    /// <summary>An address to read or copy.</summary>
    static Control Address(string address, bool below)
    {
        var said = Words(address.Replace("http://", ""), Look.Accent, below ? Look.Large : Look.Text);
        LinkLabel copy = null!;
        copy = Link(T("Copiar"), () =>
        {
            Copy(address);
            copy.Text = T("Copiado");
        });
        if (!below) said.Margin = new Padding(Look.Px(4), Look.Px(10), Look.Px(6), 0);
        copy.Margin = below ? new Padding(0, 0, 0, Look.Px(4)) : new Padding(0, Look.Px(11), 0, 0);
        var both = Stack(said, copy);
        if (!below) both.FlowDirection = FlowDirection.LeftToRight;
        return both;
    }

    static Control Reveal(string ask, string answer, int width)
    {
        var place = Stack();
        place.Controls.Add(Link(ask, () => Fill(place, [Words(answer, Look.Soft, Look.Small, width)])));
        return place;
    }

    static void Copy(string text)
    {
        try { if (text != "") Clipboard.SetText(text); }
        catch (System.Runtime.InteropServices.ExternalException) { } // another program has the clipboard for a moment
    }

    /// <summary>What the installation says, for whoever wants to know or has to ask for help.</summary>
    Control Details()
    {
        LinkLabel link = null!;
        link = Link(T("Ver detalles"), () =>
        {
            if (log is { IsDisposed: false })
            {
                page.Controls.Remove(log);
                log.Dispose();
                link.Text = T("Ver detalles");
                return;
            }
            log = new TextBox
            {
                Multiline = true, ReadOnly = true, ScrollBars = ScrollBars.Vertical, Size = new Size(Inside, Look.Px(150)), BorderStyle = BorderStyle.FixedSingle,
                Font = new Font("Consolas", 8.25f), BackColor = Look.Hover, ForeColor = Look.Ink, Margin = new Padding(0, Look.Px(8), 0, 0),
            };
            page.Controls.Add(log);
            lock (details) log.AppendText(details.ToString());
            link.Text = T("Ocultar detalles");
        });
        return link;
    }

    /// <summary>What is always there: how to help, and small buttons for what is seldom needed.</summary>
    Control Foot()
    {
        var small = new List<Control>();
        void add(string text, Action press) => small.Add(new Push(T(text), Kind.Mini, press) { Margin = new Padding(0, 0, Look.Px(4), Look.Px(6)) });
        if (songs == null && (App.Chosen is { } chosen ? [chosen] : App.Libraries).FirstOrDefault(Directory.Exists) is { } folder) add("Canciones", () => Go(folder));
        if (server?.Url is { } url) add("Modelos y créditos", () => Go(url + "/#models"));
        add("Licencias", () => Go(app.At("licenses")));
        add("Código", () => Go(app.Repository));
        if (app.Installed) add("Desinstalar", AskToUninstall);
        return Stack(Space(14), new Push(T("Apoyar Harmoscope en Ko-fi"), Kind.Give, () => Go(app.Donations), Inside), Space(12), Row([.. small]));
    }
}
