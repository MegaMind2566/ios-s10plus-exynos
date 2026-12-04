/* Original host-only boundary diagnostic. No COM port, handset or image file.
 * The transport below is an inert model, not an emulation of Samsung firmware.
 * Keep the actual failed sender and its original controls unchanged. */
using System;
using System.IO;
using System.Security.Cryptography;

namespace B2L
{
    public static class MatchedStreamBoundaryTests
    {
        const int Part = 1048576;
        const long Cut = 240L * Part, RootSize = 270L * Part + 17, BootSize = Part + 7;
        // Independently computed with Python hashlib, not the source stream below.
        const string RootHash = "461dcc048601a1cff894a66f1f8c6b0d3371510d3a49b66f303d7ded9bf15030";
        const string BootHash = "818268f6646417cb1ba80cb745405a8ed5bca5c1faeab0e20b3d0e62df8cb826";
        static void Check(bool value)
        { if (!value) throw new Exception("matched_boundary_control_failed"); }
        static string Hex(byte[] value)
        { return BitConverter.ToString(value).Replace("-", "").ToLowerInvariant(); }

        sealed class Image : Stream
        {
            readonly long size;
            long position;
            public bool FailReads;
            public readonly IOException Failure;
            public Image(long size, IOException failure) { this.size = size; Failure = failure; }
            public override bool CanRead { get { return true; } }
            public override bool CanSeek { get { return true; } }
            public override bool CanWrite { get { return false; } }
            public override long Length { get { return size; } }
            public override long Position {
                get { return position; }
                set { Check(value >= 0 && value <= size); position = value; }
            }
            public override int Read(byte[] data, int offset, int count)
            {
                if (FailReads && position >= Cut) throw Failure;
                int take = (int)Math.Min(Math.Min(count, 65537), size-position);
                if (take == 0) return 0;
                Array.Clear(data, offset, take);
                long end = position + take;
                for (long block = position/Part; block <= (end-1)/Part; block++)
                    for (int j = 0; j < 8; j++)
                    {
                        long first = block*Part+j, last = block*Part+Part-8+j;
                        if (first >= position && first < end)
                            data[offset+(int)(first-position)] = (byte)(block >> (8*j));
                        if (last >= position && last < end)
                            data[offset+(int)(last-position)] = (byte)(~block >> (8*j));
                    }
                position = end; return take;
            }
            public override long Seek(long x, SeekOrigin y) { throw new NotSupportedException(); }
            public override void Flush() { throw new NotSupportedException(); }
            public override void SetLength(long x) { throw new NotSupportedException(); }
            public override void Write(byte[] x, int a, int n) { throw new NotSupportedException(); }
        }

