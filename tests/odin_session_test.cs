/* Original in-memory session negotiation control. No serial port or firmware. */
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

namespace B2L
{
    public static class SessionTests
    {
        static byte[] Packet(uint command, uint request, ulong value)
        {
            byte[] data = new byte[1024];
            Array.Copy(BitConverter.GetBytes(command), 0, data, 0, 4);
            Array.Copy(BitConverter.GetBytes(request), 0, data, 4, 4);
            Array.Copy(BitConverter.GetBytes(value), 0, data, 8, 8);
            return data;
        }
        static byte[] Ack(uint kind, uint value)
        { return BitConverter.GetBytes(kind).Concat(BitConverter.GetBytes(value)).ToArray(); }
        sealed class Port : Stream
        {
            public byte[] Input;
            public int At, Chunk = 8, Writes;
            public List<byte[]> Expected = new List<byte[]>();
            public override bool CanRead { get { return true; } }
            public override bool CanWrite { get { return true; } }
            public override bool CanSeek { get { return false; } }
            public override bool CanTimeout { get { return true; } }
            public override int ReadTimeout { get; set; }
            public override int WriteTimeout { get; set; }
            public override long Length { get { throw new NotSupportedException(); } }
            public override long Position { get { throw new NotSupportedException(); } set { throw new NotSupportedException(); } }
            public Port(uint capability)
            {
                ReadTimeout = WriteTimeout = 1000;
                Expected.Add(new byte[] { 0x4f, 0x44, 0x49, 0x4e });
                Expected.Add(Packet(100, 0, 0));
                byte[] replies = Ack(100, capability);
                if ((capability >> 16) == 3)
                {
                    Expected.Add(Packet(100, 5, 1048576));
                    Expected.Add(Packet(100, 2, 34383291168));
                    replies = replies.Concat(Ack(100, 0)).Concat(Ack(100, 0)).ToArray();
                }
                Expected.Add(Packet(103, 0, 0));
                Input = new byte[] { 0x4c, 0x4f, 0x4b, 0x45 }.Concat(replies).Concat(Ack(103, 0)).ToArray();
            }
            public override int Read(byte[] data, int offset, int count)
            {
                if (At == Input.Length) return 0;
                int n = Math.Min(Math.Min(count, Chunk), Input.Length-At);
                Array.Copy(Input, At, data, offset, n); At += n; return n;
            }
            public override void Write(byte[] data, int offset, int count)
            {
                Check(Writes < Expected.Count && data.Skip(offset).Take(count).SequenceEqual(Expected[Writes]));
                Writes++;
            }
            public override void Flush() { throw new NotSupportedException(); }
            public override long Seek(long x, SeekOrigin y) { throw new NotSupportedException(); }
            public override void SetLength(long x) { throw new NotSupportedException(); }
        }
        static void Check(bool value) { if (!value) throw new Exception("session_control_failed"); }
        public static void Run()
        {
            foreach (uint value in new uint[] { 0x30004, 0, 0x20000, 0x40000, 0x50000 })
            {
                Port port = new Port(value) { Chunk = 1 };
                SessionNegotiation reader = new SessionNegotiation();
                reader.Query(port);
                Check(reader.Capability == value && reader.Stage == "SESSION_ENDED_NO_REBOOT");
                Check(reader.Total64Accepted == ((value >> 16) == 3));
                Check(port.Writes == port.Expected.Count && port.At == port.Input.Length);
                bool refused = false;
                try { reader.Query(port); } catch (InvalidOperationException) { refused = true; }
                Check(refused);
            }
            foreach (int offset in new int[] { 0, 4, 12, 20, 28, 32 })
            {
                Port port = new Port(0x30004); port.Input[offset] ^= 0x7f;
                bool refused = false;
                try { new SessionNegotiation().Query(port); } catch (Exception) { refused = true; }
                Check(refused);
            }
        }
    }
}
