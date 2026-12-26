using System;
using System.Collections;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Net;
using System.Web.Script.Serialization;

namespace Harmoscope;

/// <summary>Where another device opens the app. Without an address, there is no network.</summary>
sealed record Devices(bool On, string? Address, string[] Others, string[] Code, string Problem);

/// <summary>The app while it runs. window.py has the other end of the conversation.</summary>
sealed class Server(App app, Action<string> log) : IDisposable
{
    readonly Job job = new();
    Process? process;
    bool leaving;

    public string? Url { get; private set; }
    /// <summary>The folder of the songs.</summary>
    public string Library { get; private set; } = "";
    public event Action? Opened;
    public event Action<Devices>? DevicesChanged;
    /// <summary>Something else already answers at that address.</summary>
    public event Action<string>? Taken;
    public event Action? Failed;

    public void Start(bool devices)
    {
        process = Programs.Prepare(app.Folder, app.Python, "-u -m chordmaker --window --no-browser" + (devices ? " --lan" : ""));
        process.EnableRaisingEvents = true;
        process.OutputDataReceived += (_, e) => Hear(e.Data);
        process.ErrorDataReceived += (_, e) => { if (e.Data != null) log(e.Data); };
        process.Exited += (_, _) => { if (!leaving) Failed?.Invoke(); };
        process.Start();
        job.Add(process);
        process.BeginOutputReadLine();
        process.BeginErrorReadLine();
    }

    public void LetDevicesIn(bool yes)
    {
        try { process?.StandardInput.WriteLine(yes ? "devices on" : "devices off"); process?.StandardInput.Flush(); }
        catch (IOException) { } // it has just ended, and Failed says so
    }

    void Hear(string? line)
    {
        if (line == null) return;
        if (!line.StartsWith("{")) { log(line); return; }
        var said = Json<Dictionary<string, object?>>(line);
        if (said.TryGetValue("taken", out var taken))
        {
            leaving = true;
            Taken?.Invoke((string)taken!);
        }
        else if (said.TryGetValue("url", out var url))
        {
            Library = (string)said["library"]!;
            Url = (string)url!;
            Opened?.Invoke();
        }
        else if (said.TryGetValue("devices", out var on))
        {
            string[] list(string name) => ((IEnumerable)said[name]!).Cast<string>().ToArray();
            DevicesChanged?.Invoke(new Devices((bool)on!, (string?)said["address"], list("others"), list("qr"), (string)said["problem"]!));
        }
    }

    /// <summary>How many things it is listening to for the person, which would be lost.</summary>
    public int Busy() => Url != null && Ask(Url + "/api/work") is { } tasks ? Json<object[]>(tasks).Length : 0;

    public static bool IsHarmoscope(string url) => Ask(url + "/api/version")?.StartsWith("{\"version\":") == true;

    static T Json<T>(string text) => new JavaScriptSerializer().Deserialize<T>(text);

    static string? Ask(string address)
    {
        try
        {
            var request = WebRequest.CreateHttp(address);
            request.Proxy = null;
            request.Timeout = request.ReadWriteTimeout = 3000;
            using var answer = request.GetResponse();
            using var reader = new StreamReader(answer.GetResponseStream()!);
            return reader.ReadToEnd();
        }
        catch (Exception problem) when (problem is WebException or IOException) { return null; }
    }

    public void Dispose()
    {
        leaving = true;
        job.Dispose();
        process?.Dispose();
    }
}
