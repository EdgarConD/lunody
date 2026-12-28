using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Text;
using System.Runtime.InteropServices;
using System.Windows.Forms;
using Microsoft.Win32;

namespace Lunody;

/// <summary>The colors of frontend/src/style.css, light or dark as Windows has its apps, and the pieces the window is made of.</summary>
static class Look
{
    public static readonly bool Dark = Registry.GetValue(@"HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize", "AppsUseLightTheme", 1) is 0;
    public static readonly Color
        Paper = Pick(0xffffff, 0x191918), Ink = Pick(0x161616, 0xfdfcfa), Soft = Pick(0x595856, 0xb0afad), Accent = Pick(0x161616, 0xd8f53a),
        Line = Pick(0xc8c6c0, 0x434241), Edge = Pick(0xadaca6, 0x676765), Hover = Pick(0xe4e3db, 0x2d2d2c), Berry = Pick(0xb3223a, 0xff8d97),
        Header = Pick(0x161616, 0x1d1d1c), HeaderSoft = Pick(0xb3b1a8, 0xaeaca3),
        Lime = Pick(0xd8f53a, 0xd8f53a), LimeHover = Pick(0xc6e026, 0xe6ff63), OnLime = Pick(0x161a00, 0x161a00), Give = Pick(0x161616, 0x3a3a38), GiveHover = Pick(0x3a3a38, 0x4c4c49);

    /// <summary>The fonts for the language of the window.</summary>
    public static Font Text => Written(9.75f);
    public static Font Small => Written(9f);
    public static Font Tiny => Written(9f, FontStyle.Bold);
    public static Font Bold => Written(9.75f, FontStyle.Bold);
    public static Font Large => Written(10.5f, FontStyle.Bold);
    public static Font Title => Written(14.25f, FontStyle.Bold);

    static readonly float Scale = GetScale();

    /// <summary>A measure in the pixels of this screen.</summary>
    public static int Px(float size) => (int)Math.Round(size * Scale);

    static readonly Dictionary<(string, float, FontStyle), Font> Fonts = [];

    static Font Written(float size, FontStyle style = FontStyle.Regular)
    {
        var what = (Texts.Chinese ? "Microsoft YaHei UI" : "Segoe UI", size, style);
        return Fonts.TryGetValue(what, out var font) ? font : Fonts[what] = new Font(what.Item1, size, style);
    }

    static Color Pick(int light, int dark) => Color.FromArgb(unchecked((int)0xff000000) | (Dark ? dark : light));

    static float GetScale()
    {
        using var screen = Graphics.FromHwnd(IntPtr.Zero);
        return screen.DpiX / 96;
    }

    /// <summary>The bar with the name of the window, dark too. Older versions of Windows do not know how, and leave it as it was.</summary>
    public static void DarkenBar(IntPtr window)
    {
        var yes = 1;
        if (Dark) DwmSetWindowAttribute(window, 20, ref yes, sizeof(int));
    }

    public static GraphicsPath Rounded(RectangleF box, float radius)
    {
        var path = new GraphicsPath();
        var d = radius * 2;
        path.AddArc(box.Left, box.Top, d, d, 180, 90);
        path.AddArc(box.Right - d, box.Top, d, d, 270, 90);
        path.AddArc(box.Right - d, box.Bottom - d, d, d, 0, 90);
        path.AddArc(box.Left, box.Bottom - d, d, d, 90, 90);
        path.CloseFigure();
        return path;
    }

