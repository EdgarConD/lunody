using System;
using System.Drawing;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Threading;
using System.Windows.Forms;

[assembly: AssemblyMetadata("Repository", "https://github.com/EdgarConD/harmoscope")]

namespace Harmoscope;

/// <summary>Opens Harmoscope on Windows: gets what it needs the first time, starts it and says where it is.</summary>
static class Program
{
    /// <summary>The second time someone opens the program, this asks the first one to come forward.</summary>
    public static readonly int ComeForward = RegisterWindowMessage("Harmoscope.ComeForward");

    [STAThread]
    static void Main()
    {
        using var only = new Mutex(true, "Harmoscope.Window", out var first);
        if (!first)
        {
            PostMessage(new IntPtr(0xffff), ComeForward, IntPtr.Zero, IntPtr.Zero);
            return;
        }
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        var folder = new App(Path.GetDirectoryName(Assembly.GetExecutingAssembly().Location)!);
        Application.Run(new MainWindow(folder, Icon.ExtractAssociatedIcon(Assembly.GetExecutingAssembly().Location)));
    }

    [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int RegisterWindowMessage(string name);
    [DllImport("user32.dll")] static extern bool PostMessage(IntPtr window, int message, IntPtr a, IntPtr b);
}
