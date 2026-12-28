using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text.RegularExpressions;
using System.Threading;
using Microsoft.Win32;

namespace Lunody;

/// <summary>Takes Lunody out of the computer. It only deletes what it knows is its own, in case the person keeps other things in the same folders.</summary>
sealed class Uninstaller
{
    const string Entries = @"Software\Microsoft\Windows\CurrentVersion\Uninstall\", Entry = Entries + "Lunody"; // in the list of apps of Windows
    const string Former = "Harmoscope"; // its name until version 0.47
    static readonly string[] Fetched = [".venv", ".python", "chord_maker.egg-info"];
    // The last three are how the program knows its folder, so they go last: if something was open, this can be asked for again.
    static readonly string[] Shipped = ["frontend", "launcher", "licenses", "tests", "tools", "mac", ".github", ".gitattributes", ".gitignore", "LICENSE", "README.md", "README.es.md", "README.en.md", "README.zh-CN.md", "docs", "iniciar.sh", "chordmaker", "pyproject.toml", "Harmoscope.exe", "Lunody.exe"];
    // Next to the songs. One by one, because until version 0.41 that folder could be one that the person already had.
    static readonly string[] Beside = [@"models\placer", @"models\writer", @"secure\certificate.pem", @"secure\key.pem", "other-devices", "written", "bands", "computer"];

    readonly string folder;

    public Uninstaller(App app)
    {
        if (!app.Exists) throw new InvalidOperationException(app.Folder);
        folder = app.Folder;
        Source = Directory.Exists(app.At(".git")) || File.Exists(app.At(".git"));
        Libraries = App.Libraries.Where(Directory.Exists).ToArray();
        Songs = Libraries.Concat(Libraries.SelectMany(Copies)).SelectMany(Directory.GetDirectories).Count(IsSong);
    }

    /// <summary>Whether this is where someone works on the code. Then the code stays.</summary>
    public readonly bool Source;
    public readonly string[] Libraries;
    public readonly int Songs;

    /// <summary>The ones that stayed when the person chose another folder. What is in that one is never touched: other computers may use it.</summary>
    static string[] Copies(string library) => Directory.Exists(Path.Combine(library, "before")) ? Directory.GetDirectories(Path.Combine(library, "before")) : [];

    static bool IsSong(string path) => File.Exists(Path.Combine(path, "song.json"));

    /// <summary>What this deletes besides the songs, in bytes.</summary>
    public long Size() => Own.Concat(Libraries.SelectMany(one => Beside.Select(name => Path.Combine(one, name)))).Sum(Weigh);

    IEnumerable<string> Own => (Source ? Fetched : Fetched.Concat(Shipped)).Select(name => Path.Combine(folder, name));

    static long Weigh(string path) => File.Exists(path) ? new FileInfo(path).Length
        : Directory.Exists(path) ? new DirectoryInfo(path).EnumerateFiles("*", SearchOption.AllDirectories).Sum(file => file.Length) : 0;

    /// <summary>Everything can be done again if something was open.</summary>
    public void Remove(bool songs)
    {
        foreach (var path in Own) Delete(path);
        foreach (var library in Libraries)
        {
            foreach (var name in Beside) Delete(Path.Combine(library, name));
            foreach (var name in new[] { "models", "secure" }) DeleteEmpty(Path.Combine(library, name));
            // A song that was left halfway has no song.json, but its name is one that the app gives.
            if (songs && Directory.Exists(library))
                foreach (var song in Directory.GetDirectories(library))
                    if (IsSong(song) || Regex.IsMatch(Path.GetFileName(song), "^[0-9a-f]{12}$")) Delete(song);
            foreach (var copy in Copies(library))
            {
                if (songs)
                    foreach (var song in Directory.GetDirectories(copy).Where(IsSong)) Delete(song);
                DeleteEmpty(copy);
            }
            DeleteEmpty(Path.Combine(library, "before"));
            DeleteEmpty(library);
        }
        Settings.Forget();
        DeleteEmpty(Settings.Folder);
        if (!Source) DeleteEmpty(folder);
        Registry.CurrentUser.DeleteSubKeyTree(Entry, false);
    }

    static void Delete(string path)
    {
        for (var tries = 0; ; tries++)
        {
            try
            {
                if (Directory.Exists(path)) Directory.Delete(path, true);
                else if (File.Exists(path)) File.Delete(path);
                return;
            }
            catch (Exception problem) when (tries < 8 && (problem is IOException or UnauthorizedAccessException)) { Thread.Sleep(250); } // programs take a moment to let go
        }
    }

    static void DeleteEmpty(string path)
    {
        if (Directory.Exists(path) && !Directory.EnumerateFileSystemEntries(path).Any()) Directory.Delete(path);
    }

    /// <summary>A program cannot delete itself, so a copy of this one does the work from the temporary folder.</summary>
    public static void Leave(App app, bool songs)
    {
        var place = Path.Combine(Path.GetTempPath(), "Lunody-" + Guid.NewGuid().ToString("N").Substring(0, 8));
        Directory.CreateDirectory(place);
        var copy = Path.Combine(place, "Lunody.exe");
        File.Copy(Assembly.GetExecutingAssembly().Location, copy);
        var how = $"--remove \"{app.Folder.TrimEnd('\\')}\" {Process.GetCurrentProcess().Id} {(songs ? "songs" : "keep")} {Texts.Language}";
        Process.Start(new ProcessStartInfo(copy, how) { UseShellExecute = false, WorkingDirectory = place })?.Dispose();
    }

    /// <summary>Puts Lunody in the list of apps of Windows, which is where people look to take a program out.</summary>
    public static void Register(App app)
    {
        try
        {
            string? where;
            using (var former = Registry.CurrentUser.OpenSubKey(Entries + Former)) where = former?.GetValue("InstallLocation") as string;
            if (where == app.Folder) Registry.CurrentUser.DeleteSubKeyTree(Entries + Former, false);
            using var entry = Registry.CurrentUser.CreateSubKey(Entry);
            if (entry.GetValue("InstallLocation") as string == app.Folder && entry.GetValue("DisplayVersion") as string == app.Version) return;
            var program = Assembly.GetExecutingAssembly().Location;
            entry.SetValue("DisplayName", "Lunody");
            entry.SetValue("Publisher", "EdgarConD");
            entry.SetValue("URLInfoAbout", app.Repository);
            entry.SetValue("DisplayIcon", program);
            entry.SetValue("UninstallString", $"\"{program}\" --uninstall");
            entry.SetValue("NoModify", 1);
            entry.SetValue("NoRepair", 1);
            entry.SetValue("EstimatedSize", (int)(new Uninstaller(app).Size() / 1024));
            entry.SetValue("InstallLocation", app.Folder);
            entry.SetValue("DisplayVersion", app.Version);
        }
        catch (Exception problem) when (problem is IOException or UnauthorizedAccessException or System.Security.SecurityException) { } // the window can still do it
    }
}