    /// <summary>The rabbit of Brand.tsx, in a box of 64 by 64.</summary>
    public static void Mark(Graphics g, float x, float y, float size)
    {
        var before = g.Save();
        g.SmoothingMode = SmoothingMode.AntiAlias;
        g.TranslateTransform(x, y);
        g.ScaleTransform(size / 64, size / 64);
        void Stroke(Color color, float width, params PointF[] points)
        {
            using var pen = new Pen(color, width) { StartCap = LineCap.Round, EndCap = LineCap.Round };
            if (points.Length == 2) g.DrawLine(pen, points[0], points[1]);
            else g.DrawBezier(pen, points[0], points[1], points[2], points[3]);
        }
        foreach (var side in new[] { -1, 1 })
        {
            var upright = g.Save();
            g.TranslateTransform(32 + 10 * side, 40);
            g.RotateTransform(9 * side);
            Stroke(Color.White, 14, new(-side / 2f, -29), new(-side / 2f, -5));
            Stroke(Lime, 5.8f, new(-side / 2f, -27.1f), new(-side / 2f, -8.9f));
            g.Restore(upright);
        }
        g.FillEllipse(Brushes.White, 14, 30, 36, 30);
        using (var eye = new SolidBrush(Header))
            foreach (var left in new[] { 23f, 36f }) g.FillEllipse(eye, left, 40.5f, 5, 5);
        Stroke(Header, 2.2f, new(29.5f, 49.5f), new(31.17f, 51.17f), new(32.83f, 51.17f), new(34.5f, 49.5f));
        g.Restore(before);
    }

    static readonly PrivateFontCollection Own = GetOwn();

    static PrivateFontCollection GetOwn()
    {
        using var file = typeof(Look).Assembly.GetManifestResourceStream("name.ttf");
        var bytes = new byte[file.Length];
        file.Read(bytes, 0, bytes.Length);
        var kept = Marshal.AllocCoTaskMem(bytes.Length); // the font is read from there while the program is open
        Marshal.Copy(bytes, 0, kept, bytes.Length);
        var fonts = new PrivateFontCollection();
        fonts.AddMemoryFont(kept, bytes.Length);
        return fonts;
    }

    /// <summary>The name of the app in its own letters, with the middle at that height. Returns where it ends.</summary>
    public static float Name(Graphics g, float x, float middle)
    {
        const string name = "lunody";
        var family = Own.Families[0];
        var style = family.IsStyleAvailable(FontStyle.Regular) ? FontStyle.Regular : FontStyle.Bold;
        using var font = new Font(family, Px(25), style, GraphicsUnit.Pixel);
        g.TextRenderingHint = TextRenderingHint.AntiAlias;
        g.DrawString(name, font, Brushes.White, x, middle - font.GetHeight(g) / 2, StringFormat.GenericTypographic);
        return x + g.MeasureString(name, font, int.MaxValue, StringFormat.GenericTypographic).Width;
    }

    public static void Heart(Graphics g, float x, float y, float size)
    {
        float at(float part) => part * size;
        using var shape = new GraphicsPath();
        shape.AddBezier(x + at(0.5f), y + at(0.95f), x - at(0.35f), y + at(0.4f), x + at(0.12f), y - at(0.2f), x + at(0.5f), y + at(0.24f));
        shape.AddBezier(x + at(0.5f), y + at(0.24f), x + at(0.88f), y - at(0.2f), x + at(1.35f), y + at(0.4f), x + at(0.5f), y + at(0.95f));
        shape.CloseFigure();
        using var lime = new SolidBrush(Lime);
        g.FillPath(lime, shape);
    }

    [DllImport("dwmapi.dll")] static extern int DwmSetWindowAttribute(IntPtr window, int attribute, ref int value, int size);
}

enum Kind
{
    /// <summary>The main action, in lime.</summary>
    Main,
    /// <summary>With an outline.</summary>
    Plain,
    /// <summary>For what is seldom needed.</summary>
    Mini,
    /// <summary>To give something to whoever makes the app: as wide as the window, with a heart.</summary>
    Give,
}

/// <summary>A button of the app.</summary>
sealed class Push : Button
{
    readonly Kind kind;
    bool over;

    public Push(string text, Kind kind, Action press, int width = 0)
    {
        this.kind = kind;
        Text = text;
        Font = kind switch { Kind.Main => Look.Bold, Kind.Give => Look.Large, Kind.Mini => Look.Small, _ => Look.Text };
        SetStyle(ControlStyles.UserPaint | ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.ResizeRedraw, true);
        Cursor = Cursors.Hand;
        Size = new Size(width > 0 ? width : TextRenderer.MeasureText(Text, Font).Width + Look.Px(kind == Kind.Mini ? 10 : 22),
            Look.Px(kind switch { Kind.Give => 46, Kind.Main => 40, Kind.Mini => 27, _ => 34 }));
        Margin = Padding.Empty;
        Click += (_, _) => press();
    }

