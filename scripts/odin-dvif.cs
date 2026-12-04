/* Original, stateless DVIF-only capture. No session, PIT, flash or reboot API.
 * The caller owns an already selected Samsung serial stream and all raw bytes.
 * A quiet-bounded capture is not accepted device identity or lock information. */
using System;
using System.Diagnostics;
using System.IO;

namespace B2L
{
    public static class DvifCapture
    {
        public const int MaximumReplyBytes = 8192;

        public static byte[] Query(Stream port)
        {
            if (port == null || !port.CanRead || !port.CanWrite || port.CanSeek ||
                !port.CanTimeout || port.ReadTimeout < 1 || port.ReadTimeout > 1000 ||
                port.WriteTimeout < 1 || port.WriteTimeout > 1000)
                throw new ArgumentException("dvif_serial_stream_refused");
            byte[] request = { 0x44, 0x56, 0x49, 0x46 };
            port.Write(request, 0, request.Length);
            Stopwatch clock = Stopwatch.StartNew();
            using (MemoryStream reply = new MemoryStream())
            {
                byte[] buffer = new byte[512];
                for (int calls = 0; calls < 64 && clock.ElapsedMilliseconds < 5000; calls++)
                {
                    int count = Math.Min(buffer.Length, MaximumReplyBytes + 1 - (int)reply.Length);
                    int got;
                    try { got = port.Read(buffer, 0, count); }
                    catch (TimeoutException)
                    {
                        if (reply.Length == 0) throw;
                        return reply.ToArray();
                    }
                    if (got < 1 || got > count) throw new IOException("dvif_read_refused");
                    reply.Write(buffer, 0, got);
                    if (reply.Length > MaximumReplyBytes)
                        throw new InvalidDataException("dvif_reply_limit");
                }
                throw new IOException("dvif_reply_not_quiet_within_budget");
            }
        }
    }
}
