using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Net;
using System.Text;
using System.Web.Script.Serialization;

internal static class TweetIntelligenceNativeHost
{
    private const string AllowedOrigin = "chrome-extension://jfifbdkieikenoclifikagoibdekehpf/";
    private const string HealthUrl = "http://127.0.0.1:3010/health";
    private const int MaxMessageBytes = 1024 * 1024;
    private const int MaxCapturedOutputChars = 4096;

    private static int Main(string[] args)
    {
        try
        {
            if (args.Length == 0 || !String.Equals(args[0], AllowedOrigin, StringComparison.Ordinal))
            {
                WriteResponse(false, "The caller is not the installed Tweet Intelligence extension.");
                return 1;
            }

            Dictionary<string, object> request = ReadRequest();
            if (request == null || request.Count != 1 ||
                !request.ContainsKey("action") ||
                !String.Equals(Convert.ToString(request["action"]), "START", StringComparison.Ordinal))
            {
                WriteResponse(false, "Unsupported native host request. Only action START is allowed.");
                return 1;
            }

            string projectRoot = Directory.GetParent(AppDomain.CurrentDomain.BaseDirectory.TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar)).FullName;
            string startScript = Path.Combine(projectRoot, "scripts", "start.ps1");
            if (!File.Exists(startScript))
            {
                WriteResponse(false, "The bundled scripts/start.ps1 launcher is missing. Repair the Tweet Intelligence installation.");
                return 1;
            }

            string powershell = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.System), "WindowsPowerShell", "v1.0", "powershell.exe");
            if (!File.Exists(powershell))
            {
                WriteResponse(false, "Windows PowerShell was not found at its standard system path.");
                return 1;
            }

            ProcessStartInfo start = new ProcessStartInfo();
            start.FileName = powershell;
            start.Arguments = "-NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File \"" + startScript + "\" -Background -Port 3010";
            start.WorkingDirectory = projectRoot;
            start.UseShellExecute = false;
            start.CreateNoWindow = true;
            start.RedirectStandardOutput = true;
            start.RedirectStandardError = true;

            StringBuilder standardOutput = new StringBuilder();
            StringBuilder standardError = new StringBuilder();
            DateTime launchStartedUtc = DateTime.UtcNow;
            using (Process launcher = Process.Start(start))
            {
                if (launcher == null)
                {
                    WriteResponse(false, "Windows could not start the bundled launcher.");
                    return 1;
                }
                launcher.OutputDataReceived += delegate(object sender, DataReceivedEventArgs eventArgs)
                {
                    AppendBounded(standardOutput, eventArgs.Data);
                };
                launcher.ErrorDataReceived += delegate(object sender, DataReceivedEventArgs eventArgs)
                {
                    AppendBounded(standardError, eventArgs.Data);
                };
                launcher.BeginOutputReadLine();
                launcher.BeginErrorReadLine();
                if (!launcher.WaitForExit(20000))
                {
                    if (!launcher.HasExited) launcher.Kill();
                    launcher.WaitForExit();
                    string logPath = WriteLauncherDiagnostic("timeout", -1, launchStartedUtc, standardOutput, standardError);
                    WriteResponse(false, "The bundled launcher timed out after 20 seconds. Captured output was saved to the user-local startup log: " + (logPath ?? "unavailable"));
                    return 1;
                }
                launcher.WaitForExit();
                if (launcher.ExitCode != 0)
                {
                    string logPath = WriteLauncherDiagnostic("exit", launcher.ExitCode, launchStartedUtc, standardOutput, standardError);
                    WriteResponse(false, "The bundled launcher exited with code " + launcher.ExitCode + ". Captured output was saved to the user-local startup log: " + (logPath ?? "unavailable"));
                    return 1;
                }
            }

            string healthError;
            if (!WaitForHealth(out healthError))
            {
                WriteResponse(false, healthError);
                return 1;
            }

            WriteResponse(true, "Tweet Intelligence core is ready on 127.0.0.1:3010.");
            return 0;
        }
        catch (Exception ex)
        {
            WriteResponse(false, "Native start failed: " + ex.Message);
            return 1;
        }
    }

    private static Dictionary<string, object> ReadRequest()
    {
        Stream input = Console.OpenStandardInput();
        byte[] header = ReadExactly(input, 4);
        int length = header[0] | (header[1] << 8) | (header[2] << 16) | (header[3] << 24);
        if (length < 2 || length > MaxMessageBytes) throw new InvalidDataException("Request size is invalid.");
        byte[] payload = ReadExactly(input, length);
        JavaScriptSerializer serializer = new JavaScriptSerializer();
        return serializer.Deserialize<Dictionary<string, object>>(Encoding.UTF8.GetString(payload));
    }

    private static byte[] ReadExactly(Stream stream, int count)
    {
        byte[] result = new byte[count];
        int offset = 0;
        while (offset < count)
        {
            int read = stream.Read(result, offset, count - offset);
            if (read == 0) throw new EndOfStreamException("Native messaging request ended early.");
            offset += read;
        }
        return result;
    }

    private static void AppendBounded(StringBuilder buffer, string line)
    {
        if (line == null) return;
        lock (buffer)
        {
            if (buffer.Length >= MaxCapturedOutputChars) return;
            if (buffer.Length > 0 && buffer.Length < MaxCapturedOutputChars) buffer.AppendLine();
            int remaining = MaxCapturedOutputChars - buffer.Length;
            if (line.Length > remaining) buffer.Append(line, 0, remaining);
            else buffer.Append(line);
        }
    }

    private static string WriteLauncherDiagnostic(string outcome, int exitCode, DateTime startedUtc, StringBuilder standardOutput, StringBuilder standardError)
    {
        try
        {
            string directory = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "TweetIntelligence");
            Directory.CreateDirectory(directory);
            string logPath = Path.Combine(directory, "startup-launcher.log");
            StringBuilder entry = new StringBuilder();
            entry.AppendLine("Outcome: " + outcome);
            entry.AppendLine("Started (UTC): " + startedUtc.ToString("o"));
            entry.AppendLine("Captured (UTC): " + DateTime.UtcNow.ToString("o"));
            entry.AppendLine("Elapsed milliseconds: " + (long)(DateTime.UtcNow - startedUtc).TotalMilliseconds);
            entry.AppendLine("Exit code: " + exitCode);
            lock (standardOutput) entry.AppendLine("--- stdout (bounded) ---\n" + standardOutput.ToString());
            lock (standardError) entry.AppendLine("--- stderr (bounded) ---\n" + standardError.ToString());
            entry.AppendLine();
            File.AppendAllText(logPath, entry.ToString(), new UTF8Encoding(false));
            return logPath;
        }
        catch
        {
            return null;
        }
    }

    private static void WriteResponse(bool ok, string message)
    {
        Dictionary<string, object> response = new Dictionary<string, object>();
        response["ok"] = ok;
        response["message"] = message;
        byte[] payload = Encoding.UTF8.GetBytes(new JavaScriptSerializer().Serialize(response));
        byte[] header = BitConverter.GetBytes(payload.Length);
        Stream output = Console.OpenStandardOutput();
        output.Write(header, 0, header.Length);
        output.Write(payload, 0, payload.Length);
        output.Flush();
    }

    private static bool WaitForHealth(out string error)
    {
        error = "The server process launched, but /health did not report ready within 120 seconds. Check %LOCALAPPDATA%\\TweetIntelligence\\core.stderr.log.";
        Stopwatch deadline = Stopwatch.StartNew();
        while (deadline.ElapsedMilliseconds < 120000)
        {
            try
            {
                HttpWebRequest request = (HttpWebRequest)WebRequest.Create(HealthUrl);
                request.Method = "GET";
                request.Timeout = 1000;
                request.ReadWriteTimeout = 1000;
                using (HttpWebResponse response = (HttpWebResponse)request.GetResponse())
                using (StreamReader reader = new StreamReader(response.GetResponseStream()))
                {
                    string body = reader.ReadToEnd();
                    Dictionary<string, object> envelope = new JavaScriptSerializer().Deserialize<Dictionary<string, object>>(body);
                    Dictionary<string, object> health = envelope != null && envelope.ContainsKey("data")
                        ? envelope["data"] as Dictionary<string, object>
                        : null;
                    if ((int)response.StatusCode == 200 && envelope != null && envelope.ContainsKey("ok") &&
                        Convert.ToBoolean(envelope["ok"]) && health != null && health.ContainsKey("ready") &&
                        Convert.ToBoolean(health["ready"]) && health.ContainsKey("product") &&
                        String.Equals(Convert.ToString(health["product"]), "Tweet Intelligence", StringComparison.Ordinal))
                        return true;
                    error = "A process answered on port 3010, but it did not return a healthy Tweet Intelligence /health response. Another application may own the port.";
                    return false;
                }
            }
            catch (WebException)
            {
                System.Threading.Thread.Sleep(500);
            }
        }
        return false;
    }
}
