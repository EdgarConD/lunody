using System;
using System.IO;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;

namespace Harmoscope;

/// <summary>The folder of the app: where its things are and what it says about itself.</summary>
sealed class App
{
    public readonly string Folder;
    readonly string about = "", project = "";

    public App(string folder)
    {
        Folder = folder;
        if (!File.Exists(At("chordmaker", "__init__.py")) || !File.Exists(At("pyproject.toml"))) return;
        about = File.ReadAllText(At("chordmaker", "__init__.py"));
        project = File.ReadAllText(At("pyproject.toml"));
    }

    public bool Exists => about != "";
    public string Version => Said("__version__");
    public string Repository => "https://" + Said("REPOSITORY");
    public string Donations => "https://" + Said("DONATIONS");
    public string Python => At(".venv", "Scripts", "python.exe");

    /// <summary>Written when everything was installed. It says which packages those were, to know when a new version needs others.</summary>
    string Stamp => At(".venv", "listo");
    public bool Installed => File.Exists(Python) && File.Exists(Stamp);
    public bool UpToDate => Installed && File.ReadAllText(Stamp).Trim() == Needs;
    public void MarkInstalled() => File.WriteAllText(Stamp, Needs);

    /// <summary>The environment of Python has the whole path of the Python that came with the app, which stops being true when the person moves the folder or changes its name.</summary>
    public void FollowFolder()
    {
        var file = At(".venv", "pyvenv.cfg");
        if (!File.Exists(file) || !File.Exists(At(".python", "tools", "python.exe"))) return;
        var said = File.ReadAllText(file);
        var before = Regex.Match(said, @"^home = (.+)\\\.python\\tools\s*$", RegexOptions.Multiline).Groups[1].Value;
        if (before != "" && before != Folder.TrimEnd('\\')) File.WriteAllText(file, said.Replace(before, Folder.TrimEnd('\\')));
    }

    string Needs
    {
        get
        {
            using var hash = SHA256.Create();
            var packages = Regex.Match(project, @"^dependencies = \[.*?^\]", RegexOptions.Multiline | RegexOptions.Singleline).Value;
            return BitConverter.ToString(hash.ComputeHash(Encoding.UTF8.GetBytes(packages.Replace("\r", "")))).Replace("-", "").ToLowerInvariant();
        }
    }

    /// <summary>Where the songs usually are, as place.py says: now, and until version 0.41.</summary>
    public static string[] Libraries
    {
        get
        {
            var chosen = Environment.GetEnvironmentVariable("CHORD_MAKER_DATA");
            return !string.IsNullOrEmpty(chosen) ? [chosen]
                : [Path.Combine(Settings.Folder, "library"), Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile), "Chord Maker")];
        }
    }

    /// <summary>The folder the person chose for the songs, if it is not the usual one. place.py writes it.</summary>
    public static string? Chosen
    {
        get
        {
            var kept = Path.Combine(Settings.Folder, "library.txt");
            try { return File.Exists(kept) && File.ReadAllText(kept).Trim() is { Length: > 0 } folder ? folder : null; }
            catch (Exception problem) when (problem is IOException or UnauthorizedAccessException) { return null; }
        }
    }

    public string At(params string[] parts) => Path.Combine(Folder, Path.Combine(parts));
    string Said(string name) => Regex.Match(about, $"^{name} = \"(.*)\"", RegexOptions.Multiline).Groups[1].Value;
}