        sealed class Sink : Stream
        {
            readonly string fault;
            public readonly IOException Failure;
            byte[] reply = new byte[0];
            int replyAt, setup, file, phase;
            long fileBytes, sequenceBytes, effective, inSequence;
            uint partIndex;
            SHA256 digest;
            public int Writes, RootSequences, BootStarts;
            public bool Ended, FaultSeen;
            bool failReply;
            public Sink(string fault, IOException failure)
            { this.fault = fault; Failure = failure; ReadTimeout = WriteTimeout = 1000; }
            public override bool CanRead { get { return true; } }
            public override bool CanWrite { get { return true; } }
            public override bool CanSeek { get { return false; } }
            public override bool CanTimeout { get { return true; } }
            public override int ReadTimeout { get; set; }
            public override int WriteTimeout { get; set; }
            public override long Length { get { throw new NotSupportedException(); } }
            public override long Position {
                get { throw new NotSupportedException(); }
                set { throw new NotSupportedException(); }
            }
            void Ack(uint kind, uint value)
            {
                reply = new byte[8]; replyAt = 0;
                Array.Copy(BitConverter.GetBytes(kind), 0, reply, 0, 4);
                Array.Copy(BitConverter.GetBytes(value), 0, reply, 4, 4);
            }
            static void Command(byte[] data, int at, int count, uint kind, uint sub, ulong value)
            {
                Check(count == 1024);
                byte[] expected = new byte[1024];
                Array.Copy(BitConverter.GetBytes(kind), 0, expected, 0, 4);
                Array.Copy(BitConverter.GetBytes(sub), 0, expected, 4, 4);
                Array.Copy(BitConverter.GetBytes(value), 0, expected, 8, 8);
                for (int i = 0; i < count; i++) Check(data[at+i] == expected[i]);
            }
            public override void Write(byte[] data, int at, int count)
            {
                Check(!FaultSeen && replyAt == reply.Length); Writes++;
                if (setup < 5)
                {
                    if (setup == 0)
                    {
                        Check(count == 4 && data[at] == 79 && data[at+1] == 68 &&
                            data[at+2] == 73 && data[at+3] == 78);
                        reply = new byte[] { 76, 79, 75, 69 }; replyAt = 0;
                    }
                    else
                    {
                        uint sub = setup == 1 ? 0U : setup == 2 ? 5U : 2U;
                        ulong value = setup == 2 ? (ulong)Part :
                            setup == 4 ? (ulong)(RootSize+BootSize) : 0UL;
                        Command(data, at, count, 100, sub, value);
                        Ack(100, setup == 1 ? 0x28000U : 0U);
                    }
                    setup++; return;
                }
                if (file == 2)
                {
                    Check(!Ended); Command(data, at, count, 103, 0, 0);
                    Ended = true; Ack(103, 0); return;
                }
                long size = file == 0 ? RootSize : BootSize;
                if (phase == 0)
                {
                    Command(data, at, count, 102, 0, 0);
                    if (file == 1) BootStarts++;
                    digest = SHA256.Create(); phase = 1; Ack(102, 0);
                }
                else if (phase == 1)
                {
                    effective = Math.Min(30L*Part, size-fileBytes);
                    sequenceBytes = ((effective+Part-1)/Part)*Part;
                    Command(data, at, count, 102, 2, (ulong)sequenceBytes);
                    inSequence = 0; partIndex = 0; phase = 2; Ack(102, 0);
                }
                else if (phase == 2)
                {
                    Check(count == Part);
                    if (file == 0 && fileBytes+inSequence == Cut && fault == "write")
                    { FaultSeen = true; throw Failure; }
                    int logical = (int)Math.Min(Part, effective-inSequence);
                    digest.TransformBlock(data, at, logical, data, at);
                    for (int i = logical; i < count; i++) Check(data[at+i] == 0);
                    failReply = file == 0 && fileBytes+inSequence == Cut && fault == "reply";
                    inSequence += logical; Ack(0, partIndex++);
                    if (inSequence == effective) phase = 3;
                }
                else
                {
                    Check(count == 1024 && inSequence == effective);
                    byte[] expected = new byte[1024];
                    uint[] words = { 102, 3, 0, (uint)effective, 0, 8,
                        file == 0 ? 31U : 14U, fileBytes+effective == size ? 1U : 0U };
                    for (int i = 0; i < words.Length; i++)
                        Array.Copy(BitConverter.GetBytes(words[i]), 0, expected, i*4, 4);
                    for (int i = 0; i < count; i++) Check(data[at+i] == expected[i]);
                    fileBytes += effective;
                    if (file == 0) RootSequences++;
                    if (fileBytes == size)
                    {
                        digest.TransformFinalBlock(new byte[0], 0, 0);
                        Check(Hex(digest.Hash) == (file == 0 ? RootHash : BootHash));
                        digest.Dispose(); digest = null; file++; fileBytes = 0; phase = 0;
                    }
                    else phase = 1;
                    Ack(102, 0);
                }
            }
            public override int Read(byte[] data, int offset, int count)
            {
                if (failReply) { FaultSeen = true; throw Failure; }
                int take = Math.Min(Math.Min(3, count), reply.Length-replyAt);
                Check(take > 0);
                Array.Copy(reply, replyAt, data, offset, take); replyAt += take; return take;
            }
            protected override void Dispose(bool disposing)
            { if (disposing && digest != null) digest.Dispose(); base.Dispose(disposing); }
            public override void Flush() { throw new NotSupportedException(); }
            public override long Seek(long x, SeekOrigin y) { throw new NotSupportedException(); }
            public override void SetLength(long x) { throw new NotSupportedException(); }
        }

        static void Exercise(string fault)
        {
            IOException failure = new IOException("injected_cancelled_io", unchecked((int)0x800703e3));
            using (Image root = new Image(RootSize, failure))
            using (Image boot = new Image(BootSize, failure))
            using (Sink sink = new Sink(fault, failure))
            {
                MatchedStreamWriter.PreparedPair pair = MatchedStreamWriter.Prepare(
                    root, RootSize, RootHash, boot, BootSize, BootHash);
                root.FailReads = fault == "source"; // Arm only AFTER both full preflight hashes.
                MatchedStreamWriter writer = new MatchedStreamWriter();
                int rootProgress = 0;
                Action<uint, long> callback = delegate(uint id, long count) {
                    if (id == 31) rootProgress++;
                    if (fault == "progress" && id == 31 && count == Cut) throw failure;
                };
                Exception caught = null;
                try { writer.Upload(sink, pair, callback); } catch (Exception error) { caught = error; }
                if (fault == "none")
                {
                    Check(caught == null && sink.Ended && sink.RootSequences == 10 && rootProgress == 10);
                    Check(writer.Stage == "BOTH_IMAGES_ACKNOWLEDGED_NO_REBOOT");
                    Check(writer.RootBytesAcknowledged == RootSize && writer.BootBytesAcknowledged == BootSize);
                    Check(sink.BootStarts == 1 && !writer.RebootRequested); return;
                }
                Check(Object.ReferenceEquals(caught, failure) && caught.HResult == unchecked((int)0x800703e3));
                Check(writer.Stage == "FAILED_AT_UPLOAD_USERDATA31" && writer.RootBytesAcknowledged == Cut);
                Check(rootProgress == 8 && sink.RootSequences == 8 && sink.BootStarts == 0);
                Check(writer.PayloadWriteStarted && writer.BootBytesAcknowledged == 0 && !writer.RebootRequested);
                int writes = sink.Writes;
                bool refused = false;
                try { writer.RebootAfterComplete(); } catch (InvalidOperationException) { refused = true; }
                Check(refused && writes == sink.Writes);
                refused = false;
                try { writer.Upload(sink, pair, null); } catch (InvalidOperationException) { refused = true; }
                Check(refused && writes == sink.Writes);
            }
        }
        public static void Run()
        {
            Exercise("none");
            foreach (string fault in new string[] { "source", "write", "reply", "progress" }) Exercise(fault);
        }
    }
}
