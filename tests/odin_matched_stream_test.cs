/* Original real-body in-memory transcript. No hardware or image input. */
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;

namespace B2L
{
    public static class MatchedStreamTests
    {
        static void Check(bool value) { if (!value) throw new Exception("matched_stream_control_failed"); }
        static string Hash(byte[] bytes)
        { using (SHA256 h = SHA256.Create()) return BitConverter.ToString(h.ComputeHash(bytes)).Replace("-", "").ToLowerInvariant(); }
        static byte[] Ack(uint kind, uint value)
        { return BitConverter.GetBytes(kind).Concat(BitConverter.GetBytes(value)).ToArray(); }
        static byte[] Command(uint kind, uint request, ulong value)
        {
            byte[] data = new byte[1024];
            Array.Copy(BitConverter.GetBytes(kind), 0, data, 0, 4);
            Array.Copy(BitConverter.GetBytes(request), 0, data, 4, 4);
            Array.Copy(BitConverter.GetBytes(value), 0, data, 8, 8);
            return data;
        }
        sealed class Step { public byte[] Wire, Reply; }
        sealed class Port : Stream
        {
            public List<Step> Steps = new List<Step>();
            public int Writes, ReplyAt, ReadChunk = 8;
            public override bool CanRead { get { return true; } }
            public override bool CanWrite { get { return true; } }
            public override bool CanSeek { get { return false; } }
            public override bool CanTimeout { get { return true; } }
            public override int ReadTimeout { get; set; }
            public override int WriteTimeout { get; set; }
            public override long Length { get { throw new NotSupportedException(); } }
            public override long Position { get { throw new NotSupportedException(); } set { throw new NotSupportedException(); } }
            void Add(byte[] wire, byte[] reply) { Steps.Add(new Step { Wire = wire, Reply = reply }); }
            public Port(byte[] root, byte[] boot)
            {
                ReadTimeout = WriteTimeout = 1000;
                Add(new byte[] { 79, 68, 73, 78 }, new byte[] { 76, 79, 75, 69 });
                Add(Command(100, 0, 0), Ack(100, 0x28000));
                Add(Command(100, 5, 1048576), Ack(100, 0));
                Add(Command(100, 2, 0), Ack(100, 0));
                Add(Command(100, 2, (ulong)(root.Length + boot.Length)), Ack(100, 0));
                File(root, 31); File(boot, 14);
                Add(Command(103, 0, 0), Ack(103, 0));
                Add(Command(103, 1, 0), Ack(103, 0));
            }
            void File(byte[] input, uint identifier)
            {
                Add(Command(102, 0, 0), Ack(102, 0));
                for (int at = 0; at < input.Length;)
                {
                    int effective = Math.Min(30 << 20, input.Length-at);
                    int packets = (effective + (1 << 20)-1)/(1 << 20);
                    Add(Command(102, 2, (ulong)(packets * (1 << 20))), Ack(102, 0));
                    for (int part = 0, used = 0; part < packets; part++)
                    {
                        byte[] payload = new byte[1 << 20];
                        int take = Math.Min(payload.Length, effective-used);
                        Array.Copy(input, at+used, payload, 0, take); used += take;
                        Add(payload, Ack(0, (uint)part));
                    }
                    byte[] end = Command(102, 3, 0);
                    Array.Copy(BitConverter.GetBytes(effective), 0, end, 12, 4);
                    Array.Copy(BitConverter.GetBytes(8), 0, end, 20, 4);
                    Array.Copy(BitConverter.GetBytes(identifier), 0, end, 24, 4);
                    Array.Copy(BitConverter.GetBytes(at+effective == input.Length ? 1 : 0), 0, end, 28, 4);
                    Add(end, Ack(102, 0)); at += effective;
                }
            }
            public override void Write(byte[] data, int offset, int count)
            {
                Check(Writes < Steps.Count && (Writes == 0 || ReplyAt == Steps[Writes-1].Reply.Length));
                byte[] expected = Steps[Writes].Wire;
                Check(count == expected.Length);
                for (int i = 0; i < count; i++) Check(data[offset+i] == expected[i]);
                Writes++; ReplyAt = 0;
            }
            public override int Read(byte[] data, int offset, int count)
            {
                Check(Writes > 0);
                byte[] reply = Steps[Writes-1].Reply;
                int n = Math.Min(Math.Min(ReadChunk, count), reply.Length-ReplyAt);
                Array.Copy(reply, ReplyAt, data, offset, n); ReplyAt += n; return n;
            }
            public override void Flush() { throw new NotSupportedException(); }
            public override long Seek(long x, SeekOrigin y) { throw new NotSupportedException(); }
            public override void SetLength(long x) { throw new NotSupportedException(); }
        }
        static MatchedStreamWriter.PreparedPair Prepare(byte[] root, byte[] boot)
        {
            return MatchedStreamWriter.Prepare(new MemoryStream(root, false), root.Length, Hash(root),
                new MemoryStream(boot, false), boot.Length, Hash(boot));
        }
        public static void ExercisePreparedPair(MatchedStreamWriter.PreparedPair pair,
            byte[] root, byte[] boot, Action<uint, long> progress)
        {
            Port port = new Port(root, boot);
            MatchedStreamWriter writer = new MatchedStreamWriter();
            writer.Upload(port, pair, progress);
            Check(writer.Stage == "BOTH_IMAGES_ACKNOWLEDGED_NO_REBOOT");
            Check(port.Writes == port.Steps.Count-1 && !writer.RebootRequested);
        }
        public static void Run()
        {
            byte[] root = new byte[(31 << 20)+17], boot = new byte[(1 << 20)+7];
            for (int i = 1 << 20; i < root.Length; i++) root[i] = (byte)(i % 251);
            for (int i = 0; i < boot.Length; i++) boot[i] = (byte)(i % 239);
            Port port = new Port(root, boot) { ReadChunk = 1 };
            MatchedStreamWriter writer = new MatchedStreamWriter();
            writer.Upload(port, Prepare(root, boot), null);
            Check(writer.Stage == "BOTH_IMAGES_ACKNOWLEDGED_NO_REBOOT");
            Check(writer.RootBytesAcknowledged == root.Length && writer.BootBytesAcknowledged == boot.Length);
            Check(port.Writes == port.Steps.Count-1);
            writer.RebootAfterComplete();
            Check(writer.RebootRequested && port.Writes == port.Steps.Count);
            Check(MatchedStreamWriter.SequenceLengths(32L << 30).Sum(x => (long)x) == 32L << 30);
            Check(MatchedStreamWriter.SequenceLengths(32L << 30).Count() == 1093);
            byte[] total = MatchedStreamWriter.TotalPacket(34383291168UL);
            Check(BitConverter.ToUInt64(total, 8) == 34383291168UL);
            bool failed = false;
            try { MatchedStreamWriter.Prepare(new MemoryStream(root, false), root.Length, new string('0',64),
                new MemoryStream(boot, false), boot.Length, Hash(boot)); } catch (Exception) { failed = true; }
            Check(failed);
            failed = false;
            try { MatchedStreamWriter.Prepare(new MemoryStream(root, false), root.Length, Hash(root),
                new MemoryStream(boot, false), boot.Length, new string('0',64)); } catch (Exception) { failed = true; }
            Check(failed);
            foreach (int step in new int[] { 0, 1, 2, 3, 4, 5, 7, 8 })
            {
                Port bad = new Port(new byte[8], new byte[8]);
                bad.Steps[step].Reply[0] ^= 0x7f;
                MatchedStreamWriter refused = new MatchedStreamWriter(); failed = false;
                try { refused.Upload(bad, Prepare(new byte[8], new byte[8]), null); }
                catch (Exception) { failed = true; }
                Check(failed && !refused.RebootRequested && refused.BootBytesAcknowledged == 0);
            }
            MatchedStreamWriter early = new MatchedStreamWriter(); failed = false;
            try { early.RebootAfterComplete(); } catch (InvalidOperationException) { failed = true; }
            Check(failed);
            Port stopped = new Port(root, boot);
            MatchedStreamWriter stop = new MatchedStreamWriter(); failed = false;
            try { stop.Upload(stopped, Prepare(root, boot),
                delegate(uint id, long bytes) { throw new IOException("injected_progress_failure"); }); }
            catch (Exception) { failed = true; }
            Check(failed && stop.RootBytesAcknowledged == 30L << 20);
            Check(stop.BootBytesAcknowledged == 0 && !stop.RebootRequested);
        }
    }
}
