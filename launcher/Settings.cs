using System;
using System.Collections.Generic;
using System.IO;
using System.Web.Script.Serialization;

namespace Lunody;

/// <summary>What the person chose in the window. It is kept in the folder that Windows gives to each program for the things of one computer.</summary>
static class Settings
{
    public static readonly string Folder = Renamed("Harmoscope", "Lunody");
    static readonly string Kept = Path.Combine(Folder, "settings.json");
    static readonly Dictionary<string, object?> Values = Read();

    /// <summary>Whether other devices can open the app.</summary>
    public static bool Devices { get => Values.TryGetValue("devices", out var on) && on is true; set => Keep("devices", value); }

    /// <summary>es, en or zh. Nothing if the person never chose one.</summary>
    public static string? Language { get => Values.TryGetValue("language", out var one) ? one as string : null; set => Keep("language", value); }

    /// <summary>The app had another name until version 0.47, and its folder too. It changes whole, or the old one is used until the next time. place.py does the same.</summary>
    static string Renamed(string old, string now)
    {
        var shared = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
        (old, now) = (Path.Combine(shared, old), Path.Combine(shared, now));
        if (Directory.Exists(now) || !Directory.Exists(old)) return now;
        try { Directory.Move(old, now); }
        catch (Exception problem) when (problem is IOException or UnauthorizedAccessException) { return old; }
        return now;
    }

    static Dictionary<string, object?> Read()
    {
        try { return new JavaScriptSerializer().Deserialize<Dictionary<string, object?>>(File.ReadAllText(Kept)) ?? []; }
        catch (Exception problem) when (problem is IOException or UnauthorizedAccessException or ArgumentException) { return []; }
    }

    static void Keep(string name, object? value)
    {
        Values[name] = value;
        try
        {
            Directory.CreateDirectory(Folder);
            File.WriteAllText(Kept, new JavaScriptSerializer().Serialize(Values));
        }
        catch (Exception problem) when (problem is IOException or UnauthorizedAccessException) { } // it only means asking again next time
    }

    public static void Forget()
    {
        if (File.Exists(Kept)) File.Delete(Kept);
    }
}
