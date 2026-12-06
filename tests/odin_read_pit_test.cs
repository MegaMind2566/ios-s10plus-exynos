/* Original in-memory protocol transcript; never opens hardware or writes a file. */
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

namespace B2L
{
    public static class PitReadTests
    {
        static byte[] Packet(uint command, uint request, uint value)
        {
            byte[] data = new byte[1024];
            Array.Copy(BitConverter.GetBytes(command), 0, data, 0, 4);
            Array.Copy(BitConverter.GetBytes(request), 0, data, 4, 4);
            Array.Copy(BitConverter.GetBytes(value), 0, data, 8, 4);
            return data;
        }
        static byte[] Ack(uint command, uint value)
        { return BitConverter.GetBytes(command).Concat(BitConverter.GetBytes(value)).ToArray(); }
        sealed class Port : Stream
        {
            public byte[] Input, Data;
            public List<byte[]> Expected = new List<byte[]>();
            public List<byte[]> Sent = new List<byte[]>();
            public int At, Chunk = 512;
            public bool Readable = true, Writeable = true, Seekable, Timed = true, BadRead, FailWrite;
            public override bool CanRead { get { return Readable; } }
            public override bool CanWrite { get { return Writeable; } }
            public override bool CanSeek { get { return Seekable; } }
            public override bool CanTimeout { get { return Timed; } }
            public override int ReadTimeout { get; set; }
            public override int WriteTimeout { get; set; }
            public override long Length { get { throw new NotSupportedException(); } }
            public override long Position { get { throw new NotSupportedException(); } set { throw new NotSupportedException(); } }
            public Port(int length)
            {
                ReadTimeout = 1000; WriteTimeout = 1000;
                Data = Enumerable.Range(0, length).Select(x => (byte)(x % 251)).ToArray();
                Expected.Add(new byte[] { 0x4f, 0x44, 0x49, 0x4e });
                Expected.Add(Packet(100, 0, 0));
                Expected.Add(Packet(101, 1, 0));
                for (uint index = 0; index < (length + 499)/500; index++)
                    Expected.Add(Packet(101, 2, index));
                Expected.Add(Packet(101, 3, 0));
                Expected.Add(Packet(103, 0, 0));
                Input = new byte[] { 0x4c, 0x4f, 0x4b, 0x45 }
                    .Concat(Ack(100, 0x30004)).Concat(Ack(101, (uint)length)).Concat(Data)
                    .Concat(Ack(101, 0)).Concat(Ack(103, 0)).ToArray();
            }
            public override int Read(byte[] data, int offset, int count)
            {
                if (BadRead) return count+1;
                if (At == Input.Length) return 0;
                int n = Math.Min(Math.Min(count, Chunk), Input.Length-At);
                Array.Copy(Input, At, data, offset, n); At += n;
                return n;
            }
            public override void Write(byte[] data, int offset, int count)
            {
                if (FailWrite) throw new IOException("injected_write_error");
                byte[] copy = data.Skip(offset).Take(count).ToArray();
                Check(Sent.Count < Expected.Count && copy.SequenceEqual(Expected[Sent.Count]));
                Sent.Add(copy);
            }
            public override void Flush() { throw new NotSupportedException(); }
            public override long Seek(long x, SeekOrigin y) { throw new NotSupportedException(); }
            public override void SetLength(long x) { throw new NotSupportedException(); }
        }
        static void Check(bool value) { if (!value) throw new Exception("readonly_PIT_control_failed"); }
        static void Refuses(Port port)
        {
            bool failed = false;
            try { new PitReadOnly().Query(port); } catch (Exception) { failed = true; }
            Check(failed);
        }
        public static void Run()
        {
            Check(BitConverter.IsLittleEndian);
            foreach (int length in new int[] { 28, 500, 501, 6224, 65536 })
            {
                Port port = new Port(length);
                PitReadOnly reader = new PitReadOnly();
                Check(reader.Query(port).SequenceEqual(port.Data));
                Check(port.Sent.Count == port.Expected.Count && port.At == port.Input.Length);
                Check(reader.Stage == "SESSION_ENDED_NO_REBOOT");
                bool refused = false;
                try { reader.Query(port); } catch (InvalidOperationException) { refused = true; }
                Check(refused && port.Sent.Count == port.Expected.Count);
            }
            Port fragmented = new Port(6224) { Chunk = 1 };
            Check(new PitReadOnly().Query(fragmented).SequenceEqual(fragmented.Data));
            Refuses(null);
            foreach (Port port in new Port[] {
                new Port(28) { Readable = false }, new Port(28) { Writeable = false },
                new Port(28) { Seekable = true }, new Port(28) { Timed = false },
                new Port(28) { ReadTimeout = -1 }, new Port(28) { WriteTimeout = 1001 } })
            { Refuses(port); Check(port.Sent.Count == 0); }
            Refuses(new Port(0)); Refuses(new Port(27)); Refuses(new Port(65537));
            Refuses(new Port(28) { BadRead = true }); Refuses(new Port(28) { FailWrite = true });
            foreach (int offset in new int[] { 0, 4, 12, 20+28, 28+28 })
            {
                Port port = new Port(28); port.Input[offset] ^= 0x7f; Refuses(port);
            }
            foreach (int length in new int[] { 0, 3, 7, 17, 25, 50, 55, 60 })
            { Port port = new Port(28); port.Input = port.Input.Take(length).ToArray(); Refuses(port); }
        }
    }
}
