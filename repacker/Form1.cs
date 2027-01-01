using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using System.Windows.Forms;

namespace WindowsFormsApp1
{
    public partial class Form1 : Form
    {
        // Ogni SDAT intero finisce con questo testo: se manca, il file e' tagliato.
        private static readonly byte[] Footer = Encoding.ASCII.GetBytes("SDATA 4.0.0.W");

        public Form1()
        {
            InitializeComponent();
        }

        private void button1_Click(object sender, EventArgs e)
        {
            OpenFileDialog openfile = new OpenFileDialog();
            openfile.Filter = "BBS 2.5 HD Archive|*.mself";
            if (openfile.ShowDialog() == DialogResult.OK)
            {
                string tempFile = Path.Combine(Path.GetDirectoryName(openfile.FileName), "newbbs.parziale");
                Cursor = Cursors.WaitCursor;
                try
                {
                    int replaced = Repacker(openfile.FileName);
                    MessageBox.Show("Done. File sostituiti: " + replaced, "BBS 2.5 HD Repacker", MessageBoxButtons.OK);
                }
                catch (Exception ex)
                {
                    if (File.Exists(tempFile))
                        File.Delete(tempFile);
                    MessageBox.Show(ex.Message, "BBS 2.5 HD Repacker - ERRORE", MessageBoxButtons.OK, MessageBoxIcon.Error);
                }
                finally
                {
                    Cursor = Cursors.Default;
                }
            }
        }

        private int Repacker(string folder)
        {
            string dir = Path.GetDirectoryName(folder);
            string tempFile = Path.Combine(dir, "newbbs.parziale");
            string result = Path.Combine(dir, "newbbs.mself");
            byte[] index = File.ReadAllBytes(Path.Combine(dir, "index.dat"));
            int replaced = 0;

            using (FileStream input = new FileStream(folder, FileMode.Open, FileAccess.Read, FileShare.Read, 1 << 20))
            {
                byte[] magic = ReadAt(input, 0, 0x40);
                if (magic[0] != 0x4D || magic[1] != 0x53 || magic[2] != 0x46 || magic[3] != 0x00)
                    throw new InvalidDataException("Il file scelto non e' un archivio MSF.");
                int count = (int)GetUInt32(magic, 0x10);
                if (GetUInt32(magic, 0x14) != 0x40 || index.Length != count * 0x10)
                    throw new InvalidDataException("bbs.mself e index.dat non sono della stessa versione del gioco.");

                // Intestazione e tabella: 0x40 byte per file
                // 0x00 nome (hash), 0x20 posizione, 0x28 dimensione
                long pointer = GetInt64(ReadAt(input, 0x60, 8), 0);
                byte[] header = ReadAt(input, 0, (int)pointer);
                Dictionary<string, int> byName = new Dictionary<string, int>();
                for (int i = 0; i < count; i++)
                {
                    string name = Encoding.ASCII.GetString(header, 0x40 + 0x40 * i, 16).ToUpperInvariant();
                    string hash = BitConverter.ToString(index, 0x10 * i, 8).Replace("-", "");
                    if (name != hash)
                        throw new InvalidDataException("bbs.mself e index.dat non corrispondono (file " + (i + 1) + ").");
                    byName[name] = i;
                }

                // CORREZIONE: ogni SDAT trova il suo posto dal nome, non dall'ordine alfabetico.
                // Cosi' un file in piu' o in meno non sposta tutti quelli dopo.
                string[] filepath = FindReplacements(dir, count, byName);

                using (FileStream output = new FileStream(tempFile, FileMode.Create, FileAccess.ReadWrite, FileShare.None, 1 << 20))
                {
                    output.Write(header, 0, header.Length);
                    long end = pointer;
                    for (int i = 0; i < count; i++)
                    {
                        int entry = 0x40 + 0x40 * i;
                        long oldPointer = GetInt64(header, entry + 0x20);
                        long oldSize = GetInt64(header, entry + 0x28);
                        byte[] original = ReadAt(input, oldPointer, (int)oldSize);
                        byte[] sdat = original;
                        if (filepath[i] != null)
                        {
                            sdat = File.ReadAllBytes(filepath[i]);
                            replaced++;
                        }
                        if (!IsWhole(sdat))
                            throw new InvalidDataException(filepath[i] != null
                                ? "SDAT tagliato o non valido: " + Path.GetFileName(filepath[i])
                                : "Il file " + (i + 1) + " e' gia' tagliato in questo bbs.mself. Riparti dall'originale europeo.");

                        // riempimento fino al prossimo multiplo di 0x1000
                        while (output.Position < pointer)
                            output.WriteByte(0x00);
                        output.Write(sdat, 0, sdat.Length);
                        end = pointer + sdat.Length;

                        // CORREZIONE: oltre alla posizione va scritta anche la dimensione,
                        // altrimenti il gioco legge solo un pezzo dei file piu' lunghi.
                        PutInt64(header, entry + 0x20, pointer);
                        PutInt64(header, entry + 0x28, sdat.Length);
                        pointer = (end + 0xFFF) / 0x1000 * 0x1000;

                        // CORREZIONE: l'indice si aggiorna per ogni file cambiato, scene EXA comprese,
                        // leggendo la dimensione dall'SDAT: i .bin non servono piu'.
                        // Negli archivi l'indice contiene un altro valore e non va toccato.
                        long oldLength = GetInt64(original, 0x88) - 0x10;
                        long newLength = GetInt64(sdat, 0x88) - 0x10;
                        if (newLength != oldLength && GetUInt32(index, 0x10 * i + 8) == oldLength)
                            PutUInt32(index, 0x10 * i + 8, (uint)newLength);
                    }
                    PutInt64(header, 0x08, end);
                    output.Seek(0, SeekOrigin.Begin);
                    output.Write(header, 0, header.Length);
                }
            }

            Verify(tempFile);
            if (File.Exists(result))
                File.Delete(result);
            File.Move(tempFile, result);
            File.WriteAllBytes(Path.Combine(dir, "newindex.dat"), index);
            return replaced;
        }