    protected override void OnMouseEnter(EventArgs e) { over = true; Invalidate(); base.OnMouseEnter(e); }
    protected override void OnMouseLeave(EventArgs e) { over = false; Invalidate(); base.OnMouseLeave(e); }

    protected override void OnPaint(PaintEventArgs e)
    {
        var g = e.Graphics;
        g.Clear(Parent?.BackColor ?? Look.Paper);
        g.SmoothingMode = SmoothingMode.AntiAlias;
        using var shape = Look.Rounded(new RectangleF(1.5f, 1.5f, Width - 4, Height - 4), Look.Px(kind == Kind.Give ? 8 : 5));
        using var fill = new SolidBrush(kind switch
        {
            Kind.Main => over ? Look.LimeHover : Look.Lime,
            Kind.Give => over ? Look.GiveHover : Look.Give,
            Kind.Mini => over ? Look.Line : Look.Hover,
            _ => over ? Look.Hover : Look.Paper,
        });
        g.FillPath(fill, shape);
        var marked = Focused && ShowFocusCues;
        using var edge = new Pen(marked ? kind == Kind.Give ? Look.Lime : Look.Ink : kind == Kind.Plain ? Look.Edge : fill.Color, marked ? 2 : 1);
        g.DrawPath(edge, shape);
        var ink = kind switch { Kind.Main => Look.OnLime, Kind.Give => Color.White, _ => Look.Ink };
        var place = ClientRectangle;
        if (kind == Kind.Give)
        {
            var (heart, gap) = (Look.Px(18), Look.Px(9));
            var start = (Width - heart - gap - TextRenderer.MeasureText(g, Text, Font, Size, TextFormatFlags.NoPadding).Width) / 2;
            Look.Heart(g, start, (Height - heart) / 2f, heart);
            place = new Rectangle(start + heart + gap, 0, Width, Height);
        }
        TextRenderer.DrawText(g, Text, Font, place, ink, TextFormatFlags.VerticalCenter | TextFormatFlags.NoPrefix | (kind == Kind.Give ? TextFormatFlags.NoPadding : TextFormatFlags.HorizontalCenter));
    }
}

/// <summary>The (?) beside what it explains.</summary>
sealed class Ask : Button
{
    bool over, open;

    public Ask(string about, Action press)
    {
        Text = "?";
        AccessibleName = Texts.T("Explicación") + ": " + about;
        Font = Look.Tiny;
        SetStyle(ControlStyles.UserPaint | ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer, true);
        Cursor = Cursors.Hand;
        Size = new Size(Look.Px(26), Look.Px(26));
        Margin = Padding.Empty;
        Click += (_, _) => press();
    }

    /// <summary>Whether what it explains is on screen.</summary>
    public bool Open { get => open; set { open = value; Invalidate(); } }

    protected override void OnMouseEnter(EventArgs e) { over = true; Invalidate(); base.OnMouseEnter(e); }
    protected override void OnMouseLeave(EventArgs e) { over = false; Invalidate(); base.OnMouseLeave(e); }

    protected override void OnPaint(PaintEventArgs e)
    {
        var g = e.Graphics;
        g.Clear(Look.Paper);
        g.SmoothingMode = SmoothingMode.AntiAlias;
        var marked = Focused && ShowFocusCues;
        var circle = new RectangleF(Look.Px(3), Look.Px(3), Width - 2 * Look.Px(3) - 1, Height - 2 * Look.Px(3) - 1);
        using var fill = new SolidBrush(open ? Look.Accent : over ? Look.Line : Look.Hover);
        using var edge = new Pen(marked ? Look.Ink : fill.Color, marked ? 2 : 1);
        g.FillEllipse(fill, circle);
        g.DrawEllipse(edge, circle);
        TextRenderer.DrawText(g, Text, Font, ClientRectangle, open ? Look.Paper : Look.Accent, TextFormatFlags.VerticalCenter | TextFormatFlags.HorizontalCenter | TextFormatFlags.NoPadding);
    }
}

