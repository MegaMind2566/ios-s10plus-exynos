/* Original in-memory real-body control. Never opens a COM port or a file. */
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

namespace B2L
{
    public static class DvifTests
    {
        sealed class Port : Stream
        {
            public byte[] Input = new byte[0];
            public List<byte> Sent = new List<byte>();
            public int At, Chunk = 512, Writes;
            public bool Readable = true, Writeable = true, Seekable, BadRead, Eof, FailWrite;
            public override bool CanRead { get { return Readable; } }
            public override bool CanWrite { get { return Writeable; } }
            public override bool CanSeek { get { return Seekable; } }
            public override bool CanTimeout { get { return true; } }
            public override int ReadTimeout { get; set; }
            public override int WriteTimeout { get; set; }
            public override long Length { get { throw new NotSupportedException(); } }
            public override long Position { get { throw new NotSupportedException(); } set { throw new NotSupportedException(); } }
            public Port() { ReadTimeout = 500; WriteTimeout = 1000; }
            public override int Read(byte[] data, int offset, int count)
            {
                if (BadRead) return count + 1;
                if (Eof) return 0;
                if (At == Input.Length) throw new TimeoutException();
                int n = Math.Min(Math.Min(count, Chunk), Input.Length - At);
                Array.Copy(Input, At, data, offset, n); At += n;
                return n;
            }
            public override void Write(byte[] data, int offset, int count)
            {
                if (FailWrite) throw new IOException("injected_write_error");
                Writes++;
                Sent.AddRange(data.Skip(offset).Take(count));
            }
            public override void Flush() { throw new NotSupportedException(); }
            public override long Seek(long x, SeekOrigin y) { throw new NotSupportedException(); }
            public override void SetLength(long x) { throw new NotSupportedException(); }
        }
        static void Check(bool value) { if (!value) throw new Exception("dvif_control_failed"); }
        static void Refuses(Port port)
        {
            bool failed = false;
            try { DvifCapture.Query(port); } catch (Exception) { failed = true; }
            Check(failed);
        }
        public static void Run()
        {
            foreach (int length in new int[] { 1, 25, DvifCapture.MaximumReplyBytes })
            {
                Port port = new Port { Input = Enumerable.Repeat((byte)0x41, length).ToArray() };
                Check(DvifCapture.Query(port).SequenceEqual(port.Input));
                Check(port.Writes == 1 && port.Sent.SequenceEqual(new byte[] { 0x44, 0x56, 0x49, 0x46 }));
            }
            Port fragmented = new Port { Input = new byte[] { 1, 2, 3, 4, 5 }, Chunk = 1 };
            Check(DvifCapture.Query(fragmented).SequenceEqual(fragmented.Input));
            foreach (Port port in new Port[] {
                new Port { Readable = false }, new Port { Writeable = false }, new Port { Seekable = true },
                new Port { ReadTimeout = -1 }, new Port { ReadTimeout = 1001 },
                new Port { WriteTimeout = 0 }, new Port { WriteTimeout = 1001 } })
            { Refuses(port); Check(port.Writes == 0 && port.Sent.Count == 0); }
            Refuses(new Port());
            Refuses(new Port { Eof = true });
            Refuses(new Port { BadRead = true });
            Refuses(new Port { FailWrite = true });
            Refuses(new Port { Input = new byte[DvifCapture.MaximumReplyBytes + 1] });
            Refuses(new Port { Input = new byte[65], Chunk = 1 });
        }
    }
}
