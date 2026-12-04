/* Original control-only legacy session negotiation; no file-transfer/PIT API.
 * The caller owns target selection and the open finite-timeout serial stream.
 * Acknowledging a byte-count declaration is not partition-write acceptance. */
using System;
using System.Diagnostics;
using System.IO;
using System.Linq;

namespace B2L
{
    public sealed class SessionNegotiation
    {
        public const ulong TotalPairBytes = 34383291168UL;
        public uint Capability { get; private set; }
        public bool Total64Accepted { get; private set; }
        public string Stage { get; private set; }
        private bool used;
        private Stream port;
        private Stopwatch clock;

        private void Deadline()
        {
            if (clock.ElapsedMilliseconds >= 15000)
                throw new TimeoutException("session_control_deadline");
        }
        private static uint Word(byte[] data, int at)
        {
            return (uint)data[at] | (uint)data[at+1] << 8 |
                   (uint)data[at+2] << 16 | (uint)data[at+3] << 24;
        }
        private byte[] Exact(int count)
        {
            byte[] data = new byte[count];
            for (int at = 0; at < count;)
            {
                Deadline();
                int got = port.Read(data, at, count-at);
                if (got < 1 || got > count-at) throw new IOException("session_control_read_refused");
                at += got;
            }
            return data;
        }
        private uint Ack(uint expected)
        {
            byte[] reply = Exact(8);
            if (Word(reply, 0) != expected) throw new IOException("session_control_ack_kind_refused");
            return Word(reply, 4);
        }
        private void Send(uint command, uint request, ulong value)
        {
            bool allowed = (command == 100 && ((request == 0 && value == 0) ||
                (request == 5 && value == 1048576) || (request == 2 && value == TotalPairBytes))) ||
                (command == 103 && request == 0 && value == 0);
            if (!allowed) throw new InvalidOperationException("session_control_opcode_refused");
            Deadline();
            byte[] data = new byte[1024];
            for (int i = 0; i < 4; i++)
            {
                data[i] = (byte)(command >> (8*i)); data[4+i] = (byte)(request >> (8*i));
            }
            for (int i = 0; i < 8; i++) data[8+i] = (byte)(value >> (8*i));
            port.Write(data, 0, data.Length);
        }
        public void Query(Stream stream)
        {
            if (used) throw new InvalidOperationException("session_control_already_used");
            used = true; Stage = "VALIDATING_STREAM";
            if (stream == null || !stream.CanRead || !stream.CanWrite || stream.CanSeek ||
                !stream.CanTimeout || stream.ReadTimeout < 1 || stream.ReadTimeout > 1000 ||
                stream.WriteTimeout < 1 || stream.WriteTimeout > 1000)
                throw new ArgumentException("session_control_stream_refused");
            port = stream; clock = Stopwatch.StartNew(); Stage = "HANDSHAKE";
            byte[] handshake = { 0x4f, 0x44, 0x49, 0x4e };
            port.Write(handshake, 0, 4);
            if (!Exact(4).SequenceEqual(new byte[] { 0x4c, 0x4f, 0x4b, 0x45 }))
                throw new IOException("session_control_handshake_refused");
            Stage = "BEGIN_LEGACY_SESSION";
            Send(100, 0, 0); Capability = Ack(100);
            if ((Capability >> 16) == 3)
            {
                Stage = "NEGOTIATE_ONE_MIB_PARTS";
                Send(100, 5, 1048576);
                if (Ack(100) != 0) throw new IOException("session_part_size_refused");
                Stage = "DECLARE_COMPLETE_PAIR_SIZE_64BIT";
                Send(100, 2, TotalPairBytes);
                if (Ack(100) != 0) throw new IOException("session_total_size_refused");
                Total64Accepted = true;
            }
            Stage = "END_SESSION_WITHOUT_REBOOT";
            Send(103, 0, 0);
            if (Ack(103) != 0) throw new IOException("session_end_refused");
            Stage = "SESSION_ENDED_NO_REBOOT";
        }
    }
}
