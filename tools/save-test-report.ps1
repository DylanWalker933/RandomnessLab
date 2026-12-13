param([int]$AppProcess, [string]$Target)
$ErrorActionPreference = 'Stop'
Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
using System.Text;
public class TestSave {
    public delegate bool Callback(IntPtr handle, IntPtr unused);
    [DllImport("user32.dll")] static extern bool EnumWindows(Callback cb, IntPtr unused);
    [DllImport("user32.dll")] static extern bool EnumChildWindows(IntPtr parent, Callback cb, IntPtr unused);
    [DllImport("user32.dll")] static extern int GetWindowThreadProcessId(IntPtr h, out int pid);
    [DllImport("user32.dll", CharSet=CharSet.Unicode)] static extern int GetClassName(IntPtr h, StringBuilder text, int size);
    [DllImport("user32.dll", CharSet=CharSet.Unicode)] static extern IntPtr SendMessage(IntPtr h, int msg, int code, StringBuilder text);
    [DllImport("user32.dll")] static extern IntPtr GetDlgItem(IntPtr h, int id);
    [DllImport("user32.dll")] static extern bool PostMessage(IntPtr h, int msg, int code, int param);
    static string Class(IntPtr h) {
        var text = new StringBuilder(128);
        GetClassName(h,text,128);
        return text.ToString();
    }
    public static bool Save(int process, string path, bool trace) {
        bool saved = false;
        EnumWindows((w, _) => {
            int pid;
            GetWindowThreadProcessId(w, out pid);
            if (pid != process) return true;
            if (trace) Console.Error.WriteLine(Class(w));
            if (Class(w) != "#32770") return true;
            var button = GetDlgItem(w,1);
            EnumChildWindows(w, (c, u) => {
                if (Class(c) != "Edit") return true;
                var value = new StringBuilder(512);
                SendMessage(c,13,512,value);
                if (trace) Console.Error.WriteLine("Edit length " + value.Length + " button " + button);
                if (button == IntPtr.Zero || !value.ToString().StartsWith("RandomnessLab-")) return true;
                SendMessage(c,12,0,new StringBuilder(path));
                saved = PostMessage(button,245,0,0);
                return !saved;
            },IntPtr.Zero);
            return !saved;
        },IntPtr.Zero);
        return saved;
    }
}
"@
if (Test-Path -LiteralPath $Target) { throw 'Test file already exists' }
foreach ($attempt in 1..50) {
    if ([TestSave]::Save($AppProcess, $Target, $attempt -eq 40)) { exit 0 }
    Start-Sleep -Milliseconds 150
}
throw 'No report save dialog in the test application'
