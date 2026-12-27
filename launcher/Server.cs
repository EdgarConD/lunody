using System;
using System.Collections;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Net;
using System.Text;
using System.Threading;
using System.Web.Script.Serialization;

namespace Harmoscope;

/// <summary>Where another device opens the app. Without an address, there is no network.</summary>
sealed record Devices(bool On, string? Address, string[] Others, string[] Code, string Problem);

/// <summary>Where the songs are and where they usually would be, and the bytes of the copy that stayed there. It is fixed when who started the app chose the folder.</summary>
sealed record Shelf(string Folder, string Usual, bool Fixed, long Before);

/// <summary>What would happen with a folder the person chose: the songs that go there and the ones it already has. The problem is one word, or nothing.</summary>
sealed record Plan(string Folder, int Songs, long Bytes, int There, string Problem);

/// <summary>The app while it runs. window.py has the other end of the conversation.</summary>
sealed class Server(App app, Action<string> log) : IDisposable
{
    readonly Job job = new();
    Process? process;
    bool leaving;
    string? ending; // what it said before it ended

    public string? Url { get; private set; }
    public event Action? Opened;
    public event Action<Shelf>? ShelfChanged;
    public event Action<Plan>? Planned;
    /// <summary>How much of the songs is copied, from 0 to 1.</summary>
    public event Action<double>? Copying;
    /// <summary>They could not be copied, and why.</summary>
    public event Action<string>? NotCopied;
    /// <summary>The folder of the songs is not there, and the usual one. The app waits for UseFolder.</summary>
    public event Action<string, string>? Lost;
    public event Action<Devices>? DevicesChanged;
    /// <summary>Something else already answers at that address.</summary>
    public event Action<string>? Taken;
    /// <summary>It ended on its own, and why if it could say it.</summary>
    public event Action<string?>? Failed;

    public void Start(bool devices)
    {
        process = Programs.Prepare(app.Folder, app.Python, "-u -m chordmaker --window --no-browser" + (devices ? " --lan" : ""));
        process.EnableRaisingEvents = true;
        process.OutputDataReceived += (_, e) => Hear(e.Data);
        process.ErrorDataReceived += (_, e) => { if (e.Data != null) log(e.Data); };
        process.Exited += (_, _) => { Ended(); };
        process.Start();
        job.Add(process);
        process.BeginOutputReadLine();
        process.BeginErrorReadLine();
    }

    void Ended()
    {
        Thread.Sleep(300); // its last words can come after the news that it ended
        if (!leaving) Failed?.Invoke(ending);
    }

    public void LetDevicesIn(bool yes) => Tell(yes ? "devices on" : "devices off");
    public void LookAt(string folder) => Tell("songs look " + folder);
    public void TakeSongs(string folder) => Tell("songs take " + folder);
    public void UseFolder(string folder) => Tell("songs use " + folder);
    public void ForgetCopy() => Tell("songs clear");

    void Tell(string request)
    {
        try
        {
            if (process?.StandardInput.BaseStream is not { } requests) return;
            var line = Encoding.UTF8.GetBytes(request + "\n"); // StandardInput would write a path in the old alphabet of the system
            requests.Write(line, 0, line.Length);
            requests.Flush();
        }
        catch (Exception problem) when (problem is IOException or InvalidOperationException) { } // it has just ended, and Failed says so
    }

    void Hear(string? line)
    {
        if (line == null) return;
        if (!line.StartsWith("{")) { log(line); return; }
        var said = Json<Dictionary<string, object?>>(line);
        if (said.TryGetValue("failed", out var reason)) ending = (string)reason!;
        else if (said.TryGetValue("taken", out var taken))
        {
            leaving = true;
            Taken?.Invoke((string)taken!);
        }
        else if (said.TryGetValue("url", out var url))
        {
            Url = (string)url!;
            Opened?.Invoke();
        }
        else if (said.TryGetValue("folder", out var folder)) ShelfChanged?.Invoke(new Shelf((string)folder!, (string)said["usual"]!, (bool)said["fixed"]!, Convert.ToInt64(said["before"])));
        else if (said.TryGetValue("look", out var look))
            Planned?.Invoke(new Plan((string)look!, (int)said["songs"]!, Convert.ToInt64(said["bytes"]), (int)said["there"]!, (string)said["problem"]!));
        else if (said.TryGetValue("moving", out var share)) Copying?.Invoke((int)share! / 100.0);
        else if (said.TryGetValue("unmoved", out var why)) NotCopied?.Invoke((string)why!);
        else if (said.TryGetValue("lost", out var lost)) Lost?.Invoke((string)lost!, (string)said["usual"]!);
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