        // Nomi accettati:
        //   000001_QUALSIASI.sdat      numero dato da Sort_Manager (parte da 1)
        //   33FA7A36FF6B6DAA.sdat      hash vero del file nell'archivio
        private static string[] FindReplacements(string dir, int count, Dictionary<string, int> byName)
        {
            string[] filepath = new string[count];
            foreach (string file in Directory.GetFiles(dir, "*.sdat"))
            {
                string name = Path.GetFileNameWithoutExtension(file).ToUpperInvariant();
                int position = -1, number, found;
                int underscore = name.IndexOf('_');
                if (underscore > 0)
                {
                    if (int.TryParse(name.Substring(0, underscore), out number) && number >= 1 && number <= count)
                        position = number - 1;
                }
                else if (byName.TryGetValue(name, out found))
                {
                    position = found;
                }
                if (position < 0)
                    throw new InvalidDataException("Non so dove mettere questo file: " + Path.GetFileName(file));
                if (filepath[position] != null)
                    throw new InvalidDataException("Due file per lo stesso posto: " + Path.GetFileName(filepath[position]) + " e " + Path.GetFileName(file));
                filepath[position] = file;
            }
            return filepath;
        }

        // Rilegge l'archivio creato: ogni file deve essere intero e al suo posto.
        private static void Verify(string path)
        {
            using (FileStream f = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read, 1 << 20))
            {
                byte[] magic = ReadAt(f, 0, 0x40);
                if (GetInt64(magic, 0x08) != f.Length)
                    throw new InvalidDataException("Verifica fallita: dimensione dell'archivio.");
                int count = (int)GetUInt32(magic, 0x10);
                byte[] table = ReadAt(f, 0x40, count * 0x40);
                for (int i = 0; i < count; i++)
                {
                    byte[] sdat = ReadAt(f, GetInt64(table, 0x40 * i + 0x20), (int)GetInt64(table, 0x40 * i + 0x28));
                    if (!IsWhole(sdat))
                        throw new InvalidDataException("Verifica fallita: file " + (i + 1) + ".");
                }
            }
        }

        private static bool IsWhole(byte[] sdat)
        {
            if (sdat.Length < 0x110 || sdat[0] != 0x4E || sdat[1] != 0x50 || sdat[2] != 0x44 || sdat[3] != 0x00)
                return false;
            for (int i = 0; i < Footer.Length; i++)
                if (sdat[sdat.Length - 0x10 + i] != Footer[i])
                    return false;
            return true;
        }

        private static byte[] ReadAt(FileStream f, long position, int size)
        {
            byte[] data = new byte[size];
            int done = 0;
            f.Seek(position, SeekOrigin.Begin);
            while (done < size)
            {
                int n = f.Read(data, done, size - done);
                if (n <= 0)
                    throw new EndOfStreamException("Il file finisce prima del previsto.");
                done += n;
            }
            return data;
        }

        // Il gioco usa numeri big endian
        private static uint GetUInt32(byte[] d, int o)
        {
            return ((uint)d[o] << 24) | ((uint)d[o + 1] << 16) | ((uint)d[o + 2] << 8) | d[o + 3];
        }

        private static long GetInt64(byte[] d, int o)
        {
            return ((long)GetUInt32(d, o) << 32) | GetUInt32(d, o + 4);
        }

        private static void PutUInt32(byte[] d, int o, uint v)
        {
            d[o] = (byte)(v >> 24);
            d[o + 1] = (byte)(v >> 16);
            d[o + 2] = (byte)(v >> 8);
            d[o + 3] = (byte)v;
        }

        private static void PutInt64(byte[] d, int o, long v)
        {
            PutUInt32(d, o, (uint)(v >> 32));
            PutUInt32(d, o + 4, (uint)v);
        }
    }
}
