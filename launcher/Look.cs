using System;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Runtime.InteropServices;
using System.Windows.Forms;
using Microsoft.Win32;

namespace Harmoscope;

/// <summary>The colors of frontend/src/style.css, light or dark as Windows has its apps, and the pieces the window is made of.</summary>
static class Look
{
    public static readonly bool Dark = Registry.GetValue(@"HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize", "AppsUseLightTheme", 1) is 0;
    public static readonly Color
        Paper = Pick(0xffffff, 0x171a30), Ink = Pick(0x151936, 0xe9ebf7), Soft = Pick(0x555a7b, 0xa5abcb), Accent = Pick(0x2b3373, 0xb3bcff),
        Line = Pick(0xc6cae0, 0x323860), Edge = Pick(0xaab0d0, 0x565e8f), Hover = Pick(0xe0e3f2, 0x232848), Berry = Pick(0x8a5000, 0xffc56b),
        Header = Pick(0x252c66, 0x1f2558), HeaderSoft = Pick(0xaeb6e4, 0xa5aede), Under = Color.FromArgb(0x59, 0x63, 0xb0),
        Rose = Pick(0xff93a0, 0xff93a0), RoseHover = Pick(0xffa9b3, 0xffa9b3), OnRose = Pick(0x1b1130, 0x1b1130);

    static readonly string Family = Texts.Chinese ? "Microsoft YaHei UI" : "Segoe UI";
    public static readonly Font Text = new(Family, 9.75f), Small = new(Family, 9f), Bold = new(Family, 9.75f, FontStyle.Bold), Title = new(Family, 14.25f, FontStyle.Bold),
        Address = new(Family, 10.5f, FontStyle.Bold), Link = new(Family, 9f, FontStyle.Underline);

    static readonly float Scale = GetScale();

    /// <summary>A measure in the pixels of this screen.</summary>
    public static int Px(float size) => (int)Math.Round(size * Scale);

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

    /// <summary>The mark of Brand.tsx: a lens over a chord progression, in a box of 64 by 64.</summary>
    public static void Mark(Graphics g, float x, float y, float size)
    {
        var before = g.Save();
        g.SmoothingMode = SmoothingMode.AntiAlias;
        g.TranslateTransform(x, y);
        g.ScaleTransform(size / 64, size / 64);
        float[] tops = [37, 29, 21, 33, 25];
        using (var lens = new GraphicsPath())
        using (var under = new SolidBrush(Under))
        {
            lens.AddEllipse(10, 10, 44, 44);
            g.SetClip(lens);
            for (var i = 0; i < 5; i++) g.FillRectangle(under, 12 + i * 8, tops[i], 8.2f, 40);
            g.ResetClip();
        }
        using (var rose = new SolidBrush(Rose))
            for (var i = 0; i < 5; i++) g.FillRectangle(i == 2 ? rose : Brushes.White, 12 + i * 8, tops[i], 8, 7);
        using (var ring = new Pen(Color.White, 5)) g.DrawEllipse(ring, 9, 9, 46, 46);
        g.Restore(before);
    }

    [DllImport("dwmapi.dll")] static extern int DwmSetWindowAttribute(IntPtr window, int attribute, ref int value, int size);
}

/// <summary>A button of the app: rose for the main action, with an outline for the rest.</summary>
sealed class Push : Button
{
    readonly bool main;
    bool over;

    public Push(string text, bool main, Action press)
    {
        this.main = main;
        Text = text;
        Font = main ? Look.Bold : Look.Text;
        SetStyle(ControlStyles.UserPaint | ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.ResizeRedraw, true);
        Cursor = Cursors.Hand;
        Size = Fits;
        Margin = Padding.Empty;
        Click += (_, _) => press();
    }

    public Size Fits => new(TextRenderer.MeasureText(Text, Font).Width + Look.Px(22), Look.Px(main ? 40 : 34));

    protected override void OnMouseEnter(EventArgs e) { over = true; Invalidate(); base.OnMouseEnter(e); }
    protected override void OnMouseLeave(EventArgs e) { over = false; Invalidate(); base.OnMouseLeave(e); }

    protected override void OnPaint(PaintEventArgs e)
    {
        var g = e.Graphics;
        g.Clear(Parent?.BackColor ?? Look.Paper);
        g.SmoothingMode = SmoothingMode.AntiAlias;
        using var shape = Look.Rounded(new RectangleF(1.5f, 1.5f, Width - 4, Height - 4), Look.Px(5));
        using var fill = new SolidBrush(main ? over ? Look.RoseHover : Look.Rose : over ? Look.Hover : Look.Paper);
        g.FillPath(fill, shape);
        using var edge = new Pen(Focused && ShowFocusCues ? Look.Ink : main ? fill.Color : Look.Edge, Focused && ShowFocusCues ? 2 : 1);
        g.DrawPath(edge, shape);
        TextRenderer.DrawText(g, Text, Font, ClientRectangle, main ? Look.OnRose : Look.Ink, TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter | TextFormatFlags.NoPrefix);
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
        using var fill = new SolidBrush(Look.Rose);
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
