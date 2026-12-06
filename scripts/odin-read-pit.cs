/* Original fixed read-only legacy Odin/PIT sequence over a caller-owned stream.
 * No flash, repartition, total-image-size, arbitrary-command or reboot API.
 * Returned bytes still require an independent PIT/layout/target comparison. */
using System;
using System.Diagnostics;
using System.IO;
using System.Linq;

namespace B2L
{
    public sealed class PitReadOnly
    {
        public const int MaximumPitBytes = 65536;
        public string Stage { get; private set; }
        public uint BeginCapability { get; private set; }
        private bool used;
        private Stream port;
        private Stopwatch clock;

        public PitReadOnly() { Stage = "CREATED"; }

        private void Deadline()
        {
            if (clock.ElapsedMilliseconds >= 30000)
                throw new TimeoutException("readonly_PIT_deadline");
        }
        private static uint Word(byte[] data, int at)
        {
            return (uint)data[at] | (uint)data[at+1] << 8 |
                   (uint)data[at+2] << 16 | (uint)data[at+3] << 24;
        }
        private static void Put(byte[] data, int at, uint value)
        {
            for (int i = 0; i < 4; i++) data[at+i] = (byte)(value >> (8*i));
        }
        private byte[] Exact(int count)
        {
            byte[] data = new byte[count];
            for (int at = 0; at < count;)
            {
                Deadline();
                int got = port.Read(data, at, count-at);
                if (got < 1 || got > count-at) throw new IOException("readonly_PIT_short_or_invalid_read");
                at += got;
            }
            return data;
        }
        private void Send(uint command, uint request, uint value)
        {
            bool allowed = (command == 100 && request == 0 && value == 0) ||
                (command == 101 && (((request == 1 || request == 3) && value == 0) ||
                    (request == 2 && value < (MaximumPitBytes+499)/500))) ||
                (command == 103 && request == 0 && value == 0);
            if (!allowed) throw new InvalidOperationException("readonly_PIT_opcode_refused");
            Deadline();
            byte[] packet = new byte[1024];
            Put(packet, 0, command); Put(packet, 4, request); Put(packet, 8, value);
            port.Write(packet, 0, packet.Length);
        }
        private uint Ack(uint expected)
        {
            byte[] reply = Exact(8);
            if (Word(reply, 0) != expected) throw new IOException("readonly_PIT_response_kind_refused");
            return Word(reply, 4);
        }
        public byte[] Query(Stream stream)
        {
            if (used) throw new InvalidOperationException("readonly_PIT_probe_already_used");
            used = true;
            Stage = "VALIDATING_STREAM";
            if (stream == null || !stream.CanRead || !stream.CanWrite || stream.CanSeek ||
                !stream.CanTimeout || stream.ReadTimeout < 1 || stream.ReadTimeout > 1000 ||
                stream.WriteTimeout < 1 || stream.WriteTimeout > 1000)
                throw new ArgumentException("readonly_PIT_stream_refused");
            port = stream; clock = Stopwatch.StartNew();
            Stage = "HANDSHAKE";
            byte[] handshake = { 0x4f, 0x44, 0x49, 0x4e };
            port.Write(handshake, 0, handshake.Length);
            if (!Exact(4).SequenceEqual(new byte[] { 0x4c, 0x4f, 0x4b, 0x45 }))
                throw new IOException("readonly_PIT_handshake_refused");
            Stage = "BEGIN_SESSION_ZERO_UPLOAD_BYTES";
            Send(100, 0, 0);
            // Capability is opaque: no file-transfer negotiation is performed.
            BeginCapability = Ack(100);
            Stage = "REQUEST_PIT_SIZE";
            Send(101, 1, 0);
            uint size = Ack(101);
            if (size < 28 || size > MaximumPitBytes) throw new IOException("readonly_PIT_size_refused");
            byte[] pit = new byte[(int)size];
            Stage = "READ_PIT_PARTS";
            for (int at = 0, index = 0; at < pit.Length; index++)
            {
                int take = Math.Min(500, pit.Length-at);
                Send(101, 2, (uint)index);
                Array.Copy(Exact(take), 0, pit, at, take);
                at += take;
            }
            Stage = "END_PIT_READ";
            Send(101, 3, 0); Ack(101);
            Stage = "END_SESSION_WITHOUT_REBOOT";
            Send(103, 0, 0); Ack(103);
            Stage = "SESSION_ENDED_NO_REBOOT";
            return pit;
        }
    }
}
