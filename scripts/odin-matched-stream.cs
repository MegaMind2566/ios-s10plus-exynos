/* Original fixed USERDATA31-then-BOOT14 raw transport; caller binds the handset,
 * accepted image hashes and locked read-only files. No PIT/BL/modem/EFS API.
 * Acknowledged transfer is not independent on-device byte readback or iOS boot. */
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Security.Cryptography;
using System.Text.RegularExpressions;

namespace B2L
{
    public sealed class MatchedStreamWriter
    {
        public const int PartBytes = 1048576, SequenceBytes = 30 * PartBytes;
        public const long MaximumRootBytes = 34359738368L, MaximumBootBytes = 57671680L;
        public sealed class PreparedPair
        {
            internal readonly Stream Root, Boot;
            internal readonly long RootLength, BootLength;
            internal bool Used;
            internal PreparedPair(Stream root, long rootLength, Stream boot, long bootLength)
            { Root = root; RootLength = rootLength; Boot = boot; BootLength = bootLength; }
        }
        public string Stage { get; private set; }
        public long RootBytesAcknowledged { get; private set; }
        public long BootBytesAcknowledged { get; private set; }
        public bool PayloadWriteStarted { get; private set; }
        public bool RebootRequested { get; private set; }
        private bool used, rebootCleared;
        private Stream port;
        private Stopwatch clock;

