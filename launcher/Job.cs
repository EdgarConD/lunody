using System;
using System.Diagnostics;
using System.Runtime.InteropServices;

namespace Harmoscope;

/// <summary>Programs that end when this one does, whatever the reason, with all the ones they started.</summary>
sealed class Job : IDisposable
{
    IntPtr handle = CreateJobObject(IntPtr.Zero, null);

    public Job()
    {
        var limits = new Limits { Flags = 0x2000 }; // KILL_ON_JOB_CLOSE
        SetInformationJobObject(handle, 9, ref limits, Marshal.SizeOf<Limits>());
    }

    public void Add(Process process) => AssignProcessToJobObject(handle, process.Handle);

    public void Dispose()
    {
        if (handle != IntPtr.Zero) CloseHandle(handle);
        handle = IntPtr.Zero;
    }

    /// <summary>JOBOBJECT_EXTENDED_LIMIT_INFORMATION.</summary>
    [StructLayout(LayoutKind.Sequential)]
    struct Limits
    {
        public long ProcessTime, JobTime;
        public int Flags;
        public UIntPtr MinimumWorkingSet, MaximumWorkingSet;
        public int ActiveProcesses;
        public UIntPtr Affinity;
        public int Priority, Scheduling;
        public ulong Reads, Writes, Others, BytesRead, BytesWritten, OtherBytes;
        public UIntPtr ProcessMemory, JobMemory, PeakProcessMemory, PeakJobMemory;
    }

    [DllImport("kernel32.dll", CharSet = CharSet.Unicode)] static extern IntPtr CreateJobObject(IntPtr security, string? name);
    [DllImport("kernel32.dll")] static extern bool SetInformationJobObject(IntPtr job, int kind, ref Limits limits, int size);
    [DllImport("kernel32.dll")] static extern bool AssignProcessToJobObject(IntPtr job, IntPtr process);
    [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr handle);
}
