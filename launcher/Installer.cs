using System;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.IO.Compression;
using System.Net;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Threading.Tasks;

namespace Harmoscope;

/// <summary>Gets what the app needs. Everything goes in the folder of the app: nothing else in the computer changes, and deleting the folder takes it all out.</summary>
sealed class Installer(App app, Action<string> log, Action<string, double> progress)
{
    // Python as its own authors publish it for programs that bring it along. The number after it is the only file that is accepted.
    public const string PythonVersion = "3.13.17";
    const string PythonSum = "dce409744b088f94c6e37ba41f8100c384c27e029e843237364c602d30d475e5";
    const string PythonAddress = "https://api.nuget.org/v3-flatcontainer/python/" + PythonVersion + "/python." + PythonVersion + ".nupkg";
    const double PythonSize = 15, PackagesSize = 175;  // MB, to move the bar and to tell the person before
    public const double TotalSize = PythonSize + PackagesSize;

    const string Full = "El disco se llenó. Libera espacio y vuelve a intentarlo.";
    const double Room = 1.5; // GB that the disk needs while everything is unpacked

    public async Task Install(CancellationToken stop)
    {
        if (!app.Installed && Free() is { } free && free < Room) throw new IOException(Texts.T("No hay espacio en el disco para preparar Harmoscope: hacen falta {0} GB libres y quedan {1}.", Room, Math.Round(free, 1)));
        // What a person installed with the older launchers keeps its own Python.
        if (!File.Exists(app.Python) || await Run(app.Python, "-c \"import pip\"", stop) != 0)
        {
            await GetPython(stop);
            progress(Texts.T("Preparando el espacio de Harmoscope"), -1);
            await Must(app.At(".python", "tools", "python.exe"), "-m venv --clear .venv", stop);
        }
        progress(Texts.T("Buscando los paquetes"), -1);
        await Must(app.Python, "-m pip install --disable-pip-version-check --no-input --progress-bar off -e .", stop);
        app.MarkInstalled();
    }

    /// <summary>The GB free in the disk of the app. Nothing if Windows does not say it, as with a folder of the network.</summary>
    double? Free()
    {
        try { return new DriveInfo(Path.GetPathRoot(Path.GetFullPath(app.Folder))).AvailableFreeSpace / 1e9; }
        catch (Exception problem) when (problem is IOException or UnauthorizedAccessException or ArgumentException) { return null; }
    }

    async Task GetPython(CancellationToken stop)
    {
        var folder = app.At(".python");
        var done = Path.Combine(folder, "listo");
        if (File.Exists(done) && File.ReadAllText(done) == PythonVersion) return;
        if (Directory.Exists(folder)) Directory.Delete(folder, true); // one that was left halfway, or an older one
        Directory.CreateDirectory(folder);
        var package = Path.Combine(folder, "python.zip");
        var doing = Texts.T("Descargando Python {0}", PythonVersion);
        log(PythonAddress);
        progress(doing, 0);
        using (var web = new WebClient())
        using (stop.Register(web.CancelAsync))
        {
            web.DownloadProgressChanged += (_, e) => progress(doing, e.BytesReceived / 1e6 / TotalSize);
            try { await web.DownloadFileTaskAsync(PythonAddress, package); }
            catch (WebException) when (stop.IsCancellationRequested) { throw new OperationCanceledException(stop); }
            catch (WebException problem)
            {
                log(problem.ToString());
                var full = problem.InnerException is IOException { HResult: unchecked((int)0x80070070) or unchecked((int)0x80070027) };
                throw new InvalidOperationException(Texts.T(full ? Full : "No se pudo descargar Python de nuget.org. Comprueba tu conexión a internet y vuelve a intentarlo."));
            }
        }
        await Task.Run(() =>
        {
            using (var file = File.OpenRead(package))
            using (var hash = SHA256.Create())
                if (BitConverter.ToString(hash.ComputeHash(file)).Replace("-", "").ToLowerInvariant() != PythonSum)
                    throw new InvalidDataException(Texts.T("La descarga de Python llegó dañada o no es la original. No se usó."));
            ZipFile.ExtractToDirectory(package, folder);
            File.Delete(package);
        }, stop);
        File.WriteAllText(done, PythonVersion);
    }

    async Task Must(string program, string arguments, CancellationToken stop)
    {
        var code = await Run(program, arguments, stop);
        if (code != 0 && full) throw new IOException(Texts.T(Full));
        if (code != 0) throw new InvalidOperationException(Texts.T("La instalación se detuvo (código {0}). Suele ser por la conexión a internet.", code));
    }

    async Task<int> Run(string program, string arguments, CancellationToken stop)
    {
        log("> " + Path.GetFileName(program) + " " + arguments);
        using var job = new Job();
        using var process = Programs.Prepare(app.Folder, program, arguments);
        var ended = new TaskCompletionSource<int>();
        process.EnableRaisingEvents = true;
        process.Exited += (_, _) => ended.TrySetResult(0);
        process.OutputDataReceived += (_, e) => Read(e.Data);
        process.ErrorDataReceived += (_, e) => Read(e.Data);
        process.Start();
        job.Add(process);
        process.StandardInput.Close();
        process.BeginOutputReadLine();
        process.BeginErrorReadLine();
        using (stop.Register(() => { job.Dispose(); ended.TrySetCanceled(); })) await ended.Task;
        process.WaitForExit(); // until all it wrote was read
        return process.ExitCode;
    }

    double downloaded;
    bool full;

    /// <summary>What pip says, for the bar and in the words of the person.</summary>
    void Read(string? line)
    {
        if (line == null) return;
        log(line);
        full |= line.Contains("[Errno 28]") || line.Contains("No space left on device");
        var file = Regex.Match(line, @"^\s*(?:Downloading|Using cached) (?:\S*/)?([A-Za-z0-9_.]+?)-\S+ \(([\d.]+) (kB|MB)\)");
        if (file.Success)
        {
            progress(Texts.T("Descargando {0}", file.Groups[1].Value.Replace('_', '-')), Math.Min(1, (PythonSize + downloaded) / TotalSize));
            downloaded += double.Parse(file.Groups[2].Value, CultureInfo.InvariantCulture) / (file.Groups[3].Value == "kB" ? 1000 : 1);
        }
        else if (line.StartsWith("Installing collected packages")) progress(Texts.T("Instalando los paquetes. Puede tardar un par de minutos"), -1);
    }
}

static class Programs
{
    /// <summary>A program without a window of its own, whose words this one reads.</summary>
    public static Process Prepare(string folder, string program, string arguments)
    {
        var how = new ProcessStartInfo(program, arguments)
        {
            WorkingDirectory = folder, UseShellExecute = false, CreateNoWindow = true,
            RedirectStandardInput = true, RedirectStandardOutput = true, RedirectStandardError = true,
            StandardOutputEncoding = Encoding.UTF8, StandardErrorEncoding = Encoding.UTF8,
        };
        how.EnvironmentVariables["PYTHONIOENCODING"] = "utf-8";
        foreach (var name in new[] { "PYTHONHOME", "PYTHONPATH" }) how.EnvironmentVariables.Remove(name); // of another Python in the computer
        return new Process { StartInfo = how };
    }
}
