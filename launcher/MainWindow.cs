using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Text;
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
    Server? server;
    CancellationTokenSource? installing;

    // The parts of what is on screen that change while it is there.
    Label? step;
    Progress? bar;
    TextBox? log;
    FlowLayoutPanel? devices;

    public MainWindow(App app, Icon? icon)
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
        page.Location = new Point(Side, header.Height + Look.Px(22));
        page.SizeChanged += (_, _) => FitHeight();
        Controls.Add(page);
        Controls.Add(header);
        HandleCreated += (_, _) => Look.DarkenBar(Handle);
        Shown += (_, _) => Begin();
    }

    void PaintHeader(object sender, PaintEventArgs e)
    {
        var (width, height) = (((Control)sender).Width, ((Control)sender).Height);
        Look.Mark(e.Graphics, Side, Look.Px(14), Look.Px(36));
        TextRenderer.DrawText(e.Graphics, "harmoscope", Look.Title, new Rectangle(Side + Look.Px(46), 0, width, height), Color.White, TextFormatFlags.VerticalCenter | TextFormatFlags.Left | TextFormatFlags.NoPadding);
        TextRenderer.DrawText(e.Graphics, app.Version, Look.Small, new Rectangle(0, 0, width - Side, height), Look.HeaderSoft, TextFormatFlags.VerticalCenter | TextFormatFlags.Right);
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

    void Begin()
    {
        if (!app.Exists) Show(Title(T("Falta la carpeta de Harmoscope")), Words(T("Este programa abre los archivos que tiene al lado. Déjalo en la carpeta de Harmoscope. Para tenerlo en el escritorio, crea un acceso directo.")));
        else if (!app.Installed) Offer();
        else if (!app.UpToDate) Install();
        else Open();
    }

    async void Install()
    {
        var before = app.Installed;
        Working(T(before ? "Actualizando lo que usa Harmoscope" : "Preparando Harmoscope"), T(before ? "Esta versión necesita revisar sus paquetes." : "Solo pasa la primera vez."));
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
            else Trouble(T("No se pudo preparar Harmoscope"), problem.Message);
        }
        finally { installing = null; }
    }

    void Open()
    {
        server?.Dispose();
        Show(Title(T("Abriendo Harmoscope")), Space(6), bar = new Progress(Inside));
        var mine = server = new Server(app, Log);
        void when(Action act) => Later(() => { if (server == mine) act(); });
        mine.Opened += () => when(() => { Running(mine.Url!); Go(mine.Url!); });
        mine.DevicesChanged += now => when(() => ShowDevices(now));
        mine.Taken += url => when(() => AlreadyThere(url));
        mine.Failed += () => when(() => Trouble(T("No se pudo abrir Harmoscope"), T("Harmoscope se detuvo sin avisar.")));
        try { mine.Start(App.Devices); }
        catch (System.ComponentModel.Win32Exception problem) { Trouble(T("No se pudo abrir Harmoscope"), problem.Message); }
    }

    static void Go(string address)
    {
        try { Process.Start(new ProcessStartInfo(address) { UseShellExecute = true })?.Dispose(); }
        catch (System.ComponentModel.Win32Exception) { } // without a browser, the address can still be copied
    }

    static void OpenSongs()
    {
        Directory.CreateDirectory(App.Songs);
        Go(App.Songs);
    }

    protected override void OnFormClosing(FormClosingEventArgs e)
    {
        if (e.CloseReason == CloseReason.UserClosing && server?.Busy() is > 0 and var songs)
            e.Cancel = MessageBox.Show(this, songs == 1 ? T("Hay una canción en proceso. Si cierras, se detiene. ¿Cerrar Harmoscope?") : T("Hay {0} canciones en proceso. Si cierras, se detienen. ¿Cerrar Harmoscope?", songs),
                "Harmoscope", MessageBoxButtons.YesNo, MessageBoxIcon.Warning, MessageBoxDefaultButton.Button2) != DialogResult.Yes;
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

    void Offer() => Show(
        Title(T("Antes de empezar")),
        Words(T("Harmoscope necesita descargar esto una sola vez, unos {0} MB:", Installer.TotalSize)),
        Words("•  " + T("Python {0}, de sus autores (nuget.org)", Installer.PythonVersion)),
        Words("•  " + T("Los paquetes que analizan el audio (pypi.org)")),
        Words(T("Todo queda dentro de esta carpeta, sin permisos de administrador. Para quitarlo, borra la carpeta: tus canciones están en otra."), Look.Soft),
        Space(10),
        new Push(T("Descargar y abrir"), true, Install),
        Links());

    void Working(string title, string why) => Show(
        Title(title), Words(why, Look.Soft), Space(10), bar = new Progress(Inside), Space(4), step = Words(" "), Space(4),
        Row(new Push(T("Cancelar"), false, () => installing?.Cancel()), Details()));

    void Advance(string doing, double share)
    {
        if (step is not { IsDisposed: false } || bar is not { IsDisposed: false }) return;
        step.Text = doing;
        bar.Share = share;
    }

    void Running(string url)
    {
        devices = Stack();
        Show(
            Title(T("Harmoscope está abierto")),
            Row(new Push(T("Abrir en el navegador"), true, () => Go(url)), Address(url, false)),
            Words(T("Al cerrar esta ventana, Harmoscope se apaga."), Look.Soft),
            Rule(), devices, Links());
    }

    void ShowDevices(Devices now)
    {
        if (devices is not { IsDisposed: false }) return;
        var parts = new List<Control>
        {
            Words(T("En el iPad u otro dispositivo"), Look.Ink, Look.Bold),
            new Switch(T("Permitir otros dispositivos de mi wifi"), App.Devices, Inside, yes => { App.Devices = yes; server?.LetDevicesIn(yes); }),
        };
        if (App.Devices && now.Address == null) parts.Add(Words(T("No se encontró ninguna red. Conecta la computadora al wifi y vuelve a activarlo."), Look.Berry));
        else if (now.Address != null)
        {
            var code = new Code(now.Code, now.Address, Look.Px(148));
            var room = Inside - code.Width - Look.Px(28);
            var beside = Stack(Words(T("Con el mismo wifi, apunta la cámara al código o escribe en el navegador:"), width: room), Address(now.Address, true));
            beside.Margin = new Padding(Look.Px(16), 0, 0, 0);
            if (now.Others.Length > 0) beside.Controls.Add(Reveal(T("¿No abre?"), T("Tu computadora está en más de una red. Prueba con:") + "\n" + string.Join("\n", now.Others), room));
            parts.AddRange([
                Space(8), Row(code, beside), Space(6),
                now.Problem == "" ? Words(T("La primera vez, Safari avisa que no conoce la página. Toca \"Mostrar detalles\" y luego \"visitar este sitio web\"."))
                    : Words(T("No hay conexión segura, así que el micrófono no funcionará en otros dispositivos. Lo demás sí."), Look.Berry),
                Words(T("Si Windows pregunta por el firewall, permite las redes privadas."), Look.Soft),
                Words(T("Mientras esté activado, cualquiera en tu wifi puede ver y cambiar tus canciones."), Look.Soft),
            ]);
            if (now.Problem != "") Log(now.Problem);
        }
        var typing = devices.ContainsFocus;
        Fill(devices, parts);
        if (typing) devices.Controls.OfType<Switch>().First().Focus();
    }

    void AlreadyThere(string url)
    {
        if (!Server.IsHarmoscope(url)) { Trouble(T("No se pudo abrir Harmoscope"), T("Otro programa ya usa su dirección, {0}. Ciérralo y vuelve a intentarlo.", url)); return; }
        Show(
            Title(T("Harmoscope ya estaba abierto")),
            Words(T("Puedes usarlo así. Para manejarlo desde aquí, cierra la otra ventana de Harmoscope y pulsa \"Volver a intentarlo\".")),
            Space(10), Row(new Push(T("Abrir en el navegador"), true, () => Go(url)), new Push(T("Volver a intentarlo"), false, Begin)), Links());
    }

    void Trouble(string title, string why) => Show(
        Title(title), Words(why, Look.Berry), Space(10),
        Row(new Push(T("Volver a intentarlo"), true, Begin), new Push(T("Copiar detalles"), false, () => Copy(details.ToString())), Details()), Links());

    // Its pieces

    void Show(params Control[] parts)
    {
        (step, bar, log, devices) = (parts.Contains(step) ? step : null, parts.Contains(bar) ? bar : null, null, parts.Contains(devices) ? devices : null);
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
        var said = Words(address.Replace("http://", ""), Look.Accent, below ? Look.Address : Look.Text);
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

    Control Links()
    {
        var links = Row(
            new Push(T("Código en GitHub"), false, () => Go(app.Repository)),
            new Push(T("Donar en Ko-fi"), false, () => Go(app.Donations)),
            new Push(T("Carpeta de canciones"), false, OpenSongs));
        links.Margin = Padding.Empty;
        return Stack(Rule(), links);
    }
}
