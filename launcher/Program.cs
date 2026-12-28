using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Threading;
using System.Windows.Forms;

[assembly: AssemblyMetadata("Repository", "https://github.com/EdgarConD/lunody")]

namespace Lunody;

/// <summary>Opens Lunody on Windows: gets what it needs the first time, starts it and says where it is.</summary>
static class Program
{
    /// <summary>The second time someone opens the program, this asks the first one to come forward. It carries a 1 to also ask it about uninstalling.</summary>
    public static readonly int ComeForward = RegisterWindowMessage("Harmoscope.ComeForward");

    /// <summary>--uninstall is what the list of apps of Windows runs. --remove is for the copy that Uninstaller.Leave makes.</summary>
    [STAThread]
    static void Main(string[] asked)
    {
        var program = Assembly.GetExecutingAssembly().Location;
        var (leaving, removing) = (asked.Length > 0 && asked[0] == "--uninstall", asked.Length == 5 && asked[0] == "--remove");
        if (removing) WaitFor(int.Parse(asked[2]));
        // The name of the app until version 0.47: two copies, one of them older, must not use the same songs at once.
        using var only = new Mutex(true, "Harmoscope.Window", out var first);
        if (!first)
        {
            PostMessage(new IntPtr(0xffff), ComeForward, new IntPtr(leaving ? 1 : 0), IntPtr.Zero);
            return;
        }
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        if (removing) Texts.Language = asked[4];
        var app = new App(removing ? asked[1] : Path.GetDirectoryName(program)!);
        Action<MainWindow> begin = removing ? window => window.Remove(asked[3] == "songs") : leaving ? window => window.AskToUninstall() : window => window.Begin();
        Application.Run(new MainWindow(app, Icon.ExtractAssociatedIcon(program), begin));
    }

    static void WaitFor(int process)
    {
        try { using var other = Process.GetProcessById(process); other.WaitForExit(15000); }
        catch (ArgumentException) { } // it has already ended
    }

    [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int RegisterWindowMessage(string name);
    [DllImport("user32.dll")] static extern bool PostMessage(IntPtr window, int message, IntPtr a, IntPtr b);
}