/// <summary>The language of the window, at the right of its header.</summary>
sealed class Tongue : Button
{
    bool over;

    public Tongue(Action chosen)
    {
        SetStyle(ControlStyles.UserPaint | ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.ResizeRedraw, true);
        Cursor = Cursors.Hand;
        Fit();
        Click += (_, _) =>
        {
            var menu = new ContextMenuStrip { Renderer = new ToolStripProfessionalRenderer(new MenuColors()) { RoundedEdges = false }, BackColor = Look.Paper, ShowImageMargin = false, ShowCheckMargin = true };
            foreach (var one in Texts.Languages)
            {
                var item = new ToolStripMenuItem(one.Value) { Checked = one.Key == Texts.Language, ForeColor = Look.Ink, BackColor = Look.Paper };
                item.Click += (_, _) =>
                {
                    Settings.Language = Texts.Language = one.Key;
                    Fit();
                    chosen();
                };
                menu.Items.Add(item);
            }
            menu.Closed += (_, _) => BeginInvoke(menu.Dispose);
            menu.Show(this, new Point(Width - menu.PreferredSize.Width, Height));
        };
    }

    void Fit()
    {
        Text = Texts.Languages[Texts.Language];
        AccessibleName = Texts.T("Idioma") + ": " + Text;
        Font = Look.Text;
        var right = Right;
        Size = new Size(TextRenderer.MeasureText(Text, Font).Width + Look.Px(34), Look.Px(32));
        Left = right - Width;
        Invalidate();
    }

    protected override void OnMouseEnter(EventArgs e) { over = true; Invalidate(); base.OnMouseEnter(e); }
    protected override void OnMouseLeave(EventArgs e) { over = false; Invalidate(); base.OnMouseLeave(e); }

    protected override void OnPaint(PaintEventArgs e)
    {
        var g = e.Graphics;
        g.Clear(Look.Header);
        g.SmoothingMode = SmoothingMode.AntiAlias;
        using var shape = Look.Rounded(new RectangleF(1.5f, 1.5f, Width - 4, Height - 4), Look.Px(5));
        using var fill = new SolidBrush(over ? Look.GiveHover : Look.Header);
        using var edge = new Pen(Focused && ShowFocusCues ? Look.Lime : Look.HeaderSoft, Focused && ShowFocusCues ? 2 : 1);
        g.FillPath(fill, shape);
        g.DrawPath(edge, shape);
        TextRenderer.DrawText(g, Text, Font, new Rectangle(Look.Px(9), 0, Width, Height), Color.White, TextFormatFlags.VerticalCenter | TextFormatFlags.NoPadding);
        using var arrow = new Pen(Color.White, Look.Px(1.5f));
        float x = Width - Look.Px(17), y = Height / 2f - Look.Px(2), step = Look.Px(4);
        g.DrawLines(arrow, [new PointF(x, y), new PointF(x + step, y + step), new PointF(x + 2 * step, y)]);
    }

    sealed class MenuColors : ProfessionalColorTable
    {
        public override Color MenuBorder => Look.Edge;
        public override Color MenuItemBorder => Look.Hover;
        public override Color MenuItemSelected => Look.Hover;
        public override Color ToolStripDropDownBackground => Look.Paper;
        public override Color ImageMarginGradientBegin => Look.Paper;
        public override Color ImageMarginGradientMiddle => Look.Paper;
        public override Color ImageMarginGradientEnd => Look.Paper;
        public override Color CheckBackground => Look.Lime;
        public override Color CheckSelectedBackground => Look.Lime;
        public override Color CheckPressedBackground => Look.Lime;
        public override Color ButtonSelectedBorder => Look.Lime;
    }
}

/// <summary>A switch. Underneath it is a check box, so the keyboard and screen readers know what it is.</summary>
sealed class Switch : CheckBox
{
    public Switch(string text, bool on, int width, Action<bool> change)
    {
        Text = text;
        Checked = on;
        Font = Look.Text;
        SetStyle(ControlStyles.UserPaint | ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer, true);
        Cursor = Cursors.Hand;
        AutoSize = false;
        Size = new Size(width, Look.Px(30));
        Margin = Padding.Empty;
        CheckedChanged += (_, _) => { Invalidate(); change(Checked); };
    }