        public MatchedStreamWriter() { Stage = "CREATED"; }
        private static void Ready(Stream stream, long length)
        {
            if (stream == null || !stream.CanRead || !stream.CanSeek || stream.CanWrite ||
                stream.Length != length) throw new ArgumentException("matched_image_stream_refused");
            stream.Position = 0;
        }
        private static void Hash(Stream source, long length, string expected)
        {
            Ready(source, length);
            if (expected == null || !Regex.IsMatch(expected, "\\A[0-9a-f]{64}\\z"))
                throw new ArgumentException("matched_image_hash_format_refused");
            byte[] buffer = new byte[PartBytes];
            using (SHA256 hash = SHA256.Create())
            {
                for (long left = length; left > 0;)
                {
                    int take = (int)Math.Min(buffer.Length, left);
                    int got = source.Read(buffer, 0, take);
                    if (got < 1 || got > take) throw new IOException("matched_image_hash_read_refused");
                    hash.TransformBlock(buffer, 0, got, buffer, 0); left -= got;
                }
                if (source.ReadByte() != -1) throw new IOException("matched_image_extra_bytes");
                hash.TransformFinalBlock(new byte[0], 0, 0);
                string actual = BitConverter.ToString(hash.Hash).Replace("-", "").ToLowerInvariant();
                if (actual != expected) throw new IOException("matched_image_hash_mismatch");
            }
            Ready(source, length);
        }
        public static PreparedPair Prepare(Stream root, long rootLength, string rootHash,
                                           Stream boot, long bootLength, string bootHash)
        {
            if (rootLength < 1 || rootLength > MaximumRootBytes ||
                bootLength < 1 || bootLength > MaximumBootBytes || Object.ReferenceEquals(root, boot))
                throw new ArgumentException("matched_pair_size_or_alias_refused");
            Hash(root, rootLength, rootHash); Hash(boot, bootLength, bootHash);
            return new PreparedPair(root, rootLength, boot, bootLength);
        }
        public static IEnumerable<uint> SequenceLengths(long size)
        {
            if (size < 1 || size > MaximumRootBytes) throw new ArgumentException("matched_size_refused");
            for (long left = size; left > 0;)
            { uint take = (uint)Math.Min(SequenceBytes, left); yield return take; left -= take; }
        }
        private static void Put(byte[] data, int at, uint value)
        { for (int i = 0; i < 4; i++) data[at+i] = (byte)(value >> (8*i)); }
        private static uint Word(byte[] data, int at)
        { return (uint)data[at] | (uint)data[at+1] << 8 | (uint)data[at+2] << 16 | (uint)data[at+3] << 24; }
        private static byte[] Packet(uint kind, uint request, ulong value)
        {
            byte[] data = new byte[1024]; Put(data, 0, kind); Put(data, 4, request);
            for (int i = 0; i < 8; i++) data[8+i] = (byte)(value >> (8*i));
            return data;
        }
        public static byte[] TotalPacket(ulong total)
        {
            if (total < 2 || total > (ulong)(MaximumRootBytes + MaximumBootBytes))
                throw new ArgumentException("matched_total_size_refused");
            return Packet(100, 2, total);
        }
        private void Deadline()
        {
            if (clock.ElapsedMilliseconds >= 7200000)
                throw new TimeoutException("matched_transfer_deadline");
        }
        private void Wire(byte[] data)
        { Deadline(); port.Write(data, 0, data.Length); }
        private void Control(uint kind, uint request, ulong value)
        {
            bool allowed = (kind == 100 && ((request == 0 && value == 0) ||
                (request == 5 && value == PartBytes) || (request == 2 && value == 0))) ||
                (kind == 102 && ((request == 0 && value == 0) ||
                    (request == 2 && value > 0 && value <= SequenceBytes && value % PartBytes == 0))) ||
                (kind == 103 && value == 0 && (request == 0 || (request == 1 && rebootCleared)));
            if (!allowed) throw new InvalidOperationException("matched_control_opcode_refused");
            Wire(Packet(kind, request, value));
        }
        private byte[] Exact(int count)
        {
            byte[] data = new byte[count];
            for (int at = 0; at < count;)
            {
                Deadline(); int got = port.Read(data, at, count-at);
                if (got < 1 || got > count-at) throw new IOException("matched_response_read_refused");
                at += got;
            }
            return data;
        }
        private uint Ack(uint expected)
        {
            byte[] data = Exact(8);
            if (Word(data, 0) != expected) throw new IOException("matched_response_kind_refused");
            return Word(data, 4);
        }
        private void ZeroAck(uint kind)
        { if (Ack(kind) != 0) throw new IOException("matched_response_status_refused"); }
        private void File(Stream source, long length, uint identifier, Action<uint, long> progress)
        {
            if (identifier != 31 && identifier != 14) throw new InvalidOperationException("matched_partition_refused");
            Ready(source, length);
            Stage = identifier == 31 ? "UPLOAD_USERDATA31" : "UPLOAD_BOOT14";
            Control(102, 0, 0); ZeroAck(102);
            byte[] buffer = new byte[PartBytes];
            long acknowledged = 0;
            foreach (uint effective in SequenceLengths(length))
            {
                uint packets = (effective + PartBytes-1)/PartBytes;
                Control(102, 2, (ulong)packets * PartBytes); ZeroAck(102);
                uint remaining = effective;
                for (uint part = 0; part < packets; part++)
                {
                    Array.Clear(buffer, 0, buffer.Length);
                    int take = (int)Math.Min((uint)PartBytes, remaining);
                    for (int at = 0; at < take;)
                    {
                        Deadline(); int got = source.Read(buffer, at, take-at);
                        if (got < 1 || got > take-at) throw new IOException("matched_payload_short_read");
                        at += got;
                    }
                    PayloadWriteStarted = true;
                    Wire(buffer);
                    if (Ack(0) != part) throw new IOException("matched_payload_ack_index_refused");
                    remaining -= (uint)take;
                }
                byte[] end = Packet(102, 3, 0);
                Put(end, 12, effective); Put(end, 20, 8); Put(end, 24, identifier);
                Put(end, 28, acknowledged + effective == length ? 1U : 0U);
                Wire(end);
                int previous = port.ReadTimeout;
                try { port.ReadTimeout = 120000; ZeroAck(102); }
                finally { port.ReadTimeout = previous; }
                acknowledged += effective;
                if (identifier == 31) RootBytesAcknowledged = acknowledged;
                else BootBytesAcknowledged = acknowledged;
                if (progress != null) progress(identifier, acknowledged);
            }
            if (source.ReadByte() != -1 || source.Length != length)
                throw new IOException("matched_payload_final_extent_refused");
        }
        public void Upload(Stream stream, PreparedPair pair, Action<uint, long> progress)
        {
            if (used || pair == null || pair.Used) throw new InvalidOperationException("matched_transfer_single_use");
            used = pair.Used = true;
            Ready(pair.Root, pair.RootLength); Ready(pair.Boot, pair.BootLength);
            if (stream == null || !stream.CanRead || !stream.CanWrite || stream.CanSeek ||
                !stream.CanTimeout || stream.ReadTimeout < 1 || stream.ReadTimeout > 120000 ||
                stream.WriteTimeout < 1 || stream.WriteTimeout > 30000)
                throw new ArgumentException("matched_serial_stream_refused");
            port = stream; clock = Stopwatch.StartNew(); Stage = "HANDSHAKE";
            try
            {
                Wire(new byte[] { 79, 68, 73, 78 });
                byte[] hello = Exact(4);
                if (hello[0] != 76 || hello[1] != 79 || hello[2] != 75 || hello[3] != 69)
                    throw new IOException("matched_handshake_refused");
                Stage = "NEGOTIATE_MEASURED_LEGACY_CAPABILITY";
                Control(100, 0, 0);
                if (Ack(100) != 0x28000) throw new IOException("matched_unmeasured_capability_refused");
                Control(100, 5, PartBytes); ZeroAck(100);
                Control(100, 2, 0); ZeroAck(100);
                Wire(TotalPacket((ulong)pair.RootLength + (ulong)pair.BootLength)); ZeroAck(100);
                File(pair.Root, pair.RootLength, 31, progress);
                if (RootBytesAcknowledged != pair.RootLength) throw new IOException("matched_root_incomplete");
                File(pair.Boot, pair.BootLength, 14, progress);
                if (BootBytesAcknowledged != pair.BootLength) throw new IOException("matched_boot_incomplete");
                Control(103, 0, 0); ZeroAck(103);
                Stage = "BOTH_IMAGES_ACKNOWLEDGED_NO_REBOOT";
            }
            catch { Stage = "FAILED_AT_" + Stage; throw; }
        }
        public void RebootAfterComplete()
        {
            if (Stage != "BOTH_IMAGES_ACKNOWLEDGED_NO_REBOOT" || RebootRequested)
                throw new InvalidOperationException("matched_reboot_before_complete_refused");
            rebootCleared = true; RebootRequested = true; Stage = "REBOOT_REQUESTED_AFTER_COMPLETE";
            Control(103, 1, 0); ZeroAck(103);
            Stage = "REBOOT_ACKNOWLEDGED_AFTER_COMPLETE";
        }
    }
}
