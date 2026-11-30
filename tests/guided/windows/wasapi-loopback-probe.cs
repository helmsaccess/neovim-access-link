using System;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Threading;
using NAudio.Wave;
using NAudio.CoreAudioApi;

internal static class LoopbackProbe
{
    private const string CableOutput = "CABLE Output (VB-Audio Virtual Cable)";

    [MTAThread]
    private static int Main(string[] args)
    {
        if (args.Length != 1 && (args.Length != 2 || args[1] != "--virtual-cable"))
        {
            Console.Error.WriteLine("Pass an isolated run directory and optionally --virtual-cable.");
            return 2;
        }

        try
        {
            string directory = Path.GetFullPath(args[0]);
            using (var devices = new MMDeviceEnumerator())
            {
                if (args.Length == 2)
                {
                    using (var endpoint = devices.EnumerateAudioEndPoints(DataFlow.Capture, DeviceState.Active)
                        .Single(device => device.FriendlyName == CableOutput))
                    using (var recorder = new WasapiCapture(endpoint))
                        Record(directory, recorder, endpoint.FriendlyName);
                }
                else
                {
                    using (var recorder = new WasapiLoopbackCapture())
                        Record(directory, recorder, "WASAPI loopback recording");
                }
            }
            File.WriteAllText(Path.Combine(directory, "wasapi.complete"), "WAV closed successfully");
            return 0;
        }
        catch (Exception error)
        {
            Console.Error.WriteLine(error);
            return 1;
        }
    }

    private static void Record(string directory, WasapiCapture recorder, string endpoint)
    {
        string output = Path.Combine(directory, "wasapi.wav");
        string ready = Path.Combine(directory, "wasapi.ready");
        string stop = Path.Combine(directory, "wasapi.stop");
        var format = new WaveFormat(48000, 16, 2);
        using (var finished = new ManualResetEvent(false))
        using (var writer = new WaveFileWriter(output, format))
        {
            recorder.WaveFormat = format;
            Exception failure = null;
            recorder.DataAvailable += (sender, eventArgs) =>
                writer.Write(eventArgs.Buffer, 0, eventArgs.BytesRecorded);
            recorder.RecordingStopped += (sender, eventArgs) =>
            {
                failure = eventArgs.Exception;
                finished.Set();
            };

            recorder.StartRecording();
            var startup = Stopwatch.StartNew();
            while (recorder.CaptureState == CaptureState.Starting)
            {
                if (startup.Elapsed > TimeSpan.FromSeconds(20))
                    throw new TimeoutException("WASAPI did not start.");
                Thread.Sleep(25);
            }
            if (recorder.CaptureState != CaptureState.Capturing)
                throw new InvalidOperationException("WASAPI stopped at startup.", failure);

            File.WriteAllText(ready, endpoint);
            var recording = Stopwatch.StartNew();
            while (!File.Exists(stop) && !finished.WaitOne(100))
            {
                if (recording.Elapsed > TimeSpan.FromMinutes(12))
                    throw new TimeoutException("The guest did not stop the WASAPI probe.");
            }

            bool stoppedEarly = !File.Exists(stop);
            recorder.StopRecording();
            if (!finished.WaitOne(TimeSpan.FromSeconds(15)))
                throw new TimeoutException("WASAPI did not finish writing.");
            if (failure != null || stoppedEarly)
                throw new InvalidOperationException("WASAPI stopped during capture.", failure);
            if (writer.Length == 0)
                throw new InvalidDataException("WASAPI captured no PCM frames.");
        }
    }
}