    protected override void OnPaint(PaintEventArgs e)
    {
        var g = e.Graphics;
        g.Clear(Parent?.BackColor ?? Look.Paper);
        g.SmoothingMode = SmoothingMode.AntiAlias;
        float w = Look.Px(40), h = Look.Px(22), x = Width - w - 2, y = (Height - h) / 2f, gap = Look.Px(3);
        using var track = Look.Rounded(new RectangleF(x, y, w - 1, h - 1), h / 2 - 1);
        using var fill = new SolidBrush(Checked ? Look.Accent : Look.Edge);
        using var knob = new SolidBrush(Look.Paper);
        g.FillPath(fill, track);
        g.FillEllipse(knob, Checked ? x + w - h + gap : x + gap, y + gap, h - 2 * gap - 1, h - 2 * gap - 1);
        if (Focused && ShowFocusCues)
        {
            using var ring = new Pen(Look.Ink, 2);
            g.DrawPath(ring, track);
        }
        TextRenderer.DrawText(g, Text, Font, new Rectangle(Look.Px(3), 0, (int)x - Look.Px(11), Height), Look.Ink,
            TextFormatFlags.VerticalCenter | TextFormatFlags.Left | TextFormatFlags.NoPadding | TextFormatFlags.EndEllipsis);
    }
}

/// <summary>How much is done, or only that something is going on when that is not known.</summary>
sealed class Progress : Control
{
    readonly Timer clock = new() { Interval = 30 };
    double share = -1, place;

    public Progress(int width)
    {
        SetStyle(ControlStyles.UserPaint | ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer, true);
        Size = new Size(width, Look.Px(8));
        Margin = Padding.Empty;
        AccessibleRole = AccessibleRole.ProgressBar;
        clock.Tick += (_, _) => { place = (place + 0.012) % 1; Invalidate(); };
        clock.Start();
    }

    /// <summary>From 0 to 1, or less than 0 if it is not known.</summary>
    public double Share { set { share = value; clock.Enabled = value < 0; Invalidate(); } }

    protected override void OnPaint(PaintEventArgs e)
    {
        var g = e.Graphics;
        g.Clear(Look.Paper);
        g.SmoothingMode = SmoothingMode.AntiAlias;
        using var track = Look.Rounded(new RectangleF(0, 0, Width - 1, Height - 1), Height / 2f - 1);
        using var ground = new SolidBrush(Look.Hover);
        using var fill = new SolidBrush(Look.Accent);
        g.FillPath(ground, track);
        g.SetClip(track);
        if (share >= 0) g.FillRectangle(fill, 0, 0, (float)(Width * share), Height);
        else g.FillRectangle(fill, (float)(Width * (place * 1.3 - 0.3)), 0, Width * 0.3f, Height);
    }

    protected override void Dispose(bool all) { if (all) clock.Dispose(); base.Dispose(all); }
}

/// <summary>A QR code, always dark on white: many cameras do not read it the other way.</summary>
sealed class Code : Control
{
    static readonly int Edge = Look.Dark ? 4 : 1; // the white around it, in squares. On the white of the window there is already more
    readonly string[] rows;

    public Code(string[] rows, string address, int size)
    {
        this.rows = rows;
        var square = Math.Max(1, size / (rows.Length + 2 * Edge));
        Size = new Size(square * (rows.Length + 2 * Edge), square * (rows.Length + 2 * Edge));
        Margin = Padding.Empty;
        AccessibleRole = AccessibleRole.Graphic;
        AccessibleName = "QR " + address;
    }

    protected override void OnPaint(PaintEventArgs e)
    {
        var square = Width / (rows.Length + 2 * Edge);
        e.Graphics.Clear(Color.White);
        for (var y = 0; y < rows.Length; y++)
            for (var x = 0; x < rows.Length; x++)
                if (rows[y][x] == '1') e.Graphics.FillRectangle(Brushes.Black, (x + Edge) * square, (y + Edge) * square, square, square);
    }
}
