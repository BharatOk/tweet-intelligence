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

            using (Process launcher = Process.Start(start))
            {
                if (launcher == null)
                {
                    WriteResponse(false, "Windows could not start the bundled launcher.");
                    return 1;
                }
                launcher.OutputDataReceived += delegate { };
                launcher.ErrorDataReceived += delegate { };
                launcher.BeginOutputReadLine();
                launcher.BeginErrorReadLine();
                if (!launcher.WaitForExit(20000))
                {
                    if (!launcher.HasExited) launcher.Kill();
                    WriteResponse(false, "The bundled launcher did not finish within 20 seconds. Check the Python environment and data folder, then retry.");
                    return 1;
                }
                launcher.WaitForExit();
                if (launcher.ExitCode != 0)
                {
                    WriteResponse(false, "The bundled launcher failed. Check .venv\\Scripts\\python.exe, port 3010, and data\\errors.log.");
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
        error = "The server process launched, but /health did not report ready within 15 seconds. Check data\\errors.log and retry.";
        for (int attempt = 0; attempt < 30; attempt++)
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
                        Convert.ToBoolean(health["ready"]))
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
